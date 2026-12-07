from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, col, delete, select

from app.db.database import engine
from app.db.models import (
    Business,
    Conversation,
    Document,
    DocumentChunk,
    HandoffTicket,
    Message,
)
from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


def delete_business(session: Session, business_id) -> None:
    conversation_ids = list(
        session.exec(
            select(Conversation.id).where(Conversation.business_id == business_id)
        ).all()
    )
    if conversation_ids:
        session.exec(
            delete(HandoffTicket).where(
                col(HandoffTicket.conversation_id).in_(conversation_ids)
            )
        )
        session.exec(
            delete(Message).where(col(Message.conversation_id).in_(conversation_ids))
        )
        session.exec(
            delete(Conversation).where(col(Conversation.id).in_(conversation_ids))
        )
    session.exec(delete(DocumentChunk).where(DocumentChunk.business_id == business_id))
    session.exec(delete(Document).where(Document.business_id == business_id))
    session.exec(delete(Business).where(Business.id == business_id))
    session.commit()


@pytest.fixture
def business(db: Session) -> Iterator[Business]:
    row = Business(
        name="Phase 1 fixture",
        slug=f"phase1-{uuid4().hex[:12]}",
        description="shared fixture description",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    try:
        yield row
    finally:
        delete_business(db, row.id)
