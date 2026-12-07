import time
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.models import Business, Document, HandoffReason
from app.services.rag.generation import (
    GroundedAnswer,
    generate_conversation_reply,
    generate_decline_reply,
    generate_from_chunks,
)
from app.services.rag.policy import Decision, compose_answer, decide
from app.services.rag.router import route_message
from app.services.rag.schemas import ChatTurn, Mode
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
