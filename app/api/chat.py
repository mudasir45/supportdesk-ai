from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db.models import Business, Conversation, Message, MessageRole, HandoffTicket, HandoffStatus, HandoffReason
from app.db.database import get_session
from app.services.chat import generate_answer
from app.services.retrieval import retrieve_chunks

router = APIRouter(tags=["chat"])

FALLBACK_ANSWER = "I don't have this information in my documents."
HANDOFF_THRESHOLD = 0.25

SessionDep = Annotated[Session, Depends(get_session)]

class chatRequest(BaseModel):
    question: str
    conversation_id: UUID | None = None
    top_k: int = 5

    
@router.post("/business/{business_id}/chat")
def chat(
    business_id: UUID,
    request: chatRequest,
    db: SessionDep,
):
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    # 1. Find or create the conversation
    if request.conversation_id is not None:
        conversation = db.get(Conversation, request.conversation_id)
        if conversation is None or conversation.business_id != business_id:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = Conversation(business_id=business_id)
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
    
    # 2. Save the customer's message
    db.add(Message(conversation_id=conversation.id, role=MessageRole.USER, content=request.question))
    db.commit()

    # 3. Retrieve this business's closest chunks
    results = retrieve_chunks(db, business_id=business_id, question=request.question, top_k=request.top_k)

    # 4. Decide: answer, or fallback + handoff ticket 
    top_similarity = results[0].similarity if results else 0
    
    needs_handoff = False
    handoff_reason = None

    if not results:
        answer = FALLBACK_ANSWER
        needs_handoff = True
        handoff_reason = HandoffReason.NOT_IN_DOCS

    else:
        answer = generate_answer(request.question, results)
        if answer == FALLBACK_ANSWER:
            needs_handoff = True
            handoff_reason = HandoffReason.NOT_IN_DOCS
        elif top_similarity < HANDOFF_THRESHOLD:
            # The model answered, but ertrieval was so weak we do not trust it. REplace the risky answer with the fallback.
            answer = FALLBACK_ANSWER
            needs_handoff = True
            handoff_reason = HandoffReason.LOW_CONFIDENCE


    # 5. Save the assistant's message (keep its id for feedback + response)
    assistant_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=answer,
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    # 6. Create the ticket if needed
    ticket = None
    if needs_handoff:
        ticket = HandoffTicket(
            conversation_id=conversation.id,
            business_id=business_id,
            reason=handoff_reason,
            status=HandoffStatus.OPEN,
        )
        db.add(ticket)
        db.commit()
        db.refresh(ticket)

    sources = [] if needs_handoff else [
            {
                "chunk_id": str(result.chunk.id),
                "document_id": str(result.chunk.document_id),
                "chunk_index": result.chunk.chunk_index,
                "similarity": round(result.similarity, 4),
            }
        for result in results
    ]

    return {
        "answer": answer,
        "conversation_id": str(conversation.id),
        "message_id": str(assistant_message.id),
        "sources": sources,
        "handoff_created": ticket is not None,
        "ticket_id": str(ticket.id) if ticket else None,
    }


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
        .order_by(HandoffTicket.created_at.desc())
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

