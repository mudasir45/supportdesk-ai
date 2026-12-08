import json
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import Business, Message, MessageRole
from app.services.rag.schemas import Route


def _done_payload(body: str) -> dict[str, object]:
    for block in body.split("\n\n"):
        if "event: done" not in block:
            continue
        for line in block.splitlines():
            if line.startswith("data:"):
                payload = json.loads(line.removeprefix("data:").strip())
                assert isinstance(payload, dict)
                return payload
    raise AssertionError(body)


def _route(intent: str, question: str) -> Route:
    return Route(intent=intent, standalone_query=question)  # type: ignore[arg-type]


def test_stream_greeting_sends_the_answer_then_done(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("conversation", "hi"), None),
    )
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_conversation_reply",
        lambda business_name, question: "Hello. How can I help?",
    )

    with client.stream(
        "POST",
        f"/business/{business.id}/chat/stream",
        json={"question": "hi there"},
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join(response.iter_text())

    assert "event: status" in body
    assert "event: delta" in body
    assert "Hello. How can I help?" in body
    done = _done_payload(body)
    assert done["mode"] == "conversation"
    assert done["answer"] == "Hello. How can I help?"

    db.expire_all()
    messages = db.exec(
        select(Message).where(Message.conversation_id == UUID(str(done["conversation_id"])))
    ).all()
    assert [(message.role, message.content) for message in messages] == [
        (MessageRole.USER, "hi there"),
        (MessageRole.ASSISTANT, "Hello. How can I help?"),
    ]


def test_stream_rejects_an_empty_question(client: TestClient, business: Business) -> None:
    response = client.post(
        f"/business/{business.id}/chat/stream",
        json={"question": "   "},
    )
    assert response.status_code == 400


def test_stream_unknown_business_is_not_found(client: TestClient) -> None:
    response = client.post(
        f"/business/{UUID(int=0)}/chat/stream",
        json={"question": "hello"},
    )
    assert response.status_code == 404
