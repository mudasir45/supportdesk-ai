import time
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.models import Business, Document, HandoffReason
from app.services.rag.generation import (
    GroundedAnswer,
    generate_conversation_reply,
    generate_decline_reply,
    generate_from_chunks,
    stream_decline_reply,
    stream_grounded_answer,
)
from app.services.rag.policy import Decision, compose_answer, decide
from app.services.rag.router import route_message
from app.services.rag.schemas import ChatTurn, Mode, Route
from app.services.retrieval import RetrievedChunk, retrieve_chunks


@dataclass(frozen=True)
class TurnResult:
    answer: str
    mode: Mode
    sources: list[dict[str, str | int | float]]
    create_ticket: bool
    reason: HandoffReason | None
    summary: str | None
    trace: dict[str, Any]


@dataclass(frozen=True)
class StatusUpdate:
    phase: Literal["routing", "searching", "writing"]


@dataclass(frozen=True)
class TextDelta:
    text: str


@dataclass(frozen=True)
class TextReplace:
    text: str


@dataclass(frozen=True)
class TurnFinished:
    result: TurnResult


TurnUpdate = StatusUpdate | TextDelta | TextReplace | TurnFinished


def _filenames(db: Session, rows: list[RetrievedChunk]) -> dict[UUID, str]:
    document_ids = {row.chunk.document_id for row in rows}
    if not document_ids:
        return {}
    documents = db.exec(select(Document).where(col(Document.id).in_(document_ids))).all()
    return {document.id: document.filename for document in documents}


def _sources(
    rows: list[RetrievedChunk],
    citations: list[int],
    filenames: dict[UUID, str],
) -> list[dict[str, str | int | float]]:
    sources: list[dict[str, str | int | float]] = []
    for number in citations:
        row = rows[number - 1]
        sources.append(
            {
                "chunk_id": str(row.chunk.id),
                "document_id": str(row.chunk.document_id),
                "filename": filenames.get(row.chunk.document_id, ""),
                "chunk_index": row.chunk.chunk_index,
                "similarity": round(row.similarity, 4),
            }
        )
    return sources


def _assemble(
    db: Session,
    started: float,
    route: Route,
    router_model: str | None,
    rows: list[RetrievedChunk],
    grounded: GroundedAnswer | None,
    conversation_reply: str | None,
    decline_reply: str | None,
    chat_model: str | None,
    has_open_ticket: bool,
) -> TurnResult:
    answerability = grounded.answerability if grounded is not None else None
    if route.intent == "business" and not rows:
        answerability = "none"

    decision: Decision = decide(
        route.intent,
        answerability,
        has_chunks=bool(rows),
        has_open_ticket=has_open_ticket,
    )
    answer = compose_answer(
        decision,
        grounded.answer if grounded else None,
        grounded.missing if grounded else None,
        conversation_reply,
        decline_reply,
    )
    filenames = _filenames(db, rows) if decision.mode in ("grounded", "partial") else {}
    citations = grounded.citations if grounded and decision.mode in ("grounded", "partial") else []
    sources = _sources(rows, citations, filenames)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    summary = grounded.missing if grounded and grounded.missing else None
    trace: dict[str, Any] = {
        "intent": route.intent,
        "standalone_query": route.standalone_query,
        "chunks": [
            {"id": str(row.chunk.id), "score": round(row.similarity, 4)} for row in rows
        ],
        "answerability": answerability,
        "mode": decision.mode,
        "latency_ms": elapsed_ms,
        "models": {"router": router_model, "chat": chat_model},
    }
    return TurnResult(
        answer=answer,
        mode=decision.mode,
        sources=sources,
        create_ticket=decision.create_ticket,
        reason=decision.reason,
        summary=summary,
        trace=trace,
    )


def _reconcile(shown: str, answer: str) -> TextDelta | TextReplace | None:
    if answer == shown:
        return None
    if answer.startswith(shown):
        extra = answer[len(shown) :]
        return TextDelta(extra) if extra else None
    return TextReplace(answer)


def run_turn(
    db: Session,
    business: Business,
    history: list[ChatTurn],
    question: str,
    top_k: int,
    has_open_ticket: bool,
) -> TurnResult:
    """Route, retrieve, and answer one customer message."""
    started = time.perf_counter()
    route, router_model = route_message(
        business.name,
        business.description,
        history,
        question,
    )

    rows: list[RetrievedChunk] = []
    grounded: GroundedAnswer | None = None
    conversation_reply: str | None = None
    decline_reply: str | None = None
    chat_model: str | None = None

    if route.intent == "business":
        rows = retrieve_chunks(
            db,
            business_id=business.id,
            question=route.standalone_query,
            top_k=top_k,
        )
        floor = settings.retrieval_similarity_floor
        rows = [row for row in rows if row.similarity >= floor]
        if rows:
            grounded = generate_from_chunks(route.standalone_query, rows)
            chat_model = settings.chat_model
    elif route.intent == "conversation":
        conversation_reply = generate_conversation_reply(business.name, question)
    elif route.intent == "out_of_scope":
        decline_reply = generate_decline_reply(business.name, question)
        chat_model = settings.chat_model

    return _assemble(
        db,
        started,
        route,
        router_model,
        rows,
        grounded,
        conversation_reply,
        decline_reply,
        chat_model,
        has_open_ticket,
    )


def iter_turn(
    db: Session,
    business: Business,
    history: list[ChatTurn],
    question: str,
    top_k: int,
    has_open_ticket: bool,
) -> Iterator[TurnUpdate]:
    """Same turn as run_turn, yielding status and answer text as it is produced."""
    started = time.perf_counter()
    yield StatusUpdate("routing")
    route, router_model = route_message(
        business.name,
        business.description,
        history,
        question,
    )

    rows: list[RetrievedChunk] = []
    grounded: GroundedAnswer | None = None
    conversation_reply: str | None = None
    decline_reply: str | None = None
    chat_model: str | None = None
    shown = ""

    if route.intent == "business":
        yield StatusUpdate("searching")
        rows = retrieve_chunks(
            db,
            business_id=business.id,
            question=route.standalone_query,
            top_k=top_k,
        )
        floor = settings.retrieval_similarity_floor
        rows = [row for row in rows if row.similarity >= floor]
        if rows:
            yield StatusUpdate("writing")
            grounded_box: list[GroundedAnswer] = []
            chat_model = settings.chat_model
            for piece in stream_grounded_answer(route.standalone_query, rows, grounded_box):
                shown += piece
                yield TextDelta(piece)
            grounded = grounded_box[0] if grounded_box else None
    elif route.intent == "conversation":
        conversation_reply = generate_conversation_reply(business.name, question)
    elif route.intent == "out_of_scope":
        yield StatusUpdate("writing")
        decline_box: list[str] = []
        chat_model = settings.chat_model
        for piece in stream_decline_reply(business.name, question, decline_box):
            shown += piece
            yield TextDelta(piece)
        decline_reply = decline_box[0] if decline_box else None

    result = _assemble(
        db,
        started,
        route,
        router_model,
        rows,
        grounded,
        conversation_reply,
        decline_reply,
        chat_model,
        has_open_ticket,
    )
    correction = _reconcile(shown, result.answer)
    if isinstance(correction, TextDelta):
        yield correction
    elif isinstance(correction, TextReplace):
        yield correction
    yield TurnFinished(result)
