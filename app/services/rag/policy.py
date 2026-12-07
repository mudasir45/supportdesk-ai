"""Pure routing outcome. No database and no model calls."""

from dataclasses import dataclass

from app.db.models import HandoffReason
from app.services.rag.schemas import Answerability, Intent, Mode

NO_DOCUMENT_ANSWER = "I don't have this information in my documents."
HUMAN_ANSWER = "I'll pass this to the team so a person can help you."
ALREADY_WITH_TEAM = "I've already passed this conversation to the team."


@dataclass(frozen=True)
class Decision:
    mode: Mode
    create_ticket: bool
    reason: HandoffReason | None


def decide(
    intent: Intent,
    answerability: Answerability | None,
    has_chunks: bool,
    has_open_ticket: bool,
) -> Decision:
    """Map the route and the retrieval result to a mode and a handoff.

    A ticket is created only for a human request or a business question the
    documents do not answer, and only when the conversation has no open ticket.
    """
    if intent == "conversation":
        return Decision("conversation", False, None)
    if intent == "out_of_scope":
        return Decision("out_of_scope", False, None)
    if intent == "human_request":
        return Decision("handoff", not has_open_ticket, HandoffReason.USER_REQUESTED)

    if not has_chunks or answerability in (None, "none"):
        return Decision("handoff", not has_open_ticket, HandoffReason.NOT_IN_DOCS)
    if answerability == "partial":
        return Decision("partial", False, None)
    return Decision("grounded", False, None)


def compose_answer(
    decision: Decision,
    generated_answer: str | None,
    missing: str | None,
    conversation_reply: str | None,
    decline_reply: str | None,
) -> str:
    """Turn a decision plus the model text into the customer-facing answer."""
    if decision.mode == "conversation":
        return (conversation_reply or "").strip()
    if decision.mode == "out_of_scope":
        return (decline_reply or "").strip()
    if decision.mode == "grounded":
        return (generated_answer or "").strip()
    if decision.mode == "partial":
        body = (generated_answer or "").strip()
        gap = (missing or "").strip()
        if gap:
            note = (
                f"I don't have this in the documents: {gap}. "
                "I can pass that part to the team if you'd like."
            )
        else:
            note = (
                "I only have part of this in the documents. "
                "I can pass the rest to the team if you'd like."
            )
        return f"{body}\n\n{note}" if body else note

    already = not decision.create_ticket
    if decision.reason == HandoffReason.USER_REQUESTED:
        return ALREADY_WITH_TEAM if already else HUMAN_ANSWER
    body = (generated_answer or "").strip() or NO_DOCUMENT_ANSWER
    if already:
        return f"{body}\n\n{ALREADY_WITH_TEAM}"
    return body
