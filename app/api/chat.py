from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.database import get_session
from app.db.models import (
    Business,
    Conversation,
    HandoffStatus,
    HandoffTicket,
    Message,
    MessageRole,
)
from app.services.rag.observe import chat_event
from app.services.rag.pipeline import run_turn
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


@router.post("/business/{business_id}/chat")
def chat(
    business_id: UUID,
    request: ChatRequest,
    db: SessionDep,
):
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

    result = run_turn(
        db,
        business,
        history,
        question,
        request.top_k,
        has_open_ticket=existing_ticket is not None,
    )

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

    response = {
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
        conversation_id=response["conversation_id"],
        message_id=response["message_id"],
        handoff_created=created,
    )
    return response


@router.get("/business/{business_id}/handoff-tickets")
def list_ticket(
    business_id: UUID,
    db: SessionDep,
    status: HandoffStatus = HandoffStatus.OPEN,
):
    tickets = db.exec(
        select(HandoffTicket)
        .where(
            HandoffTicket.business_id == business_id,
            HandoffTicket.status == status,
        )
        .order_by(col(HandoffTicket.created_at).desc())
    ).all()

    return [
        {
            "ticket_id": str(ticket.id),
            "conversation_id": str(ticket.conversation_id),
            "reason": ticket.reason,
            "status": ticket.status,
            "created_at": ticket.created_at.isoformat() if ticket.created_at else None,
        }
        for ticket in tickets
    ]


@router.patch("/business/{business_id}/handoff-tickets/{ticket_id}/close")
def close_ticket(
    business_id: UUID,
    ticket_id: UUID,
    db: SessionDep,
):
    ticket = db.get(HandoffTicket, ticket_id)
    if ticket is None or ticket.business_id != business_id:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.status = HandoffStatus.CLOSED
    db.add(ticket)
    db.commit()

    return {
        "ticket_id": str(ticket.id),
        "status": ticket.status,
    }
