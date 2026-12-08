from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import Business, HandoffReason, HandoffStatus, HandoffTicket, Message
from app.services.rag.schemas import Route


def _route(intent: str, question: str) -> Route:
    return Route(intent=intent, standalone_query=question)  # type: ignore[arg-type]


def test_owner_can_read_reply_and_resolve_a_ticket(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("human_request", "I need a person"), "gpt-4o-mini"),
    )

    created = client.post(
        f"/business/{business.id}/chat",
        json={"question": "I need a person"},
    )
    assert created.status_code == 200
    body = created.json()
    ticket_id = body["ticket_id"]
    assert ticket_id is not None

    listed = client.get(f"/business/{business.id}/handoff-tickets?status=open")
    assert listed.status_code == 200
    rows = listed.json()
    assert len(rows) == 1
    assert rows[0]["ticket_id"] == ticket_id
    assert rows[0]["question"] == "I need a person"
    assert rows[0]["owner_reply"] is None

    detail = client.get(f"/business/{business.id}/handoff-tickets/{ticket_id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["question"] == "I need a person"
    assert any(message["role"] == "user" for message in payload["messages"])

    replied = client.patch(
        f"/business/{business.id}/handoff-tickets/{ticket_id}/reply",
        json={"owner_reply": "Calling the customer now."},
    )
    assert replied.status_code == 200
    assert replied.json()["owner_reply"] == "Calling the customer now."

    conversation_id = body["conversation_id"]
    synced = client.get(
        f"/business/{business.id}/conversations/{conversation_id}/messages"
    )
    assert synced.status_code == 200
    roles = [message["role"] for message in synced.json()["messages"]]
    assert "owner" in roles
    assert any(
        message["role"] == "owner" and message["content"] == "Calling the customer now."
        for message in synced.json()["messages"]
    )

    closed = client.patch(
        f"/business/{business.id}/handoff-tickets/{ticket_id}/close",
        json={"owner_reply": "Resolved on the phone."},
    )
    assert closed.status_code == 200
    assert closed.json()["status"] == "closed"
    assert closed.json()["owner_reply"] == "Resolved on the phone."

    db.expire_all()
    ticket = db.exec(select(HandoffTicket).where(HandoffTicket.id == UUID(ticket_id))).one()
    assert ticket.status == HandoffStatus.CLOSED
    assert ticket.reason == HandoffReason.USER_REQUESTED
    assert ticket.owner_reply == "Resolved on the phone."
    owner_messages = [
        message
        for message in db.exec(
            select(Message).where(Message.conversation_id == ticket.conversation_id)
        ).all()
        if message.trace and message.trace.get("source") == "owner"
    ]
    assert len(owner_messages) == 1
    assert owner_messages[0].content == "Resolved on the phone."


def test_closed_ticket_rejects_a_new_reply(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("human_request", "Help please"), None),
    )
    created = client.post(
        f"/business/{business.id}/chat",
        json={"question": "Help please"},
    ).json()
    ticket_id = created["ticket_id"]
    close = client.patch(
        f"/business/{business.id}/handoff-tickets/{ticket_id}/close",
        json={},
    )
    assert close.status_code == 200
    reply = client.patch(
        f"/business/{business.id}/handoff-tickets/{ticket_id}/reply",
        json={"owner_reply": "Too late"},
    )
    assert reply.status_code == 400
