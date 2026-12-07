from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import Business, HandoffReason, HandoffTicket, Message, MessageRole
from app.services.rag.policy import NO_DOCUMENT_ANSWER
from app.services.rag.schemas import Route


def _post(
    client: TestClient,
    business_id: UUID,
    question: str,
    conversation_id: str | None = None,
) -> dict:
    payload: dict[str, str] = {"question": question}
    if conversation_id is not None:
        payload["conversation_id"] = conversation_id
    response = client.post(f"/business/{business_id}/chat", json=payload)
    assert response.status_code == 200
    return response.json()


def _route(intent: str, question: str) -> Route:
    return Route(intent=intent, standalone_query=question)  # type: ignore[arg-type]


def test_greeting_does_not_retrieve_or_create_ticket(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"retrieve": 0, "answer": 0}

    def retrieve(*args, **kwargs):
        calls["retrieve"] += 1
        return []

    def answer(*args, **kwargs):
        calls["answer"] += 1
        raise AssertionError("grounded generation should not run")

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("conversation", args[-1] if args else "hi"), None),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", retrieve)
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", answer)
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_conversation_reply",
        lambda business_name, question: "Hello. How can I help?",
    )

    body = _post(client, business.id, "hi there")

    assert body["mode"] == "conversation"
    assert body["answer"] == "Hello. How can I help?"
    assert body["handoff_created"] is False
    assert body["ticket_id"] is None
    assert body["handoff_reason"] is None
    assert body["sources"] == []
    assert calls == {"retrieve": 0, "answer": 0}


def test_out_of_scope_does_not_create_ticket(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"retrieve": 0}

    def retrieve(*args, **kwargs):
        calls["retrieve"] += 1
        return []

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("out_of_scope", "teach me n8n"), None),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", retrieve)
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_decline_reply",
        lambda business_name, question: "I can only help with this business.",
    )

    body = _post(client, business.id, "teach me n8n")

    assert body["mode"] == "out_of_scope"
    assert body["handoff_created"] is False
    assert body["ticket_id"] is None
    assert calls["retrieve"] == 0


def test_business_question_with_no_docs_creates_one_ticket(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answer_calls = {"count": 0}

    def answer(*args, **kwargs):
        answer_calls["count"] += 1
        raise AssertionError("generation should be skipped when nothing is retrieved")

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("business", "What is your refund policy?"), "gpt-4o-mini"),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", lambda *args, **kwargs: [])
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", answer)

    question = "What is your refund policy?"
    body = _post(client, business.id, question)

    assert body["mode"] == "handoff"
    assert body["answer"] == NO_DOCUMENT_ANSWER
    assert body["handoff_created"] is True
    assert body["ticket_id"] is not None
    assert body["handoff_reason"] == "not_in_docs"
    assert body["sources"] == []
    assert answer_calls["count"] == 0

    tickets = db.exec(
        select(HandoffTicket).where(
            HandoffTicket.conversation_id == UUID(body["conversation_id"])
        )
    ).all()
    assert len(tickets) == 1
    assert tickets[0].reason == HandoffReason.NOT_IN_DOCS
    assert str(tickets[0].id) == body["ticket_id"]
    assert tickets[0].question == question

    messages = db.exec(
        select(Message)
        .where(Message.conversation_id == UUID(body["conversation_id"]))
        .order_by(Message.created_at)
    ).all()
    user_message = next(row for row in messages if row.role == MessageRole.USER)
    assistant = next(row for row in messages if row.role == MessageRole.ASSISTANT)
    assert tickets[0].message_id == user_message.id
    assert str(tickets[0].message_id) != body["message_id"]
    assert assistant.trace is not None
    assert assistant.trace["intent"] == "business"
    assert assistant.trace["answerability"] == "none"
    assert assistant.trace["mode"] == "handoff"

    again = _post(client, business.id, "And the warranty?", body["conversation_id"])
    assert again["mode"] == "handoff"
    assert again["handoff_created"] is False
    assert again["ticket_id"] == body["ticket_id"]
    tickets_after = db.exec(
        select(HandoffTicket).where(
            HandoffTicket.conversation_id == UUID(body["conversation_id"])
        )
    ).all()
    assert len(tickets_after) == 1
