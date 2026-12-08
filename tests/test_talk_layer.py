from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.models import Business, Message
from app.services.rag.schemas import Route
from app.services.rag.talk import TalkContext, generate_conversation_reply
from sqlmodel import Session, select

TEMPLATE_FRAGMENTS = (
    "I'm SupportDesk AI",
    "Main SupportDesk AI hoon",
    "How can I help you today?",
    "You're welcome. I'm SupportDesk AI",
    "Wa alaikum assalam. Main SupportDesk AI",
    "Khush ameed. Main SupportDesk AI",
    "I don't have that in my knowledge base.",
    "I'll pass this to the team so a person can help you.",
)


def _route(intent: str, question: str) -> Route:
    return Route(intent=intent, standalone_query=question)  # type: ignore[arg-type]


def _post(client: TestClient, business_id, question: str, conversation_id: str | None = None):
    payload: dict[str, str] = {"question": question}
    if conversation_id is not None:
        payload["conversation_id"] = conversation_id
    return client.post(f"/business/{business_id}/chat", json=payload)


class _FakeTalkResponse:
    output_text = "Nice — glad that landed. What would you like to know about Acme?"


class _FakeTalkClient:
    class responses:
        @staticmethod
        def create(**kwargs):
            assert kwargs["model"] == settings.talk_model
            assert kwargs["max_output_tokens"] == settings.max_output_tokens
            return _FakeTalkResponse()


def test_talk_phrases_come_from_the_llm_not_templates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.services.rag.talk.get_client", lambda: _FakeTalkClient())
    for phrase in ("perfect!", "thanks", "ok", "lol", "aoa"):
        reply = generate_conversation_reply(
            TalkContext(business_name="Acme", question=phrase)
        )
        assert reply == _FakeTalkResponse.output_text
        lowered = reply.lower()
        for fragment in TEMPLATE_FRAGMENTS:
            assert fragment.lower() not in lowered


def test_chat_small_talk_never_returns_a_template(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_conversation_reply",
        lambda context: "Warm note from the model about " + context.question,
    )
    for phrase in ("perfect!", "thanks", "ok", "lol", "aoa"):
        response = _post(client, business.id, phrase)
        assert response.status_code == 200
        body = response.json()
        assert body["mode"] == "conversation"
        assert body["handoff_created"] is False
        assert "Warm note from the model" in body["answer"]
        for fragment in TEMPLATE_FRAGMENTS:
            assert fragment not in body["answer"]


def test_off_topic_never_retrieves_documents(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"retrieve": 0, "grounded": 0}
    seen: list[int] = []

    def retrieve(*args, **kwargs):
        calls["retrieve"] += 1
        raise AssertionError("off-topic must not search documents")

    def grounded(*args, **kwargs):
        calls["grounded"] += 1
        raise AssertionError("off-topic must not generate from documents")

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("out_of_scope", args[-1] if args else "n8n"), None),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", retrieve)
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", grounded)
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_decline_reply",
        lambda context: seen.append(context.off_topic_count) or "I can only help with this business.",
    )

    first = _post(client, business.id, "teach me n8n")
    assert first.status_code == 200
    body = first.json()
    assert body["mode"] == "out_of_scope"
    assert body["answer"] == "I can only help with this business."
    assert "refund" not in body["answer"].lower()
    assert calls == {"retrieve": 0, "grounded": 0}

    second = _post(client, business.id, "what is bitcoin?", body["conversation_id"])
    third = _post(client, business.id, "write a poem", body["conversation_id"])
    assert second.status_code == 200
    assert third.status_code == 200
    assert seen == [0, 1, 2]

    db.expire_all()
    traces = db.exec(
        select(Message)
        .where(Message.conversation_id == UUID(body["conversation_id"]))
        .order_by(Message.created_at, Message.id)
    ).all()
    assistant = [row for row in traces if row.trace]
    assert assistant[-1].trace is not None
    assert assistant[-1].trace["off_topic_count"] == 3


def test_too_long_message_is_rejected(client: TestClient, business: Business) -> None:
    text = "x" * (settings.max_message_length + 1)
    response = _post(client, business.id, text)
    assert response.status_code == 400
    assert str(settings.max_message_length) in response.json()["detail"]


def test_rate_limit_triggers(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "rate_limit_ip_per_minute", 2)
    monkeypatch.setattr(settings, "rate_limit_conversation_per_minute", 100)
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("conversation", "hi"), None),
    )
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_conversation_reply",
        lambda *args, **kwargs: "Hi.",
    )
    assert _post(client, business.id, "hi").status_code == 200
    assert _post(client, business.id, "hello").status_code == 200
    limited = _post(client, business.id, "hey")
    assert limited.status_code == 429
    assert "quickly" in limited.json()["detail"].lower()
