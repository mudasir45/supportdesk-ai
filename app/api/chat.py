from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from app.db.models import Business, Converstation, Message, MessageRole
from app.db.database import get_session
from app.services.chat import generate_answer
from app.services.retrieval import retrieve_chunks

router = APIRouter(tags=["chat"])

FALLBACK_ANSWER = "I don't have this information in my documents."

SessionDep = Annotated[Session, Depends(get_session)]

class chatRequest(BaseModel):
    question: str
    converstation_id: UUID | None = None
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
    
    # 1. Find or create the converstation
    if request.converstation_id is not None:
        converstation = db.get(Converstation, request.converstation_id)
        if converstation is None or converstation.business_id != business_id:
            raise HTTPException(status_code=404, detail="Converstation not found")
    else:
        converstation = Converstation(business_id=business_id)
        db.add(converstation)
        db.commit()
        db.refresh(converstation)
    
    # 2. Save the customer's message
    db.add(Message(conversation_id=converstation.id, role=MessageRole.USER, content=request.question))
    db.commit()

    # 3. Retrieve this business's closest chunks
    results = retrieve_chunks(db, business_id=business_id, question=request.question, top_k=request.top_k)

    # 4. No chunks at all -> fallback WITHOUT calling the LLM
    if not results:
        answer = FALLBACK_ANSWER
        sources = []
    else:
        answer = generate_answer(request.question, results)
        sources = [
            {
                "chunk_id": str(result.chunk.id),
                "document_id": str(result.chunk.document_id),
                "chunk_index": result.chunk.chunk_index,
                "similarity": round(result.similarity, 4),
            }
        for result in results
    ]

    # 5. Save the assistant's message
    db.add(Message(conversation_id=converstation.id, role=MessageRole.ASSISTANT, content=answer))
    db.commit()

    return {
        "answer": answer,
        "conversation_id": converstation.id,
        "sources": sources,
    }