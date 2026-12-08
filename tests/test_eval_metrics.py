from app.eval.metrics import (
    accuracy,
    confusion_matrix,
    hit_at_k,
    keywords_pass,
    observed_behavior,
    reciprocal_rank,
    retrieval_rank,
)


def test_mode_maps_onto_eval_behavior() -> None:
    assert observed_behavior("grounded") == "answer_full"
    assert observed_behavior("partial") == "answer_partial"
    assert observed_behavior("handoff") == "handoff"
    assert observed_behavior("handoff", "user_requested") == "human_request"
    assert observed_behavior("clarify") == "clarify"
    assert observed_behavior("general") == "general"


def test_keywords_are_case_insensitive_and_skip_empty_cases() -> None:
    assert keywords_pass("It costs PKR 50.", ["pkr 50"], ["999"]) is True
    assert keywords_pass("It costs PKR 50.", ["pkr 50"], ["50"]) is False
    assert keywords_pass("Hello", [], []) is None


def test_retrieval_rank_uses_text_or_filename() -> None:
    chunks = [
        ("unrelated", "other.txt"),
        ("A contact costs 5 coins.", "servio prd.md"),
    ]
    assert retrieval_rank(chunks, ["5 coins"]) == 2
    assert retrieval_rank(chunks, ["servio prd.md"]) == 2
    assert retrieval_rank(chunks, ["missing phrase"]) is None
    assert retrieval_rank(chunks, []) is None


def test_hit_and_mrr() -> None:
    assert hit_at_k(2, k=5) is True
    assert hit_at_k(6, k=5) is False
    assert hit_at_k(None, k=5) is False
    assert reciprocal_rank(2) == 0.5
    assert reciprocal_rank(None) == 0.0


def test_accuracy_and_confusion_keep_unexpected_predictions() -> None:
    pairs = [("answer_full", "answer_full"), ("handoff", "general")]
    assert accuracy(pairs) == 0.5
    matrix = confusion_matrix(pairs)
    assert matrix["answer_full"]["answer_full"] == 1
    assert matrix["handoff"]["general"] == 1
    assert matrix["conversation"]["conversation"] == 0
