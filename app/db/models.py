from uuid import UUID, uuid4
from pgvector.sqlalchemy import Vector
from sqlmodel import SQLModel, Field
from datetime import UTC, datetime
from enum import Enum

EMBEDDING_DIM = 1536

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
    source_type: SourceType = Field(default=SourceType.PDF)
    source_url: str | None = Field(nullable=True)

class DocumentChunk (BaseModel, table=True):
    document_id: UUID = Field(foreign_key="document.id")
    business_id: UUID = Field(foreign_key="business.id")
    chunk_index: int
    chunk_text: str
    chunk_embedding: list[float] | None = Field(default=None, sa_type=Vector(EMBEDDING_DIM))

class Converstation (BaseModel, table=True):
    business_id: UUID = Field(foreign_key="business.id")
    customer_ref: str | None = Field(nullable=True)


class Message (BaseModel, table=True):
    conversation_id: UUID = Field(foreign_key="converstation.id")
    role: MessageRole = Field(default=MessageRole.USER)
    content: str

class HandoffTicket (BaseModel, table=True):
    conversation_id: UUID = Field(foreign_key="converstation.id")
    business_id: UUID = Field(foreign_key="business.id")
    reason: HandoffReason = Field(default=HandoffReason.LOW_CONFIDENCE)
    status: HandoffStatus = Field(default=HandoffStatus.OPEN)
