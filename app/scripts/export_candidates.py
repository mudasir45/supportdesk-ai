"""Export not-helpful replies and handoff questions as golden-set candidates.

Usage, from the app container:

    python -m app.scripts.export_candidates --business testbusiness
"""

import argparse
from typing import Any
from uuid import UUID

import yaml
from sqlmodel import Session, col, select

from app.db.database import engine
from app.db.models import (
    Business,
    Conversation,
    FeedbackRating,
    HandoffTicket,
    Message,
    MessageRole,
)


def collect_candidates(session: Session, business_id: UUID) -> list[dict[str, Any]]:
    """Questions a reviewer should consider adding to the golden set.

    A not-helpful assistant reply contributes the customer message before it.
    A handoff ticket contributes the question stored on the ticket.
    """
    cases: list[dict[str, Any]] = []
    seen: set[str] = set()

    replies = session.exec(
        select(Message).where(Message.feedback == FeedbackRating.NOT_HELPFUL)
    ).all()
    for reply in replies:
        question = session.exec(
            select(Message)
            .where(
                Message.conversation_id == reply.conversation_id,
                Message.role == MessageRole.USER,
                col(Message.created_at) <= reply.created_at,
            )
            .order_by(col(Message.created_at).desc())
        ).first()
        if question is None:
            continue
        owner = session.get(Conversation, question.conversation_id)
        if owner is None or owner.business_id != business_id:
            continue
        text = question.content.strip()
        if not text or text in seen:
            continue
        seen.add(text)
        cases.append(
            {
                "question": text,
                "source": "not_helpful",
                "message_id": str(question.id),
                "conversation_id": str(question.conversation_id),
            }
        )

    tickets = session.exec(
        select(HandoffTicket)
        .where(HandoffTicket.business_id == business_id)
        .order_by(col(HandoffTicket.created_at).desc())
    ).all()
    for ticket in tickets:
        text = (ticket.question or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        cases.append(
            {
                "question": text,
                "source": "handoff",
                "reason": ticket.reason.value,
                "message_id": str(ticket.message_id) if ticket.message_id else None,
                "conversation_id": str(ticket.conversation_id),
            }
        )
    return cases


def export_document(business_slug: str, cases: list[dict[str, Any]]) -> str:
    payload = {
        "business_slug": business_slug,
        "reviewed": False,
        "note": "Candidates only. Add a case to the golden set after you review it.",
        "cases": cases,
    }
    return yaml.safe_dump(payload, sort_keys=False, allow_unicode=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Export golden-set candidates.")
    parser.add_argument("--business", required=True, help="Business slug")
    args = parser.parse_args()
    with Session(engine) as session:
        business = session.exec(select(Business).where(Business.slug == args.business)).first()
        if business is None:
            raise SystemExit(f"No business with slug {args.business!r}")
        cases = collect_candidates(session, business.id)
    print(export_document(args.business, cases), end="")


if __name__ == "__main__":
    main()
