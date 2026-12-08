import asyncio
import threading
from collections.abc import AsyncIterator, Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, EmailStr
from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.database import engine, get_session
from app.db.models import (
    Business,
    Conversation,
    HandoffStatus,
    HandoffTicket,
    Message,
    MessageRole,
)
from app.services.rag.limits import check_chat_rate_limits, check_message_length, client_ip
from app.services.rag.observe import chat_event
from app.services.tickets import (
    attach_email,
    linked_conversation_ids,
    open_ticket_for_conversation,
    record_ticket,
)
from app.services.rag.talk import generate_ticket_note
from app.services.rag.pipeline import (
    StatusUpdate,
    TextDelta,
    TextReplace,
    TurnFinished,
    TurnResult,
    iter_turn,
    run_turn,
)
from app.services.rag.schemas import ChatTurn

router = APIRouter(tags=["chat"])

SessionDep = Annotated[Session, Depends(get_session)]


class ChatRequest(BaseModel):
    question: str
    conversation_id: UUID | None = None
    top_k: int = 5


def _recent_history(db: Session, conversation_id: UUID) -> list[ChatTurn]:
    rows = db.exec(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(col(Message.created_at).desc(), col(Message.id).desc())
        .limit(max(settings.history_turns, 8))
    ).all()
    turns: list[ChatTurn] = []
    for row in reversed(rows):
        if row.role == MessageRole.SYSTEM:
            continue
        role = "user" if row.role == MessageRole.USER else "assistant"
        turns.append(ChatTurn(role=role, content=row.content))
    return turns


def _open_ticket(db: Session, conversation_id: UUID) -> HandoffTicket | None:
    return open_ticket_for_conversation(db, conversation_id)


def _count_trailing_misses(db: Session, conversation_id: UUID) -> int:
    rows = db.exec(
        select(Message)
        .where(
            Message.conversation_id == conversation_id,
            Message.role == MessageRole.ASSISTANT,
        )
        .order_by(col(Message.created_at).desc(), col(Message.id).desc())
    ).all()
    count = 0
    for row in rows:
        trace = row.trace or {}
        if trace.get("intent") in ("business", "overview") and trace.get("answerability") == "none":
            count += 1
            continue
        break
    return count


def _count_off_topic(db: Session, conversation_id: UUID) -> int:
    rows = db.exec(
        select(Message).where(Message.conversation_id == conversation_id)
    ).all()
    count = 0
    for row in rows:
        if row.role != MessageRole.ASSISTANT:
            continue
        trace = row.trace or {}
        if (
            trace.get("intent") == "out_of_scope"
            or trace.get("mode") == "out_of_scope"
            or trace.get("answerability") == "unrelated"
        ):
            count += 1
    return count


def _prepare(
    db: Session,
    business_id: UUID,
    request: ChatRequest,
) -> tuple[Business, Conversation, Message, list[ChatTurn], HandoffTicket | None, str, int, int]:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    question = check_message_length(request.question)

    if request.conversation_id is not None:
        conversation = db.get(Conversation, request.conversation_id)
        if conversation is None or conversation.business_id != business_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = Conversation(business_id=business_id)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    history = _recent_history(db, conversation.id)
    existing_ticket = _open_ticket(db, conversation.id)
    prior_off_topic = _count_off_topic(db, conversation.id)
    prior_misses = _count_trailing_misses(db, conversation.id)
    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=question,
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    return (
        business,
        conversation,
        user_message,
        history,
        existing_ticket,
        question,
        prior_off_topic,
        prior_misses,
    )


def _persist_answer(
    db: Session,
    business_id: UUID,
    conversation: Conversation,
    user_message: Message,
    question: str,
    existing_ticket: HandoffTicket | None,
    result: TurnResult,
) -> dict[str, object]:
    assistant_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=result.answer,
        trace=result.trace,
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    ticket: HandoffTicket | None = None
    created = False
    topic: str | None = None
    if result.create_ticket and result.reason is not None:
        outcome = record_ticket(
            db,
            business_id=business_id,
            conversation_id=conversation.id,
            message_id=user_message.id,
            question=question,
            reason=result.reason,
            summary=result.summary,
        )
        ticket = outcome.ticket
        created = outcome.created
        topic = outcome.topic
    elif existing_ticket is not None and result.mode == "handoff":
        ticket = existing_ticket
        topic = existing_ticket.topic

    has_email = bool(ticket and ticket.contact_email)
    show_note = bool(result.show_note and ticket is not None)
    ticket_note: str | None = None
    if show_note and ticket is not None:
        history = _recent_history(db, conversation.id)
        reason = result.reason.value if result.reason else "not_in_docs"
        business = db.get(Business, business_id)
        ticket_note = generate_ticket_note(
            ticket_created=created,
            topic=topic,
            has_email=has_email,
            question=question,
            history=history,
            trigger=reason,
            topic_phrase=question,
            voice=str(result.trace.get("voice") or "assistant"),
            business_name=business.name if business is not None else "",
        )
        trace = dict(assistant_message.trace or {})
        trace["ticket_note"] = ticket_note
        trace["has_email"] = has_email
        trace["show_note"] = True
        assistant_message.trace = trace
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)

    response: dict[str, object] = {
        "answer": result.answer,
        "mode": result.mode,
        "conversation_id": str(conversation.id),
        "message_id": str(assistant_message.id),
        "sources": result.sources,
        "handoff_created": created,
        "ticket_created": created,
        "ticket_topic": topic,
        "ticket_note": ticket_note,
        "has_email": has_email,
        "show_note": show_note,
        "offer_email": show_note,
        "ticket_id": str(ticket.id) if ticket else None,
        "handoff_reason": result.reason.value if result.reason else None,
    }
    chat_event(
        result.trace,
        business_id=str(business_id),
        conversation_id=str(response["conversation_id"]),
        message_id=str(response["message_id"]),
        handoff_created=created,
    )
    return response


@router.post("/business/{business_id}/chat")
def chat(
    business_id: UUID,
    request: ChatRequest,
    db: SessionDep,
    http: Request,
):
    check_chat_rate_limits(
        client_ip(http),
        str(request.conversation_id) if request.conversation_id else None,
    )
    (
        business,
        conversation,
        user_message,
        history,
        existing_ticket,
        question,
        prior_off_topic,
        prior_misses,
    ) = _prepare(db, business_id, request)
    result = run_turn(
        db,
        business,
        history,
        question,
        request.top_k,
        has_open_ticket=existing_ticket is not None,
        prior_off_topic=prior_off_topic,
        prior_misses=prior_misses,
    )
    return _persist_answer(
        db,
        business_id,
        conversation,
        user_message,
        question,
        existing_ticket,
        result,
    )


def _stream_events(business_id: UUID, request: ChatRequest) -> Iterator[ServerSentEvent]:
    with Session(engine) as db:
        (
            business,
            conversation,
            user_message,
            history,
            existing_ticket,
            question,
            prior_off_topic,
            prior_misses,
        ) = _prepare(db, business_id, request)
        result: TurnResult | None = None
        for update in iter_turn(
            db,
            business,
            history,
            question,
            request.top_k,
            has_open_ticket=existing_ticket is not None,
            prior_off_topic=prior_off_topic,
            prior_misses=prior_misses,
        ):
            if isinstance(update, StatusUpdate):
                yield ServerSentEvent(data={"phase": update.phase}, event="status")
            elif isinstance(update, TextDelta):
                yield ServerSentEvent(data={"text": update.text}, event="delta")
            elif isinstance(update, TextReplace):
                yield ServerSentEvent(data={"text": update.text}, event="replace")
            elif isinstance(update, TurnFinished):
                result = update.result
        if result is None:
            raise RuntimeError("The turn finished without an answer")
        payload = _persist_answer(
            db,
            business_id,
            conversation,
            user_message,
            question,
            existing_ticket,
            result,
        )
        yield ServerSentEvent(data=payload, event="done")


def _require_stream_target(
    business_id: UUID,
    request: ChatRequest,
    db: SessionDep,
    http: Request,
) -> None:
    """Reject a stream before the SSE response starts."""
    check_message_length(request.question)
    check_chat_rate_limits(
        client_ip(http),
        str(request.conversation_id) if request.conversation_id else None,
    )
    if db.get(Business, business_id) is None:
        raise HTTPException(status_code=404, detail="Business not found")
    if request.conversation_id is not None:
        conversation = db.get(Conversation, request.conversation_id)
        if conversation is None or conversation.business_id != business_id:
            raise HTTPException(status_code=404, detail="Conversation not found")


async def _chat_events(business_id: UUID, request: ChatRequest) -> AsyncIterator[ServerSentEvent]:
    """Stream one answer. The database work stays on a single thread.

    Validation happens before this generator starts. Raising HTTPException
    from inside an SSE generator does not become an HTTP status.
    """
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[object] = asyncio.Queue()
    finished = object()

    def produce() -> None:
        try:
            for event in _stream_events(business_id, request):
                loop.call_soon_threadsafe(queue.put_nowait, event)
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
            loop.call_soon_threadsafe(
                queue.put_nowait,
                ServerSentEvent(data={"detail": detail}, event="error"),
            )
        except Exception:
            loop.call_soon_threadsafe(
                queue.put_nowait,
                ServerSentEvent(
                    data={"detail": "The assistant could not finish that answer."},
                    event="error",
                ),
            )
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, finished)

    threading.Thread(target=produce, name="chat-stream", daemon=True).start()

    while True:
        item = await queue.get()
        if item is finished:
            break
        if isinstance(item, ServerSentEvent):
            yield item


@router.post(
    "/business/{business_id}/chat/stream",
    response_class=EventSourceResponse,
)
async def chat_stream(
    business_id: UUID,
    request: ChatRequest,
    _: Annotated[None, Depends(_require_stream_target)],
) -> AsyncIterator[ServerSentEvent]:
    async for event in _chat_events(business_id, request):
        yield event


class TicketResolveRequest(BaseModel):
    owner_reply: str | None = None


def _ticket_summary(ticket: HandoffTicket) -> dict[str, object]:
    return {
        "ticket_id": str(ticket.id),
        "conversation_id": str(ticket.conversation_id),
        "reason": ticket.reason,
        "status": ticket.status,
        "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        "question": ticket.question,
        "summary": ticket.summary,
        "owner_reply": ticket.owner_reply or ticket.admin_reply,
        "topic": ticket.topic,
        "trigger": ticket.trigger,
        "count": ticket.count,
        "first_seen": ticket.first_seen.isoformat() if ticket.first_seen else None,
        "last_seen": ticket.last_seen.isoformat() if ticket.last_seen else None,
        "contact_email": ticket.contact_email,
        "admin_reply": ticket.admin_reply or ticket.owner_reply,
        "replied_at": ticket.replied_at.isoformat() if ticket.replied_at else None,
    }


def _message_role(row: Message) -> str:
    if row.trace and row.trace.get("source") == "owner":
        return "owner"
    return row.role.value


def _conversation_messages(db: Session, conversation_id: UUID) -> list[dict[str, object]]:
    rows = db.exec(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(col(Message.created_at), col(Message.id))
    ).all()
    return [
        {
            "message_id": str(row.id),
            "role": _message_role(row),
            "content": row.content,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
        if row.role != MessageRole.SYSTEM
    ]


def _owner_message(
    db: Session, ticket: HandoffTicket, conversation_id: UUID
) -> Message | None:
    rows = db.exec(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(col(Message.created_at).desc(), col(Message.id).desc())
    ).all()
    ticket_id = str(ticket.id)
    for row in rows:
        if row.trace and row.trace.get("source") == "owner" and row.trace.get("ticket_id") == ticket_id:
            return row
    return None


def _write_owner_messages(db: Session, ticket: HandoffTicket, reply: str) -> Message:
    written: Message | None = None
    for conversation_id in linked_conversation_ids(db, ticket):
        existing = _owner_message(db, ticket, conversation_id)
        if existing is not None:
            existing.content = reply
            existing.trace = {"source": "owner", "ticket_id": str(ticket.id)}
            db.add(existing)
            written = existing
            continue
        message = Message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=reply,
            trace={"source": "owner", "ticket_id": str(ticket.id)},
        )
        db.add(message)
        written = message
    if written is None:
        message = Message(
            conversation_id=ticket.conversation_id,
            role=MessageRole.ASSISTANT,
            content=reply,
            trace={"source": "owner", "ticket_id": str(ticket.id)},
        )
        db.add(message)
        written = message
    return written


def _save_owner_reply(db: Session, ticket: HandoffTicket, reply: str) -> Message:
    """Persist the owner reply on the ticket and as a chat message customers can see."""
    from datetime import UTC, datetime

    ticket.owner_reply = reply
    ticket.admin_reply = reply
    ticket.replied_at = datetime.now(UTC)
    message = _write_owner_messages(db, ticket, reply)
    db.add(ticket)
    db.commit()
    db.refresh(message)
    db.refresh(ticket)
    return message


def _backfill_owner_messages(db: Session, conversation_id: UUID) -> None:
    """Turn older ticket.owner_reply values into chat messages when missing."""
    tickets = db.exec(
        select(HandoffTicket).where(HandoffTicket.conversation_id == conversation_id)
    ).all()
    changed = False
    for ticket in tickets:
        reply = (ticket.admin_reply or ticket.owner_reply or "").strip()
        if not reply:
            continue
        if _owner_message(db, ticket, ticket.conversation_id) is not None:
            continue
        _write_owner_messages(db, ticket, reply)
        changed = True
    if changed:
        db.commit()


@router.get("/business/{business_id}/handoff-tickets")
def list_ticket(
    business_id: UUID,
    db: SessionDep,
    status: HandoffStatus = HandoffStatus.OPEN,
):
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    tickets = db.exec(
        select(HandoffTicket)
        .where(
            HandoffTicket.business_id == business_id,
            HandoffTicket.status == status,
        )
        .order_by(
            col(HandoffTicket.count).desc(),
            col(HandoffTicket.last_seen).desc(),
            col(HandoffTicket.created_at).desc(),
        )
    ).all()

    return [_ticket_summary(ticket) for ticket in tickets]


@router.get("/business/{business_id}/handoff-tickets/{ticket_id}")
def get_ticket(
    business_id: UUID,
    ticket_id: UUID,
    db: SessionDep,
):
    ticket = db.get(HandoffTicket, ticket_id)
    if ticket is None or ticket.business_id != business_id:
        raise HTTPException(status_code=404, detail="Ticket not found")

    for conversation_id in linked_conversation_ids(db, ticket):
        _backfill_owner_messages(db, conversation_id)
    return {
        **_ticket_summary(ticket),
        "conversation_ids": [str(item) for item in linked_conversation_ids(db, ticket)],
        "messages": _conversation_messages(db, ticket.conversation_id),
    }


class ContactRequest(BaseModel):
    email: EmailStr


@router.post("/business/{business_id}/conversations/{conversation_id}/contact")
def attach_conversation_email(
    business_id: UUID,
    conversation_id: UUID,
    request: ContactRequest,
    db: SessionDep,
):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None or conversation.business_id != business_id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    tickets = attach_email(db, conversation.id, str(request.email))
    return {
        "conversation_id": str(conversation.id),
        "email": str(request.email),
        "updated": len(tickets),
    }


@router.get("/business/{business_id}/conversations/{conversation_id}/messages")
def list_conversation_messages(
    business_id: UUID,
    conversation_id: UUID,
    db: SessionDep,
):
    conversation = db.get(Conversation, conversation_id)
    if conversation is None or conversation.business_id != business_id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    _backfill_owner_messages(db, conversation.id)
    return {
        "conversation_id": str(conversation.id),
        "messages": _conversation_messages(db, conversation.id),
    }


@router.patch("/business/{business_id}/handoff-tickets/{ticket_id}/close")
def close_ticket(
    business_id: UUID,
    ticket_id: UUID,
    db: SessionDep,
    request: TicketResolveRequest = TicketResolveRequest(),
):
    ticket = db.get(HandoffTicket, ticket_id)
    if ticket is None or ticket.business_id != business_id:
        raise HTTPException(status_code=404, detail="Ticket not found")

    cleaned = (request.owner_reply or "").strip()
    if cleaned:
        _save_owner_reply(db, ticket, cleaned)
    ticket.status = HandoffStatus.CLOSED
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    return _ticket_summary(ticket)


@router.patch("/business/{business_id}/handoff-tickets/{ticket_id}/reply")
def reply_ticket(
    business_id: UUID,
    ticket_id: UUID,
    request: TicketResolveRequest,
    db: SessionDep,
):
    ticket = db.get(HandoffTicket, ticket_id)
    if ticket is None or ticket.business_id != business_id:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.status != HandoffStatus.OPEN:
        raise HTTPException(status_code=400, detail="Closed tickets cannot be updated")

    reply = (request.owner_reply or "").strip()
    if not reply:
        raise HTTPException(status_code=400, detail="Reply cannot be empty")

    _save_owner_reply(db, ticket, reply)
    ticket.status = HandoffStatus.CLOSED
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return _ticket_summary(ticket)
