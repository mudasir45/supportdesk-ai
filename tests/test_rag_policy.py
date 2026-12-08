from app.services.rag.generation import (
    grounded_from_parsed,
    select_citations,
)
from app.services.rag.policy import (
    HUMAN_ANSWER,
    NO_DOCUMENT_ANSWER,
    compose_answer,
    decide,
)
from app.services.rag.router import fallback_route, quick_intent
from app.services.rag.schemas import GenerationResult, Route
from app.db.models import HandoffReason


def test_greeting_regex_does_not_swallow_a_real_question() -> None:
    assert quick_intent("hi there") == "conversation"
    assert quick_intent("perfect!") == "conversation"
    assert quick_intent("ok") == "conversation"
    assert quick_intent("lol") == "conversation"
    assert quick_intent("aoa") == "conversation"
    assert quick_intent("shukria") == "conversation"
    assert quick_intent("aoa, what is your refund policy?") is None
    assert quick_intent("kya haal hai") is None
    assert quick_intent("can I get more info about your bussiness") == "overview"
    assert quick_intent("what does your business do?") == "overview"
    assert quick_intent("what are your services?") == "overview"
    assert quick_intent("how can I book a service?") is None
    assert quick_intent("what else I can ask") == "overview"
    assert quick_intent("what can you do") == "overview"
    assert quick_intent("help") == "overview"
    assert quick_intent("I am happy") == "conversation"
    assert quick_intent("good job") == "conversation"
    assert quick_intent("Sure..") == "conversation"
    assert quick_intent("no that's enough") == "conversation"
    assert quick_intent("perfect! give me your github account") is None


def test_parse_failure_defaults_to_business() -> None:
    route = fallback_route(None, "  Which cities? ")
    assert route.intent == "business"
    assert route.standalone_query == "Which cities?"

    translated = fallback_route(
        Route(intent="business", standalone_query="Kya cities kaun si hain?"),
        "Which cities?",
        history=[],
    )
    assert translated.standalone_query == "Which cities?"

    from app.services.rag.schemas import ChatTurn

    with_history = fallback_route(
        Route(intent="business", standalone_query="What is the refund policy?"),
        "and the refund?",
        history=[ChatTurn(role="user", content="What is shipping?")],
    )
    assert with_history.standalone_query == "What is the refund policy?"

    kept = fallback_route(
        Route(intent="human_request", standalone_query="  "),
        "Get me a human",
    )
    assert kept.intent == "human_request"
    assert kept.standalone_query == "Get me a human"

    echoed = fallback_route(
        Route(
            intent="business",
            standalone_query="Mudassir's LinkedIn account is linkedin.com/in/mudasiramin.",
        ),
        "give me linkedin url",
        history=[
            ChatTurn(
                role="assistant",
                content="Mudassir's LinkedIn account is linkedin.com/in/mudasiramin.",
            )
        ],
    )
    assert echoed.standalone_query == "give me linkedin url"
    experience = fallback_route(
        Route(intent="clarify", standalone_query="tell me about your experience"),
        "tell me about your expeirence",
        history=[ChatTurn(role="user", content="hi")],
    )
    assert experience.intent == "business"


def test_handoff_policy() -> None:
    assert decide("conversation", None, False, False).mode == "conversation"
    assert decide("clarify", None, False, False).mode == "clarify"
    assert decide("clarify", None, False, False).create_ticket is False
    assert decide("out_of_scope", None, False, False).create_ticket is False
    assert decide("business", "unrelated", True, False).mode == "out_of_scope"
    assert decide("business", "unrelated", True, False).create_ticket is False

    human = decide("human_request", None, False, False)
    assert human.mode == "handoff"
    assert human.create_ticket is True
    assert human.reason == HandoffReason.USER_REQUESTED
    assert decide("human_request", None, False, True).create_ticket is True

    missing = decide("business", "none", True, False)
    assert missing.reason == HandoffReason.NOT_IN_DOCS
    assert missing.create_ticket is True
    assert decide("business", "none", False, True).create_ticket is True

    partial = decide("business", "partial", True, False)
    assert partial.mode == "partial"
    assert partial.create_ticket is False
    assert decide("business", "full", True, False).mode == "grounded"
    assert decide("business", "full", False, False).mode == "handoff"
    assert decide("overview", "full", True, False).mode == "grounded"
    assert decide("overview", "none", True, False).create_ticket is True
    assert decide(
        "business",
        "none",
        True,
        False,
        consecutive_misses=1,
        ticket_after_misses=2,
    ).create_ticket is False
    frustrated = decide("business", "full", True, False, frustrated=True)
    assert frustrated.create_ticket is True
    assert frustrated.reason == HandoffReason.FRUSTRATED
    assert decide("conversation", None, False, False).create_ticket is False
    assert decide("out_of_scope", None, False, False).create_ticket is False


def test_partial_answer_uses_the_model_text_without_a_ticket() -> None:
    decision = decide("business", "partial", True, False)
    text = compose_answer(
        decision,
        "A reveal costs 5 coins. Booking steps are not in the documents.",
        "the SMS gateway",
        None,
        None,
    )
    assert "5 coins" in text
    assert "Booking steps" in text
    assert "I can pass" not in text
    assert decision.create_ticket is False


def test_handoff_text() -> None:
    requested = decide("human_request", None, False, False)
    assert compose_answer(requested, None, None, None, None) == HUMAN_ANSWER
    repeat = decide("human_request", None, False, True)
    assert compose_answer(repeat, None, None, None, None) == HUMAN_ANSWER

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
