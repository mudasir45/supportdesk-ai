from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db.models import Business, Conversation, Message, MessageRole
from app.db.database import get_session

router = APIRouter(tags=["feedback"])

SessionDep = Annotated[Session, Depends(get_session)]

class FeedbackRequest(BaseModel):
    rating: str # "up" or "down"
  

@router.post("/business/{business_id}/messages/{message_id}/feedback")
def giv_feedback(
    business_id: UUID,
    message_id: UUID,
    request: FeedbackRequest,
    db: SessionDep,
):
    if request.rating not in ["up", "down"]:
        raise HTTPException(status_code=400, detail="Rating must be 'up' or 'down'")

    message = db.get(Message, message_id)
    if message is None or message.role != MessageRole.ASSISTANT:
        raise HTTPException(status_code=404, detail="Assistant message not found")

    conversation = db.get(Conversation, message.conversation_id)
    if conversation is None or conversation.business_id != business_id:
        raise HTTPException(status_code=404, detail="Assistant message not found in this conversation")
    
    message.feedback = request.rating
    db.add(message)
    db.commit()

    return {
        "message_id": str(message.id),
        "feedback": message.feedback,
    }