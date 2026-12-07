from app.services.rag.generation import (
    generate_conversation_reply,
    grounded_from_parsed,
    select_citations,
)
from app.services.rag.policy import (
    ALREADY_WITH_TEAM,
    HUMAN_ANSWER,
    NO_DOCUMENT_ANSWER,
    compose_answer,
    decide,
)
from app.services.rag.router import fallback_route, quick_intent
from app.services.rag.schemas import GenerationResult, Route
from app.db.models import HandoffReason


def test_greeting_names_the_business_without_limiting_the_topic() -> None:
    reply = generate_conversation_reply("Phase A Desk", "hi there")
    assert "SupportDesk AI" in reply
    assert "Phase A Desk" in reply
    assert reply.endswith("How can I help you today?")
    assert "FAQs" not in reply
    assert "products" not in reply.lower()

    thanks = generate_conversation_reply("Phase A Desk", "thank you")
    assert thanks.startswith("You're welcome")
    assert "products" not in thanks.lower()


def test_greeting_regex_does_not_swallow_a_real_question() -> None:
    assert quick_intent("hi there") == "conversation"
    assert quick_intent("shukria") == "conversation"
    assert quick_intent("aoa, what is your refund policy?") is None
    assert quick_intent("kya haal hai") is None


def test_parse_failure_defaults_to_business() -> None:
    route = fallback_route(None, "  Which cities? ")
    assert route.intent == "business"
    assert route.standalone_query == "Which cities?"

    kept = fallback_route(
        Route(intent="human_request", standalone_query="  "),
        "Get me a human",
    )
    assert kept.intent == "human_request"
    assert kept.standalone_query == "Get me a human"


def test_handoff_policy() -> None:
    assert decide("conversation", None, False, False).mode == "conversation"
    assert decide("out_of_scope", None, False, False).create_ticket is False

    human = decide("human_request", None, False, False)
    assert human.mode == "handoff"
    assert human.create_ticket is True
    assert human.reason == HandoffReason.USER_REQUESTED
    assert decide("human_request", None, False, True).create_ticket is False

    missing = decide("business", "none", True, False)
    assert missing.reason == HandoffReason.NOT_IN_DOCS
    assert missing.create_ticket is True
    assert decide("business", "none", False, True).create_ticket is False

    partial = decide("business", "partial", True, False)
    assert partial.mode == "partial"
    assert partial.create_ticket is False
    assert decide("business", "full", True, False).mode == "grounded"
    assert decide("business", "full", False, False).mode == "handoff"


def test_partial_answer_offers_the_missing_part_without_a_ticket() -> None:
    decision = decide("business", "partial", True, False)
    text = compose_answer(decision, "A reveal costs 5 coins.", "the SMS gateway", None, None)
    assert "5 coins" in text
    assert "SMS gateway" in text
    assert "team" in text
    assert decision.create_ticket is False


def test_handoff_text() -> None:
    requested = decide("human_request", None, False, False)
    assert compose_answer(requested, None, None, None, None) == HUMAN_ANSWER
    repeat = decide("human_request", None, False, True)
    assert compose_answer(repeat, None, None, None, None) == ALREADY_WITH_TEAM

    empty = decide("business", "none", False, False)
    assert compose_answer(empty, None, None, None, None) == NO_DOCUMENT_ANSWER


def test_invalid_citations_are_dropped() -> None:
    assert select_citations(3, [0, 2, 2, 9, 1]) == [2, 1]
    parsed = GenerationResult(
        answerability="full",
        answer="  Five coins. ",
        citations=[4, 1],
        missing="   ",
    )
    grounded = grounded_from_parsed(parsed, chunk_count=2)
    assert grounded.answer == "Five coins."
    assert grounded.citations == [1]
    assert grounded.missing is None
    assert grounded_from_parsed(None, 2).answerability == "none"
