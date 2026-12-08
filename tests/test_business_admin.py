"""Rename and delete a business, including the rows that belong to it."""

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.database import engine

from app.db.models import (
    Business,
    Conversation,
    Document,
    DocumentChunk,
    DocumentStatus,
    HandoffReason,
    HandoffStatus,
    HandoffTicket,
    Message,
    MessageRole,
    SourceType,
    TicketConversation,
    TicketTrigger,
)


def test_rename_keeps_the_slug(client: TestClient, business: Business) -> None:
    slug = business.slug
    renamed = client.patch(f"/business/{business.id}", json={"name": "  Renamed Desk  "})
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Renamed Desk"
    assert renamed.json()["slug"] == slug

    listed = client.get("/business")
    assert listed.status_code == 200
    match = next(row for row in listed.json() if row["id"] == str(business.id))
    assert match["name"] == "Renamed Desk"


def test_rename_rejects_a_blank_name(client: TestClient, business: Business) -> None:
    response = client.patch(f"/business/{business.id}", json={"name": "   "})
    assert response.status_code == 400
    current = client.get(f"/business/{business.id}")
    assert current.json()["name"] == business.name


def test_delete_removes_documents_chats_and_tickets(
    client: TestClient,
    db: Session,
    business: Business,
) -> None:
    business_id = business.id
    document = Document(
        business_id=business.id,
        filename="notes.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.PROCESSED,
    )
    conversation = Conversation(business_id=business.id, customer_ref="visitor")
    db.add(document)
    db.add(conversation)
    db.commit()
    db.refresh(document)
    db.refresh(conversation)
    message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content="Need a person",
    )
    chunk = DocumentChunk(
        document_id=document.id,
        business_id=business.id,
        chunk_index=0,
        chunk_text="A note.",
    )
    db.add(message)
    db.add(chunk)
    db.commit()
    db.refresh(message)
    ticket = HandoffTicket(
        conversation_id=conversation.id,
        business_id=business.id,
        reason=HandoffReason.USER_REQUESTED,
        status=HandoffStatus.OPEN,
        message_id=message.id,
        question="Need a person",
        trigger=TicketTrigger.USER_REQUESTED,
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    db.add(TicketConversation(ticket_id=ticket.id, conversation_id=conversation.id))
    db.commit()

    document_id = document.id
    conversation_id = conversation.id
    message_id = message.id
    ticket_id = ticket.id

    response = client.delete(f"/business/{business_id}")
    assert response.status_code == 204
    assert response.content == b""

    with Session(engine) as check:
        assert check.get(Business, business_id) is None
        assert check.get(Document, document_id) is None
        assert check.get(Conversation, conversation_id) is None
        assert check.get(Message, message_id) is None
        assert check.get(HandoffTicket, ticket_id) is None
        assert (
            check.exec(select(DocumentChunk).where(DocumentChunk.business_id == business_id)).first()
            is None
        )
        assert (
            check.exec(
                select(TicketConversation).where(TicketConversation.ticket_id == ticket_id)
            ).first()
            is None
        )
    missing = client.get(f"/business/{business_id}")
    assert missing.status_code == 404


def test_delete_unknown_business_is_not_found(client: TestClient) -> None:
    response = client.delete(f"/business/{uuid4()}")
    assert response.status_code == 404
