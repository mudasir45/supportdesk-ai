from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db.database import engine
from app.db.models import Business
from app.main import app
from app.services.businesses import delete_business_records
from app.services.rag.limits import reset_rate_limits


@pytest.fixture(autouse=True)
def _stub_ticket_topic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.tickets.label_ticket_topic",
        lambda question: question.strip()[:40] or "Question",
    )
    monkeypatch.setattr(
        "app.services.rag.talk.generate_ticket_note",
        lambda **kwargs: (
            "The team will review this."
            if not kwargs.get("has_email")
            else "The team will write back using the address you left."
        ),
    )
    monkeypatch.setattr(
        "app.api.chat.generate_ticket_note",
        lambda **kwargs: (
            "The team will review this."
            if not kwargs.get("has_email")
            else "The team will write back using the address you left."
        ),
    )


@pytest.fixture(autouse=True)
def _clear_chat_rate_limits() -> Iterator[None]:
    reset_rate_limits()
    yield
    reset_rate_limits()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def db() -> Iterator[Session]:
    with Session(engine) as session:
        yield session


def delete_business(session: Session, business_id) -> None:
    session.expire_all()
    delete_business_records(session, business_id)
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
    business_id = row.id
    try:
        yield row
    finally:
        delete_business(db, business_id)
