import time
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.models import Business, Document, DocumentStatus, HandoffReason
from app.services.rag.generation import (
    GroundedAnswer,
    generate_from_chunks,
    stream_grounded_answer,
)
from app.services.rag.talk import (
    TalkContext,
    decline_level,
    generate_clarify_reply,
    generate_conversation_reply,
    generate_decline_reply,
    stream_clarify_reply,
    stream_conversation_reply,
    stream_decline_reply,
)
from app.services.rag.policy import (
    Decision,
    accepted_connect_offer,
    compose_answer,
    decide,
)
from app.services.rag.router import route_message
from app.services.rag.schemas import ChatTurn, Mode, Route
from app.services.rag.tone import polish_reply, questions_allowed
from app.services.retrieval import RetrievedChunk, overview_chunks, retrieve_chunks
from app.services.starters import display_title_from_filename


@dataclass(frozen=True)
class TurnResult:
    answer: str
    mode: Mode
    sources: list[dict[str, str | int | float]]
    create_ticket: bool
    reason: HandoffReason | None
    summary: str | None
    trace: dict[str, Any]
    show_note: bool = False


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
    titles = {}
    for document in documents:
        titles[document.id] = (
            (document.display_title or "").strip()
            or display_title_from_filename(document.filename)
        )
    return titles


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
                "display_title": filenames.get(row.chunk.document_id, ""),
                "chunk_index": row.chunk.chunk_index,
                "similarity": round(row.similarity, 4),
            }
        )
    return sources


def _processed_documents(db: Session, business_id: UUID) -> list[Document]:
    return list(
        db.exec(
            select(Document).where(
                Document.business_id == business_id,
                Document.status == DocumentStatus.PROCESSED,
            )
        ).all()
    )


def knowledge_profile(db: Session, business: Business) -> str:
    """Plain-language profile from PROCESSED documents. Never a raw keyword dump."""
    documents = _processed_documents(db, business.id)
    summaries: list[str] = []
    topics: list[str] = []
    questions: list[str] = []
    seen_topics: set[str] = set()
    seen_questions: set[str] = set()
    for document in documents:
        summary = (document.summary or "").strip()
        if summary:
            summaries.append(summary)
        for topic in document.topics or []:
            key = topic.strip().lower()
            if topic.strip() and key not in seen_topics:
                seen_topics.add(key)
                topics.append(topic.strip())
        for question in document.example_questions or []:
            key = question.strip().lower()
            if question.strip() and key not in seen_questions:
                seen_questions.add(key)
                questions.append(question.strip())
    description = (business.description or "").strip()
    lines = [f"Business: {business.name}"]
    if description:
        lines.append(description)
    if summaries:
        lines.append("What we know:")
        lines.extend(summaries[:4])
    if questions:
        lines.append("Things people ask:")
        lines.extend(f"- {item}" for item in questions[:5])
    if topics:
        lines.append("Topics: " + ", ".join(topics[:5]))
    if len(lines) == 1:
        lines.append("No knowledge profile yet.")
    return "\n".join(lines)


def business_profile(business: Business) -> str:
    description = (business.description or "").strip() or "(none)"
    return f"Name: {business.name}\nDescription: {description}"


def document_coverage(db: Session, business_id: UUID) -> str:
    documents = _processed_documents(db, business_id)
    if not documents:
        return "(no processed documents)"
    blocks = []
    for document in documents:
        summary = (document.summary or "").strip() or "(no summary yet)"
        questions = document.example_questions or []
        examples = "\n".join(f"- {item}" for item in questions[:5]) or "(none yet)"
        topics = ", ".join((document.topics or [])[:5]) or "(none listed)"
        blocks.append(
            f"{(document.display_title or '').strip() or 'Knowledge'}\nSummary: {summary}\n"
            f"Example questions:\n{examples}\nTopics: {topics}"
        )
    return "\n\n".join(blocks)


def business_voice(business: Business) -> str:
    voice = getattr(business, "voice", None)
    if voice is None:
        return "assistant"
    return voice.value if hasattr(voice, "value") else str(voice)


def talk_context(
    db: Session,
    business: Business,
    history: list[ChatTurn],
    question: str,
    off_topic_count: int,
    *,
    allow_followup: bool = False,
) -> TalkContext:
    return TalkContext(
        business_name=business.name,
        question=question,
        business_description=business.description,
        profile=knowledge_profile(db, business),
        history=tuple(history),
        off_topic_count=off_topic_count,
        decline_level=decline_level(off_topic_count),
        voice=business_voice(business),
        allow_followup=allow_followup,
    )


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
    prior_off_topic: int,
    history: list[ChatTurn],
    question: str,
    prior_misses: int,
    voice: str,
    business_name: str,
) -> TurnResult:
    answerability = grounded.answerability if grounded is not None else None
    if route.intent in ("business", "overview") and not rows and grounded is None:
        answerability = "none"

    miss = (
        route.intent in ("business", "overview")
        and answerability != "unrelated"
        and (not rows or answerability in (None, "none"))
    )
    consecutive_misses = prior_misses + 1 if miss else 0
    decision: Decision = decide(
        route.intent,
        answerability,
        has_chunks=bool(rows),
        has_open_ticket=has_open_ticket,
        frustrated=route.frustrated,
        accepted_offer=accepted_connect_offer(history, question),
        consecutive_misses=consecutive_misses,
        retrieval_attempted=route.intent in ("business", "overview"),
    )
    answer = polish_reply(
        compose_answer(
            decision,
            grounded.answer if grounded else None,
            grounded.missing if grounded else None,
            conversation_reply,
            decline_reply,
        ),
        history=history,
        question=question,
        intent=route.intent,
        voice=voice,
        business_name=business_name,
    )
    filenames = _filenames(db, rows) if decision.mode in ("grounded", "partial") else {}
    citations = grounded.citations if grounded and decision.mode in ("grounded", "partial") else []
    sources = _sources(rows, citations, filenames)
    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
    summary = grounded.missing if grounded and grounded.missing else None
    off_topic_count = prior_off_topic + (1 if decision.mode == "out_of_scope" else 0)
    trace: dict[str, Any] = {
        "intent": route.intent,
        "standalone_query": route.standalone_query,
        "chunks": [
            {"id": str(row.chunk.id), "score": round(row.similarity, 4)} for row in rows
        ],
        "answerability": answerability,
        "mode": decision.mode,
        "off_topic_count": off_topic_count,
        "consecutive_misses": consecutive_misses,
        "frustrated": route.frustrated,
        "offer_connect": route.intent == "clarify",
        "decline_level": (
            decline_level(prior_off_topic) if decision.mode == "out_of_scope" else None
        ),
        "latency_ms": elapsed_ms,
        "models": {"router": router_model, "chat": chat_model},
        "show_note": decision.show_note,
        "search": "hybrid" if settings.hybrid_search else "vector",
        "voice": voice,
    }
    return TurnResult(
        answer=answer,
        mode=decision.mode,
        sources=sources,
        create_ticket=decision.create_ticket,
        reason=decision.reason,
        summary=summary,
        trace=trace,
        show_note=decision.show_note,
    )


def _reconcile(shown: str, answer: str) -> TextDelta | TextReplace | None:
    if answer == shown:
        return None
    if answer.startswith(shown):
        extra = answer[len(shown) :]
        return TextDelta(extra) if extra else None
    return TextReplace(answer)


def _knowledge_rows(
    db: Session,
    business_id: UUID,
    route: Route,
    top_k: int,
) -> list[RetrievedChunk]:
    if route.intent == "overview":
        return overview_chunks(db, business_id)
    if route.intent != "business":
        return []
    rows = retrieve_chunks(
        db,
        business_id=business_id,
        question=route.standalone_query,
        top_k=top_k,
    )
    floor = settings.retrieval_similarity_floor
    return [row for row in rows if row.similarity >= floor]


def _generate_knowledge(
    db: Session,
    business: Business,
    question: str,
    route: Route,
    rows: list[RetrievedChunk],
    history: list[ChatTurn],
) -> GroundedAnswer:
    return generate_from_chunks(
        route.standalone_query,
        rows,
        latest_message=question,
        profile=business_profile(business),
        coverage=document_coverage(db, business.id),
        intent=route.intent,
        history=history[-3:],
        allow_followup=questions_allowed(route.intent, history, question),
        voice=business_voice(business),
        business_name=business.name,
    )


def run_turn(
    db: Session,
    business: Business,
    history: list[ChatTurn],
    question: str,
    top_k: int,
    has_open_ticket: bool,
    prior_off_topic: int = 0,
    prior_misses: int = 0,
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
    allow = questions_allowed(route.intent, history, question)
    talk = talk_context(
        db, business, history, question, prior_off_topic, allow_followup=allow
    )

    if route.intent in ("business", "overview"):
        rows = _knowledge_rows(db, business.id, route, top_k)
        grounded = _generate_knowledge(db, business, question, route, rows, history)
        chat_model = settings.chat_model
        if grounded.answerability == "unrelated":
            decline_reply = generate_decline_reply(talk)
            chat_model = settings.talk_model
    elif route.intent == "conversation":
        conversation_reply = generate_conversation_reply(talk)
        chat_model = settings.talk_model
    elif route.intent == "clarify":
        conversation_reply = generate_clarify_reply(talk)
        chat_model = settings.talk_model
    elif route.intent == "out_of_scope":
        decline_reply = generate_decline_reply(talk)
        chat_model = settings.talk_model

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
        prior_off_topic,
        history,
        question,
        prior_misses,
        business_voice(business),
        business.name,
    )


def iter_turn(
    db: Session,
    business: Business,
    history: list[ChatTurn],
    question: str,
    top_k: int,
    has_open_ticket: bool,
    prior_off_topic: int = 0,
    prior_misses: int = 0,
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
    allow = questions_allowed(route.intent, history, question)
    talk = talk_context(
        db, business, history, question, prior_off_topic, allow_followup=allow
    )

    if route.intent in ("business", "overview"):
        if route.intent == "business":
            yield StatusUpdate("searching")
        rows = _knowledge_rows(db, business.id, route, top_k)
        yield StatusUpdate("writing")
        grounded_box: list[GroundedAnswer] = []
        chat_model = settings.chat_model
        for piece in stream_grounded_answer(
            route.standalone_query,
            rows,
            grounded_box,
            latest_message=question,
            profile=business_profile(business),
            coverage=document_coverage(db, business.id),
            intent=route.intent,
            history=history[-3:],
            allow_followup=allow,
            voice=business_voice(business),
            business_name=business.name,
        ):
            shown += piece
            yield TextDelta(piece)
        grounded = grounded_box[0] if grounded_box else None
        if grounded is not None and grounded.answerability == "unrelated":
            decline_box: list[str] = []
            chat_model = settings.talk_model
            for _ in stream_decline_reply(talk, decline_box):
                pass
            decline_reply = decline_box[0] if decline_box else None
            if decline_reply:
                shown = decline_reply
                yield TextReplace(shown)
    elif route.intent == "conversation":
        yield StatusUpdate("writing")
        conversation_box: list[str] = []
        chat_model = settings.talk_model
        for piece in stream_conversation_reply(talk, conversation_box):
            shown += piece
            yield TextDelta(piece)
        conversation_reply = conversation_box[0] if conversation_box else None
    elif route.intent == "clarify":
        yield StatusUpdate("writing")
        clarify_box: list[str] = []
        chat_model = settings.talk_model
        for piece in stream_clarify_reply(talk, clarify_box):
            shown += piece
            yield TextDelta(piece)
        conversation_reply = clarify_box[0] if clarify_box else None
    elif route.intent == "out_of_scope":
        yield StatusUpdate("writing")
        decline_box: list[str] = []
        chat_model = settings.talk_model
        for piece in stream_decline_reply(talk, decline_box):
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
        prior_off_topic,
        history,
        question,
        prior_misses,
        business_voice(business),
        business.name,
    )
    correction = _reconcile(shown, result.answer)
    if isinstance(correction, TextDelta):
        yield correction
    elif isinstance(correction, TextReplace):
        yield correction
    yield TurnFinished(result)
