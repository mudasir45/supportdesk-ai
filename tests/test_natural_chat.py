"""Context, voice, quiet misses, and endings. The LLM is mocked."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db.models import Business, BusinessVoice
from app.services.rag.generation import GroundedAnswer, _grounded_kwargs
from app.services.rag.router import ROUTER_INSTRUCTIONS
from app.services.rag.schemas import Route
from app.services.rag.talk import TICKET_NOTE_INSTRUCTIONS
from app.services.retrieval import RetrievedChunk, keyword_terms
from app.services.rag.tone import voice_rule


def _post(client: TestClient, business_id, question: str, conversation_id: str | None = None):
    payload: dict[str, str] = {"question": question}
    if conversation_id is not None:
        payload["conversation_id"] = conversation_id
    return client.post(f"/business/{business_id}/chat", json=payload).json()


def _chunk() -> RetrievedChunk:
    row = SimpleNamespace(
        id=uuid4(),
        document_id=uuid4(),
        chunk_index=0,
        chunk_text="LinkedIn: linkedin.com/in/mudasiramin | GitHub: github.com/mudasir45",
        section_path=None,
    )
    return RetrievedChunk(chunk=row, similarity=0.9, distance=0.1)


class _RouterClient:
    class responses:
        @staticmethod
        def parse(**kwargs):
            prompt = kwargs["input"]
            current = prompt.split("Current message:", 1)[-1].lower()
            if "and linkedin" in current and "github" in prompt.lower():
                query = "What is the LinkedIn URL?"
            elif "linkedin?" in current:
                query = "What is the LinkedIn URL?"
            elif "and github" in current:
                query = "What is the GitHub account?"
            elif "price?" in current:
                query = "What is the price discussed earlier?"
            elif "github" in current:
                query = "What is the GitHub account?"
            else:
                query = current.strip()
            return SimpleNamespace(
                output_parsed=Route(intent="business", standalone_query=query)
            )


def test_router_instructions_resolve_fragments_without_translating() -> None:
    assert "Never translate" in ROUTER_INSTRUCTIONS
    assert "and linkedin" in ROUTER_INSTRUCTIONS
    assert "what about the second one" in ROUTER_INSTRUCTIONS


def test_keyword_terms_keep_linkedin_from_a_sloppy_query() -> None:
    assert keyword_terms("and linkedin") == ["linkedin"]
    assert keyword_terms("linkedin?") == ["linkedin"]
    assert "and" not in keyword_terms("and github")


def test_and_linkedin_is_rewritten_and_answered(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, str] = {}

    def retrieve(*args, **kwargs):
        seen["query"] = kwargs.get("question") or args[2]
        return [_chunk()]

    def generate(question, rows, **kwargs):
        assert kwargs.get("history") is not None
        if "LinkedIn" in question:
            return GroundedAnswer(
                "full",
                "The LinkedIn URL is linkedin.com/in/mudasiramin.",
                [1],
                None,
            )
        return GroundedAnswer("full", "The GitHub account is github.com/mudasir45.", [1], None)

    monkeypatch.setattr("app.services.rag.router.get_client", lambda: _RouterClient())
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", retrieve)
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", generate)

    first = _post(client, business.id, "perfect! give me your github account")
    assert "github" in seen["query"].lower()
    second = _post(client, business.id, "and linkedin", first["conversation_id"])
    assert "LinkedIn" in seen["query"]
    assert second["mode"] == "grounded"
    assert "linkedin.com/in/mudasiramin" in second["answer"]


def test_short_followups_are_rewritten_before_retrieval(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queries: list[str] = []

    def retrieve(*args, **kwargs):
        queries.append(kwargs.get("question") or args[2])
        return [_chunk()]

    def generate(question, rows, **kwargs):
        if "LinkedIn" in question:
            text = "The LinkedIn URL is linkedin.com/in/mudasiramin."
        elif "GitHub" in question:
            text = "The GitHub account is github.com/mudasir45."
        else:
            text = "The price is PKR 50."
        return GroundedAnswer("full", text, [1], None)

    monkeypatch.setattr("app.services.rag.router.get_client", lambda: _RouterClient())
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", retrieve)
    monkeypatch.setattr("app.services.rag.pipeline.generate_from_chunks", generate)

    opening = _post(client, business.id, "give me your github account")
    linkedin = _post(client, business.id, "linkedin?", opening["conversation_id"])
    github = _post(client, business.id, "and github", linkedin["conversation_id"])
    price = _post(client, business.id, "price?", github["conversation_id"])
    assert "github" in queries[0].lower()
    assert "LinkedIn" in queries[1]
    assert "GitHub" in queries[2]
    assert "price" in queries[3].lower()
    assert "linkedin.com" in linkedin["answer"]
    assert "github.com" in github["answer"]
    assert "PKR 50" in price["answer"]


def test_acknowledgements_stay_short(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    replies = {
        "Sure..": "I appreciate your response! What would you like to know next?",
        "ok": "Great question! Let me know if you need anything.",
        "perfect!": "If you have other questions later, just let me know.",
        "no that's enough": "Got it! If you have other questions later, just let me know.",
    }
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_conversation_reply",
        lambda context: replies[context.question],
    )
    conversation_id = None
    answers = []
    for question in ("Sure..", "ok", "perfect!", "no that's enough"):
        body = _post(client, business.id, question, conversation_id)
        conversation_id = body["conversation_id"]
        answers.append(body["answer"])
        assert "?" not in body["answer"]
        assert "let me know" not in body["answer"].lower()
        assert "i appreciate your response" not in body["answer"].lower()
        assert len(body["answer"]) < 40
    assert len(set(answers)) == len(answers)


def test_questions_are_rare_and_not_consecutive(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (Route(intent="clarify", standalone_query=args[-1]), None),
    )
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_clarify_reply",
        lambda context: "Here is a thought. Want more details?",
    )
    conversation_id = None
    answers = []
    for index in range(10):
        body = _post(client, business.id, f"can we talk about this {index}", conversation_id)
        conversation_id = body["conversation_id"]
        answers.append(body["answer"])
    endings = [answer.rstrip().endswith("?") for answer in answers]
    assert sum(endings) <= 2
    assert not any(left and right for left, right in zip(endings, endings[1:]))


def test_voice_guard_matches_the_business_setting(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (Route(intent="business", standalone_query=args[-1]), None),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", lambda *args, **kwargs: [_chunk()])
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_from_chunks",
        lambda *args, **kwargs: GroundedAnswer(
            "full",
            "I have two years of experience and my GitHub is github.com/mudasir45.",
            [1],
            None,
        ),
    )
    assistant = _post(client, business.id, "tell me about your experience")
    assert "I have" not in assistant["answer"]
    assert business.name in assistant["answer"]
    assert "my GitHub" not in assistant["answer"]

    business.voice = BusinessVoice.FIRST_PERSON
    db.add(business)
    db.commit()
    owner = _post(client, business.id, "tell me about your experience")
    assert "I have two years" in owner["answer"]
    assert "my GitHub" in owner["answer"]

    assistant_rule = voice_rule("assistant", business.name)
    owner_rule = voice_rule("first_person", business.name)
    instructions = _grounded_kwargs("prompt", voice="first_person", business_name=business.name)
    assert "first person" in str(instructions["instructions"])
    assert "third person" in assistant_rule
    assert "I and my" in owner_rule
    assert 'Never use the word "ticket"' in TICKET_NOTE_INSTRUCTIONS


def test_single_miss_is_quiet_and_names_a_related_fact(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlmodel import select

    from app.db.models import HandoffTicket

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (Route(intent="business", standalone_query=args[-1]), None),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", lambda *args, **kwargs: [_chunk()])
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_from_chunks",
        lambda *args, **kwargs: GroundedAnswer(
            "none",
            "I don't have his LinkedIn link. That is not in the knowledge base. His GitHub is github.com/mudasir45.",
            [],
            "LinkedIn",
        ),
    )
    body = _post(client, business.id, "and linkedin")
    assert body["ticket_created"] is True
    assert body["show_note"] is False
    assert body["offer_email"] is False
    assert body["ticket_note"] is None
    assert "ticket" not in body["answer"].lower()
    assert "knowledge base" not in body["answer"].lower()
    assert "github.com/mudasir45" in body["answer"]
    assert db.exec(select(HandoffTicket).where(HandoffTicket.business_id == business.id)).first()

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (Route(intent="human_request", standalone_query=args[-1]), None),
    )
    human = _post(client, business.id, "I want to talk to a person")
    assert human["show_note"] is True
    assert human["offer_email"] is True
    assert human["ticket_note"]
    assert "ticket" not in (human["ticket_note"] or "").lower()
