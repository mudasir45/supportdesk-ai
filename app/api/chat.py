import asyncio
import threading
from collections.abc import AsyncIterator, Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel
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
from app.services.rag.observe import chat_event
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
        .limit(settings.history_turns)
    ).all()
    turns: list[ChatTurn] = []
    for row in reversed(rows):
        if row.role == MessageRole.SYSTEM:
            continue
        role = "user" if row.role == MessageRole.USER else "assistant"
        turns.append(ChatTurn(role=role, content=row.content))
    return turns


def _open_ticket(db: Session, conversation_id: UUID) -> HandoffTicket | None:
    return db.exec(
        select(HandoffTicket).where(
            HandoffTicket.conversation_id == conversation_id,
            HandoffTicket.status == HandoffStatus.OPEN,
        )
    ).first()


def _prepare(
    db: Session,
    business_id: UUID,
    request: ChatRequest,
) -> tuple[Business, Conversation, Message, list[ChatTurn], HandoffTicket | None, str]:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")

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
    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=question,
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    return business, conversation, user_message, history, existing_ticket, question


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
    if result.mode == "handoff":
        if result.create_ticket and result.reason is not None and existing_ticket is None:
            ticket = HandoffTicket(
                conversation_id=conversation.id,
                business_id=business_id,
                reason=result.reason,
                status=HandoffStatus.OPEN,
                message_id=user_message.id,
                question=question,
                summary=result.summary,
            )
            db.add(ticket)
            db.commit()
            db.refresh(ticket)
            created = True
        else:
            ticket = existing_ticket

    response: dict[str, object] = {
        "answer": result.answer,
        "mode": result.mode,
        "conversation_id": str(conversation.id),
        "message_id": str(assistant_message.id),
        "sources": result.sources,
        "handoff_created": created,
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
):
    business, conversation, user_message, history, existing_ticket, question = _prepare(
        db, business_id, request
    )
    result = run_turn(
        db,
        business,
        history,
        question,
        request.top_k,
        has_open_ticket=existing_ticket is not None,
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
        business, conversation, user_message, history, existing_ticket, question = _prepare(
            db, business_id, request
        )
        result: TurnResult | None = None
        for update in iter_turn(
            db,
            business,
            history,
            question,
            request.top_k,
            has_open_ticket=existing_ticket is not None,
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
) -> None:
    """Reject a stream before the SSE response starts."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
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
        "owner_reply": ticket.owner_reply,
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


def _owner_message(db: Session, ticket: HandoffTicket) -> Message | None:
    rows = db.exec(
        select(Message)
        .where(Message.conversation_id == ticket.conversation_id)
        .order_by(col(Message.created_at).desc(), col(Message.id).desc())
    ).all()
    ticket_id = str(ticket.id)
    for row in rows:
        if row.trace and row.trace.get("source") == "owner" and row.trace.get("ticket_id") == ticket_id:
            return row
    return None


def _write_owner_message(db: Session, ticket: HandoffTicket, reply: str) -> Message:
    existing = _owner_message(db, ticket)
    if existing is not None:
        existing.content = reply
        existing.trace = {"source": "owner", "ticket_id": str(ticket.id)}
        db.add(existing)
        return existing
    message = Message(
        conversation_id=ticket.conversation_id,
        role=MessageRole.ASSISTANT,
        content=reply,
        trace={"source": "owner", "ticket_id": str(ticket.id)},
    )
    db.add(message)
    return message


def _save_owner_reply(db: Session, ticket: HandoffTicket, reply: str) -> Message:
    """Persist the owner reply on the ticket and as a chat message customers can see."""
    ticket.owner_reply = reply
    message = _write_owner_message(db, ticket, reply)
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
        reply = (ticket.owner_reply or "").strip()
        if not reply or _owner_message(db, ticket) is not None:
            continue
        _write_owner_message(db, ticket, reply)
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
        .order_by(col(HandoffTicket.created_at).desc())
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

    _backfill_owner_messages(db, ticket.conversation_id)
    return {
        **_ticket_summary(ticket),
        "messages": _conversation_messages(db, ticket.conversation_id),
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
    return _ticket_summary(ticket)
