from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import Business, HandoffTicket, TicketConversation
from app.services.rag.generation import GroundedAnswer
from app.services.rag.schemas import Route


def _route(intent: str, question: str, frustrated: bool = False) -> Route:
    return Route(intent=intent, standalone_query=question, frustrated=frustrated)  # type: ignore[arg-type]


def _post(client: TestClient, business_id, question: str, conversation_id: str | None = None):
    payload: dict[str, str] = {"question": question}
    if conversation_id is not None:
        payload["conversation_id"] = conversation_id
    return client.post(f"/business/{business_id}/chat", json=payload)


def _none_answer(*args, **kwargs) -> GroundedAnswer:
    return GroundedAnswer(
        "none",
        "Booking is not in the documents. They cover a training roadmap.",
        [],
        "booking",
    )


def _full_answer(*args, **kwargs) -> GroundedAnswer:
    return GroundedAnswer("full", "The roadmap covers FastAPI and RAG.", [], None)


def test_genuine_miss_creates_one_ticket_without_requiring_the_id(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("business", args[-1]), "gpt-4o-mini"),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", lambda *args, **kwargs: [])
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", _none_answer)

    body = _post(client, business.id, "how can I book a service?").json()
    assert body["ticket_created"] is True
    assert body["ticket_topic"]
    assert "ticket_id" in body  # kept for compatibility; UI must not require it
    assert body["mode"] == "handoff"
    tickets = db.exec(
        select(HandoffTicket).where(HandoffTicket.business_id == business.id)
    ).all()
    assert len(tickets) == 1
    assert tickets[0].count == 1
    assert tickets[0].question == "how can I book a service?"


def test_same_question_increments_count_across_conversations(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("business", args[-1]), "gpt-4o-mini"),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", lambda *args, **kwargs: [])
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", _none_answer)

    first = _post(client, business.id, "How can I book a service?").json()
    second = _post(client, business.id, "how can I book a service?").json()
    assert first["ticket_created"] is True
    assert second["ticket_created"] is False
    db.expire_all()
    tickets = db.exec(
        select(HandoffTicket).where(HandoffTicket.business_id == business.id)
    ).all()
    assert len(tickets) == 1
    assert tickets[0].count == 2
    links = db.exec(
        select(TicketConversation).where(TicketConversation.ticket_id == tickets[0].id)
    ).all()
    assert len({link.conversation_id for link in links}) == 2


def test_partial_and_full_answers_do_not_create_tickets(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace
    from uuid import uuid4

    fake = SimpleNamespace(
        chunk=SimpleNamespace(
            id=uuid4(),
            document_id=uuid4(),
            chunk_index=0,
            chunk_text="FastAPI",
            section_path=None,
        ),
        similarity=1.0,
        distance=0.0,
    )
    monkeypatch.setattr("app.services.rag.pipeline._knowledge_rows", lambda *args, **kwargs: [fake])
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("business", args[-1]), None),
    )
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_from_chunks",
        lambda *args, **kwargs: GroundedAnswer("partial", "We cover FastAPI.", [], "booking"),
    )

    partial = _post(client, business.id, "what is FastAPI and how do I book?").json()
    assert partial["ticket_created"] is False
    assert partial["mode"] == "partial"

    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", _full_answer)
    full = _post(client, business.id, "what is FastAPI?").json()
    assert full["ticket_created"] is False
    assert full["mode"] == "grounded"
    assert (
        db.exec(select(HandoffTicket).where(HandoffTicket.business_id == business.id)).all()
        == []
    )


def test_greeting_and_off_topic_do_not_create_tickets(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_conversation_reply",
        lambda *args, **kwargs: "Glad that worked.",
    )
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_decline_reply",
        lambda *args, **kwargs: "I can only help with this business.",
    )
    hi = _post(client, business.id, "perfect!").json()
    assert hi["mode"] == "conversation"
    assert hi["ticket_created"] is False
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("out_of_scope", "n8n"), None),
    )
    off = _post(client, business.id, "tell me about n8n").json()
    assert off["mode"] == "out_of_scope"
    assert off["ticket_created"] is False
    assert (
        db.exec(select(HandoffTicket).where(HandoffTicket.business_id == business.id)).all()
        == []
    )


def test_frustrated_and_human_request_create_tickets(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("business", args[-1], frustrated=True), None),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", lambda *args, **kwargs: [])
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", _full_answer)
    frustrated = _post(client, business.id, "this is useless").json()
    assert frustrated["ticket_created"] is True

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("human_request", args[-1]), None),
    )
    human = _post(client, business.id, "I want to talk to a human").json()
    assert human["ticket_created"] is True
    assert (
        len(
            db.exec(select(HandoffTicket).where(HandoffTicket.business_id == business.id)).all()
        )
        == 2
    )


def test_email_attaches_and_admin_reply_appears_in_message_list(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("human_request", args[-1]), None),
    )
    created = _post(client, business.id, "I need a person").json()
    conversation_id = created["conversation_id"]
    ticket_id = created["ticket_id"]

    bad = client.post(
        f"/business/{business.id}/conversations/{conversation_id}/contact",
        json={"email": "not-an-email"},
    )
    assert bad.status_code == 422

    contact = client.post(
        f"/business/{business.id}/conversations/{conversation_id}/contact",
        json={"email": "ada@example.com"},
    )
    assert contact.status_code == 200
    assert contact.json()["updated"] == 1

    listed = client.get(f"/business/{business.id}/handoff-tickets?status=open")
    assert listed.json()[0]["contact_email"] == "ada@example.com"
    assert listed.json()[0]["count"] == 1
    assert listed.json()[0]["trigger"] == "user_requested"

    replied = client.patch(
        f"/business/{business.id}/handoff-tickets/{ticket_id}/reply",
        json={"owner_reply": "We can help on Monday."},
    )
    assert replied.status_code == 200
    assert replied.json()["status"] == "closed"
    assert replied.json()["admin_reply"] == "We can help on Monday."
    assert replied.json()["replied_at"]

    synced = client.get(
        f"/business/{business.id}/conversations/{conversation_id}/messages"
    )
    assert any(
        message["role"] == "owner" and message["content"] == "We can help on Monday."
        for message in synced.json()["messages"]
    )
