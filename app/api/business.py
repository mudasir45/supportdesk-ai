import re
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, col, select

from app.db.database import get_session
from app.db.models import Business

router = APIRouter(tags=["business"])

SessionDep = Annotated[Session, Depends(get_session)]


class BusinessCreate(BaseModel):
    name: str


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
