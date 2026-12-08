"""Pure scoring for an eval run. No I/O and no model calls."""

from app.eval.schemas import Behavior

BEHAVIORS: tuple[Behavior, ...] = (
    "answer_full",
    "answer_partial",
    "handoff",
    "conversation",
    "out_of_scope",
    "human_request",
    "clarify",
)

# "general" is no longer produced. It stays so older result files still map.
_MODE_TO_BEHAVIOR: dict[str, str] = {
    "conversation": "conversation",
    "out_of_scope": "out_of_scope",
    "handoff": "handoff",
    "grounded": "answer_full",
    "partial": "answer_partial",
    "clarify": "clarify",
    "general": "general",
}


def observed_behavior(mode: str, handoff_reason: str | None = None) -> str:
    """Map a chat response mode onto an eval behavior label.

    A handoff the customer asked for is human_request. A document miss stays handoff.
    """
    if mode == "handoff" and handoff_reason == "user_requested":
        return "human_request"
    return _MODE_TO_BEHAVIOR.get(mode, mode)


def keywords_pass(
    answer: str,
    must_include: list[str],
    must_not_include: list[str],
) -> bool | None:
    """True when every required phrase is present and every banned phrase is absent.

    Returns None when the case sets neither list, so it is left out of the rate.
    """
    if not must_include and not must_not_include:
        return None
    text = answer.lower()
    if any(phrase.lower() not in text for phrase in must_include):
        return False
    if any(phrase.lower() in text for phrase in must_not_include):
        return False
    return True


def retrieval_rank(
    chunks: list[tuple[str, str]],
    needles: list[str],
) -> int | None:
    """1-based rank of the first chunk that matches any needle.

    Each chunk is (chunk_text, document_filename). A needle matches when it
    appears in the text or in the filename. Needles are alternatives, not
    a requirement that every one of them appears.
    """
    if not needles:
        return None
    folded = [needle.lower() for needle in needles]
    for index, (text, filename) in enumerate(chunks, start=1):
        haystack = f"{text}\n{filename}".lower()
        if any(needle in haystack for needle in folded):
            return index
    return None


def hit_at_k(rank: int | None, k: int) -> bool | None:
    """Whether the matching chunk was inside the top k. None if nothing was required."""
    if rank is None and k < 1:
        return None
    return rank is not None and rank <= k


def reciprocal_rank(rank: int | None) -> float:
    if rank is None or rank < 1:
        return 0.0
    return 1.0 / rank


def accuracy(pairs: list[tuple[str, str]]) -> float:
    if not pairs:
        return 0.0
    return sum(expected == predicted for expected, predicted in pairs) / len(pairs)


def confusion_matrix(pairs: list[tuple[str, str]]) -> dict[str, dict[str, int]]:
    """Rows are expected labels, columns are predicted labels."""
    labels: list[str] = list(BEHAVIORS)
    for expected, predicted in pairs:
        if expected not in labels:
            labels.append(expected)
        if predicted not in labels:
            labels.append(predicted)
    matrix = {expected: {predicted: 0 for predicted in labels} for expected in labels}
    for expected, predicted in pairs:
        matrix[expected][predicted] += 1
    return matrix


def mean(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)
