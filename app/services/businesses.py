"""Business record changes that touch more than one table."""

from uuid import UUID

from sqlmodel import Session, col, delete, select

from app.db.models import (
    Business,
    Conversation,
    Document,
    DocumentChunk,
    HandoffTicket,
    Message,
    TicketConversation,
)


def delete_business_records(session: Session, business_id: UUID) -> bool:
    """Remove a business and every row that belongs to it. Does not commit."""
    business = session.get(Business, business_id)
    if business is None:
        return False

    conversation_ids = list(
        session.exec(select(Conversation.id).where(Conversation.business_id == business_id)).all()
    )
    document_ids = list(
        session.exec(select(Document.id).where(Document.business_id == business_id)).all()
    )
    ticket_ids = list(
        session.exec(select(HandoffTicket.id).where(HandoffTicket.business_id == business_id)).all()
    )
    if conversation_ids:
        ticket_ids.extend(
            session.exec(
                select(HandoffTicket.id).where(
                    col(HandoffTicket.conversation_id).in_(conversation_ids)
                )
            ).all()
        )
    ticket_ids = list(dict.fromkeys(ticket_ids))

    if conversation_ids:
        session.exec(
            delete(TicketConversation).where(
                col(TicketConversation.conversation_id).in_(conversation_ids)
            )
        )
    if ticket_ids:
        session.exec(
            delete(TicketConversation).where(col(TicketConversation.ticket_id).in_(ticket_ids))
        )
        session.exec(delete(HandoffTicket).where(col(HandoffTicket.id).in_(ticket_ids)))

    if conversation_ids:
        message_ids = list(
            session.exec(
                select(Message.id).where(col(Message.conversation_id).in_(conversation_ids))
            ).all()
        )
        if message_ids:
            linked = session.exec(
                select(HandoffTicket).where(col(HandoffTicket.message_id).in_(message_ids))
            ).all()
            for ticket in linked:
                ticket.message_id = None
                session.add(ticket)
            session.flush()
        session.exec(delete(Message).where(col(Message.conversation_id).in_(conversation_ids)))
        session.exec(delete(Conversation).where(col(Conversation.id).in_(conversation_ids)))

    if document_ids:
        session.exec(delete(DocumentChunk).where(col(DocumentChunk.document_id).in_(document_ids)))
    session.exec(delete(DocumentChunk).where(DocumentChunk.business_id == business_id))
    session.exec(delete(Document).where(Document.business_id == business_id))
    session.delete(business)
    return True
