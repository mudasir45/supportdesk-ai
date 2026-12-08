from uuid import UUID, uuid4
from enum import Enum
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import Enum as SAEnum, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import SQLModel, Field
from datetime import UTC, datetime

EMBEDDING_DIM = 1536


def _enum_values(enum_cls: type[Enum]) -> list[str]:
    return [member.value for member in enum_cls]


def _pg_enum(enum_cls: type[Enum], name: str) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=name,
        values_callable=_enum_values,
    )


def _utcnow() -> datetime:
    return datetime.now(UTC)

class SourceType (str, Enum):
    PDF = "pdf"
    TXT = "txt"
    MARKDOWN = "markdown"

class HandoffReason (str, Enum):
    LOW_CONFIDENCE = "low_confidence"
    NOT_IN_DOCS = "not_in_docs"
    USER_REQUESTED = "user_requested"
    FRUSTRATED = "frustrated"


class TicketTrigger (str, Enum):
    NOT_IN_DOCS = "not_in_docs"
    USER_REQUESTED = "user_requested"
    FRUSTRATED = "frustrated"

class HandoffStatus (str, Enum):
    OPEN = "open"
    CLOSED = "closed"

class FeedbackRating(str, Enum):
    HELPFUL = "helpful"
    NOT_HELPFUL = "not_helpful"

class MessageRole (str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class DocumentStatus (str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class BusinessVoice(str, Enum):
    ASSISTANT = "assistant"
    FIRST_PERSON = "first_person"

class BaseModel(SQLModel):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=_utcnow)
    updated_at: datetime = Field(
        default_factory=_utcnow,
        sa_column_kwargs={"onupdate": _utcnow},
    )

class Business(BaseModel, table=True):
    name: str
    slug: str = Field(unique=True)
    description: str | None = None
    voice: BusinessVoice = Field(
        default=BusinessVoice.ASSISTANT,
        sa_type=_pg_enum(BusinessVoice, "businessvoice"),
    )
    starter_questions: list[str] | None = Field(default=None, sa_type=JSONB)

class Document (BaseModel, table=True):
    business_id: UUID = Field(foreign_key="business.id")
    filename: str
    display_title: str | None = None
    source_type: SourceType = Field(
        default=SourceType.PDF,
        sa_type=_pg_enum(SourceType, "sourcetype"),
    )
    source_url: str | None = Field(nullable=True)
    status: DocumentStatus = Field(
        default=DocumentStatus.PENDING,
        sa_type=_pg_enum(DocumentStatus, "documentstatus"),
    )
    summary: str | None = Field(default=None, sa_type=Text)
    topics: list[str] | None = Field(default=None, sa_type=JSONB)
    example_questions: list[str] | None = Field(default=None, sa_type=JSONB)

class DocumentChunk (BaseModel, table=True):
    document_id: UUID = Field(foreign_key="document.id")
    business_id: UUID = Field(foreign_key="business.id")
    chunk_index: int
    chunk_text: str
    section_path: str | None = None
    page_number: int | None = None
    chunk_embedding: list[float] | None = Field(default=None, sa_type=Vector(EMBEDDING_DIM))

class Conversation (BaseModel, table=True):
    business_id: UUID = Field(foreign_key="business.id")
    customer_ref: str | None = Field(nullable=True)


class Message (BaseModel, table=True):
    conversation_id: UUID = Field(foreign_key="conversation.id")
    role: MessageRole = Field(
        default=MessageRole.USER,
        sa_type=_pg_enum(MessageRole, "messagerole"),
    )
    content: str
    feedback: FeedbackRating | None = Field(
        default=None,
        sa_type=_pg_enum(FeedbackRating, "feedbackrating"),
    )
    trace: dict[str, Any] | None = Field(default=None, sa_type=JSONB, nullable=True)

class HandoffTicket (BaseModel, table=True):
    conversation_id: UUID = Field(foreign_key="conversation.id")
    business_id: UUID = Field(foreign_key="business.id")
    reason: HandoffReason = Field(
        default=HandoffReason.LOW_CONFIDENCE,
        sa_type=_pg_enum(HandoffReason, "handoffreason"),
    )
    status: HandoffStatus = Field(
        default=HandoffStatus.OPEN,
        sa_type=_pg_enum(HandoffStatus, "handoffstatus"),
    )
    message_id: UUID | None = Field(default=None, foreign_key="message.id")
    question: str | None = Field(default=None)
    summary: str | None = Field(default=None)
    owner_reply: str | None = Field(default=None)
    topic: str | None = Field(default=None)
    trigger: TicketTrigger = Field(
        default=TicketTrigger.NOT_IN_DOCS,
        sa_type=_pg_enum(TicketTrigger, "tickettrigger"),
    )
    count: int = Field(default=1)
    first_seen: datetime = Field(default_factory=_utcnow)
    last_seen: datetime = Field(default_factory=_utcnow)
    contact_email: str | None = Field(default=None)
    admin_reply: str | None = Field(default=None, sa_type=Text)
    replied_at: datetime | None = Field(default=None)
    normalized_question: str | None = Field(default=None, index=True)


class TicketConversation(SQLModel, table=True):
    ticket_id: UUID = Field(foreign_key="handoffticket.id", primary_key=True)
    conversation_id: UUID = Field(foreign_key="conversation.id", primary_key=True)
