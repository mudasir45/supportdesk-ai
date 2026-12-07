from uuid import UUID

from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db.models import (
    Business,
    Conversation,
    FeedbackRating,
    HandoffReason,
    HandoffStatus,
    HandoffTicket,
    Message,
    MessageRole,
)
from app.scripts.export_candidates import collect_candidates, export_document
from app.services.rag.observe import chat_event


def test_chat_log_uses_the_trace_and_skips_chunk_text() -> None:
    event = chat_event(
        {
            "intent": "business",
            "standalone_query": "How much is a reveal?",
            "chunks": [{"id": "abc", "score": 0.4}],
            "answerability": "full",
            "mode": "grounded",
            "latency_ms": 12.5,
            "models": {"router": "gpt-4o-mini", "chat": "gpt-4o-mini"},
        },
        business_id="biz",
        conversation_id="convo",
        message_id="msg",
        handoff_created=False,
    )
    assert event["event"] == "chat_turn"
    assert event["mode"] == "grounded"
    assert event["chunks"] == [{"id": "abc", "score": 0.4}]
    assert "chunk_text" not in event


def test_feedback_stores_the_enum(
    client: TestClient,
    business: Business,
    db: Session,
) -> None:
    conversation = Conversation(business_id=business.id)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    message = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content="A reveal costs 5 coins.",
    )
    db.add(message)
    db.commit()
    db.refresh(message)

    rejected = client.post(
        f"/business/{business.id}/messages/{message.id}/feedback",
        json={"rating": "up"},
    )
    assert rejected.status_code == 422

    response = client.post(
        f"/business/{business.id}/messages/{message.id}/feedback",
        json={"rating": "not_helpful"},
    )
    assert response.status_code == 200
    assert response.json()["feedback"] == "not_helpful"
    db.refresh(message)
    assert message.feedback == FeedbackRating.NOT_HELPFUL


def test_export_includes_not_helpful_and_handoff_questions(
    business: Business,
    db: Session,
) -> None:
    conversation = Conversation(business_id=business.id)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    question = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content="What is the refund cap?",
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    reply = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content="I am not sure.",
        feedback=FeedbackRating.NOT_HELPFUL,
    )
    db.add(reply)
    ticket = HandoffTicket(
        conversation_id=conversation.id,
        business_id=business.id,
        reason=HandoffReason.NOT_IN_DOCS,
        status=HandoffStatus.OPEN,
        message_id=question.id,
        question="What is the office address?",
    )
    db.add(ticket)
    db.commit()

    cases = collect_candidates(db, business.id)
    questions = {case["question"] for case in cases}
    assert "What is the refund cap?" in questions
    assert "What is the office address?" in questions
    document = export_document(business.slug, cases)
    assert "reviewed: false" in document
    assert UUID(cases[0]["conversation_id"])
