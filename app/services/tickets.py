"""Quiet tickets: one record per normalized question, linked conversations."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.models import (
    HandoffReason,
    HandoffStatus,
    HandoffTicket,
    TicketConversation,
    TicketTrigger,
)
from app.services.embeddings import embed_text, get_client
from app.services.retrieval import cosine_similarity

_STRIP = re.compile(r"[^\w\s]+", re.UNICODE)
_SPACE = re.compile(r"\s+")


class TopicResult(BaseModel):
    topic: str = Field(min_length=1)


def normalize_question(text: str) -> str:
    lowered = text.strip().lower()
    stripped = _STRIP.sub(" ", lowered)
    return _SPACE.sub(" ", stripped).strip()


def trigger_for_reason(reason: HandoffReason) -> TicketTrigger:
    if reason == HandoffReason.USER_REQUESTED:
        return TicketTrigger.USER_REQUESTED
    if reason == HandoffReason.FRUSTRATED:
        return TicketTrigger.FRUSTRATED
    return TicketTrigger.NOT_IN_DOCS


def topic_phrase(question: str) -> str:
    """The customer's own words, clipped. Not an invented title."""
    return question.strip()[:80] or "Question"


def label_ticket_topic(question: str) -> str:
    """Short label in the customer's language. Falls back to a clipped question."""
    clipped = question.strip()[:80]
    try:
        response = get_client().responses.parse(
            model=settings.talk_model,
            instructions=(
                "Write a short ticket topic (2-6 words) in the same language as the "
                "customer's question. No quotes. No ticket ids."
            ),
            input=question.strip(),
            text_format=TopicResult,
            max_output_tokens=40,
            store=False,
        )
        parsed = response.output_parsed
    except Exception:
        parsed = None
    topic = (parsed.topic.strip() if parsed is not None else "") or clipped
    return topic[:80]


def _now() -> datetime:
    return datetime.now(UTC)


def linked_conversation_ids(db: Session, ticket: HandoffTicket) -> list[UUID]:
    rows = db.exec(
        select(TicketConversation.conversation_id).where(
            TicketConversation.ticket_id == ticket.id
        )
    ).all()
    ids = {ticket.conversation_id, *rows}
    return list(ids)


def ensure_link(db: Session, ticket_id: UUID, conversation_id: UUID) -> None:
    existing = db.exec(
        select(TicketConversation).where(
            TicketConversation.ticket_id == ticket_id,
            TicketConversation.conversation_id == conversation_id,
        )
    ).first()
    if existing is not None:
        return
    db.add(TicketConversation(ticket_id=ticket_id, conversation_id=conversation_id))


def open_tickets_for_conversation(db: Session, conversation_id: UUID) -> list[HandoffTicket]:
    linked_ids = list(
        db.exec(
            select(TicketConversation.ticket_id).where(
                TicketConversation.conversation_id == conversation_id
            )
        ).all()
    )
    filters = [col(HandoffTicket.conversation_id) == conversation_id]
    if linked_ids:
        filters.append(col(HandoffTicket.id).in_(linked_ids))
    rows = db.exec(
        select(HandoffTicket).where(
            HandoffTicket.status == HandoffStatus.OPEN,
            or_(*filters),
        )
    ).all()
    seen: dict[UUID, HandoffTicket] = {}
    for row in rows:
        if row.id is not None:
            seen[row.id] = row
    return list(seen.values())


def open_ticket_for_conversation(db: Session, conversation_id: UUID) -> HandoffTicket | None:
    tickets = open_tickets_for_conversation(db, conversation_id)
    return tickets[0] if tickets else None


def _similarity_match(
    question: str,
    tickets: list[HandoffTicket],
) -> HandoffTicket | None:
    threshold = settings.ticket_dedupe_similarity
    if threshold <= 0 or not tickets:
        return None
    try:
        query_vector = embed_text(question)
    except Exception:
        return None
    best: HandoffTicket | None = None
    best_score = 0.0
    for ticket in tickets:
        text = (ticket.question or "").strip()
        if not text:
            continue
        try:
            vector = embed_text(text)
        except Exception:
            continue
        score = cosine_similarity(query_vector, vector)
        if score >= threshold and score > best_score:
            best = ticket
            best_score = score
    return best


def find_open_ticket(
    db: Session,
    business_id: UUID,
    question: str,
) -> HandoffTicket | None:
    normalized = normalize_question(question)
    exact = db.exec(
        select(HandoffTicket).where(
            HandoffTicket.business_id == business_id,
            HandoffTicket.status == HandoffStatus.OPEN,
            HandoffTicket.normalized_question == normalized,
        )
    ).first()
    if exact is not None:
        return exact
    open_rows = db.exec(
        select(HandoffTicket).where(
            HandoffTicket.business_id == business_id,
            HandoffTicket.status == HandoffStatus.OPEN,
        )
    ).all()
    return _similarity_match(question, open_rows)


@dataclass(frozen=True)
class TicketOutcome:
    ticket: HandoffTicket | None
    created: bool
    topic: str | None


def record_ticket(
    db: Session,
    *,
    business_id: UUID,
    conversation_id: UUID,
    message_id: UUID,
    question: str,
    reason: HandoffReason,
    summary: str | None,
) -> TicketOutcome:
    """Create or reuse an open ticket for this normalized question."""
    existing = find_open_ticket(db, business_id, question)
    now = _now()
    if existing is not None:
        existing.count = int(existing.count or 1) + 1
        existing.last_seen = now
        existing.message_id = message_id
        if not existing.topic:
            existing.topic = topic_phrase(question)
        db.add(existing)
        ensure_link(db, existing.id, conversation_id)
        db.commit()
        db.refresh(existing)
        return TicketOutcome(existing, False, existing.topic)

    topic = topic_phrase(question)
    trigger = trigger_for_reason(reason)
    ticket = HandoffTicket(
        conversation_id=conversation_id,
        business_id=business_id,
        reason=reason,
        status=HandoffStatus.OPEN,
        message_id=message_id,
        question=question,
        summary=summary,
        topic=topic,
        trigger=trigger,
        count=1,
        first_seen=now,
        last_seen=now,
        normalized_question=normalize_question(question),
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    ensure_link(db, ticket.id, conversation_id)
    db.commit()
    db.refresh(ticket)
    return TicketOutcome(ticket, True, topic)


def attach_email(db: Session, conversation_id: UUID, email: str) -> list[HandoffTicket]:
    tickets = open_tickets_for_conversation(db, conversation_id)
    for ticket in tickets:
        ticket.contact_email = email
        db.add(ticket)
    if tickets:
        db.commit()
        for ticket in tickets:
            db.refresh(ticket)
    return tickets
