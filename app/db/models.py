from uuid import UUID, uuid4
from enum import Enum

from pgvector.sqlalchemy import Vector
from sqlalchemy import Enum as SAEnum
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

class SourceType (str, Enum):
    PDF = "pdf"
    TXT = "txt"
    MARKDOWN = "markdown"

class HandoffReason (str, Enum):
    LOW_CONFIDENCE = "low_confidence"
    NOT_IN_DOCS = "not_in_docs"
    USER_REQUESTED = "user_requested"

class HandoffStatus (str, Enum):
    OPEN = "open"
    CLOSED = "closed"

class MessageRole (str, Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class DocumentStatus (str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"

class BaseModel(SQLModel):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
   
class Business(BaseModel, table=True):
    name: str
    slug: str = Field(unique=True)
    description: str | None = Field(unique=True)

class Document (BaseModel, table=True):
    business_id: UUID = Field(foreign_key="business.id")
    filename: str
    source_type: SourceType = Field(
        default=SourceType.PDF,
        sa_type=_pg_enum(SourceType, "sourcetype"),
    )
    source_url: str | None = Field(nullable=True)
    status: DocumentStatus = Field(
        default=DocumentStatus.PENDING,
        sa_type=_pg_enum(DocumentStatus, "documentstatus"),
    )

class DocumentChunk (BaseModel, table=True):
    document_id: UUID = Field(foreign_key="document.id")
    business_id: UUID = Field(foreign_key="business.id")
    chunk_index: int
    chunk_text: str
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
    feedback: str | None = Field(nullable=True)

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
