import re
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from app.db.database import get_session
from app.db.models import Business, BusinessVoice, Document, DocumentStatus
from app.services.businesses import delete_business_records

router = APIRouter(tags=["business"])

SessionDep = Annotated[Session, Depends(get_session)]


class BusinessCreate(BaseModel):
    name: str


class BusinessPatch(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    voice: Literal["assistant", "first_person"] | None = None


def _voice_value(business: Business) -> str:
    voice = getattr(business, "voice", None)
    if voice is None:
        return BusinessVoice.ASSISTANT.value
    return voice.value if isinstance(voice, BusinessVoice) else str(voice)


def _business_payload(business: Business) -> dict:
    return {
        "id": str(business.id),
        "name": business.name,
        "slug": business.slug,
        "description": business.description,
        "voice": _voice_value(business),
    }


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def _unique_slug(db: Session, base: str) -> str:
    candidate = base
    suffix = 2
    while db.exec(select(Business).where(Business.slug == candidate)).first() is not None:
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


@router.post("/business", status_code=201)
def create_business(request: BusinessCreate, db: SessionDep) -> dict:
    name = request.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Name cannot be empty")

    base = _slugify(name)
    if not base:
        raise HTTPException(status_code=400, detail="Name must contain letters or numbers")

    business = Business(name=name, slug=_unique_slug(db, base))
    db.add(business)
    db.commit()
    db.refresh(business)
    return {"id": str(business.id), "name": business.name}


@router.get("/business")
def list_businesses(db: SessionDep) -> list[dict]:
    businesses = db.exec(select(Business).order_by(col(Business.created_at).desc())).all()
    return [{"id": str(business.id), "name": business.name} for business in businesses]


@router.get("/business/{business_id}")
def get_business(business_id: UUID, db: SessionDep) -> dict:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")
    return _business_payload(business)


@router.patch("/business/{business_id}")
def update_business(business_id: UUID, request: BusinessPatch, db: SessionDep) -> dict:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")
    if request.name is not None:
        name = request.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Name cannot be empty")
        business.name = name
    if request.voice is not None:
        business.voice = BusinessVoice(request.voice)
    db.add(business)
    db.commit()
    db.refresh(business)
    return _business_payload(business)


@router.delete("/business/{business_id}", status_code=204)
def delete_business(business_id: UUID, db: SessionDep) -> Response:
    if not delete_business_records(db, business_id):
        raise HTTPException(status_code=404, detail="Business not found")
    db.commit()
    return Response(status_code=204)


@router.get("/business/{business_id}/starters")
def list_starters(business_id: UUID, db: SessionDep) -> dict:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")
    documents = db.exec(select(Document).where(Document.business_id == business.id)).all()
    processed = sum(1 for document in documents if document.status == DocumentStatus.PROCESSED)
    questions = list(business.starter_questions or []) if processed else []
    return {
        "questions": questions,
        "processed_count": processed,
        "document_count": len(documents),
    }
