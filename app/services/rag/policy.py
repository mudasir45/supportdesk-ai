"""Pure routing outcome. No database and no model calls."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.core.config import settings
from app.db.models import HandoffReason
from app.services.rag.schemas import Answerability, ChatTurn, Intent, Mode

NO_DOCUMENT_ANSWER = "I don't have that."
HUMAN_ANSWER = "I'll pass this to the team so a person can help you."
ALREADY_WITH_TEAM = "I've already passed this conversation to the team."

_ACCEPT_OFFER = re.compile(
    r"^(yes|yeah|yep|yup|please|haan|ji|ok(ay)? please|yes please|"
    r"sure|go ahead|connect( me)?( please)?)\s*[.!]*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Decision:
    mode: Mode
    create_ticket: bool
    reason: HandoffReason | None
    show_note: bool = False


def accepted_connect_offer(history: list[ChatTurn], question: str) -> bool:
    """True when the latest assistant turn offered a person and the user accepted."""
    if not history:
        return False
    last = history[-1]
    if last.role != "assistant":
        return False
    offered = any(token in last.content.lower() for token in ("team", "human", "person", "connect", "pass"))
    if not offered:
        return False
    text = question.strip().lower()
    if _ACCEPT_OFFER.match(question.strip()):
        return True
    return text.startswith("yes") and any(
        token in text for token in ("connect", "team", "human", "person", "please")
    )


def decide(
    intent: Intent,
    answerability: Answerability | None,
    has_chunks: bool,
    has_open_ticket: bool,
    *,
    frustrated: bool = False,
    accepted_offer: bool = False,
    consecutive_misses: int = 1,
    retrieval_attempted: bool = True,
    ticket_after_misses: int | None = None,
) -> Decision:
    """Map the route and the retrieval result to a mode and a handoff.

    Tickets are requested for a human, frustration, an accepted connect offer,
    or a genuine business/overview miss after retrieval. Deduping is elsewhere.
    has_open_ticket is unused for create_ticket; persist reuses open rows.
    """
    del has_open_ticket
    threshold = (
        settings.ticket_after_misses if ticket_after_misses is None else ticket_after_misses
    )
    if intent == "conversation" and not accepted_offer and not frustrated:
        return Decision("conversation", False, None)
    if intent == "clarify" and not accepted_offer:
        return Decision("clarify", False, None)
    if intent == "out_of_scope" or answerability == "unrelated":
        return Decision("out_of_scope", False, None)
    if intent == "human_request" or accepted_offer:
        return Decision("handoff", True, HandoffReason.USER_REQUESTED, show_note=True)
    if frustrated:
        return Decision("handoff", True, HandoffReason.FRUSTRATED, show_note=True)

    if answerability == "partial":
        return Decision("partial", False, None)
    if answerability == "full" and has_chunks:
        return Decision("grounded", False, None)

    miss = intent in ("business", "overview") and (
        not has_chunks or answerability in (None, "none")
    )
    # A single miss is recorded quietly. The note card waits for a repeated miss.
    show_note = consecutive_misses >= max(threshold, 2)
    if miss and retrieval_attempted and consecutive_misses >= threshold:
        return Decision("handoff", True, HandoffReason.NOT_IN_DOCS, show_note=show_note)
    if miss:
        return Decision("handoff", False, HandoffReason.NOT_IN_DOCS, show_note=False)
    return Decision("grounded", False, None)


def compose_answer(
    decision: Decision,
    generated_answer: str | None,
    missing: str | None,
    conversation_reply: str | None,
    decline_reply: str | None,
) -> str:
    """Turn a decision plus the model text into the customer-facing answer."""
    del missing
    if decision.mode in ("conversation", "clarify"):
        return (conversation_reply or "").strip()
    if decision.mode == "out_of_scope":
        return (decline_reply or "").strip() or conversation_reply or ""
    if decision.mode in ("grounded", "partial"):
        return (generated_answer or "").strip()
    if decision.reason in (HandoffReason.USER_REQUESTED, HandoffReason.FRUSTRATED):
        return (generated_answer or "").strip() or HUMAN_ANSWER
    return (generated_answer or "").strip() or NO_DOCUMENT_ANSWER
