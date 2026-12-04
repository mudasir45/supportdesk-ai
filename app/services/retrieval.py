from dataclasses import dataclass
from uuid import UUID

from sqlmodel import Session, col, select

from app.db.models import Document, DocumentChunk
from app.services.embeddings import embed_text

@dataclass
class RetrievedChunks:
    """A retrieved chunk with its distance and similarity to the question."""
    chunk: DocumentChunk
    distance: float
    similarity: float

def retrieve_chunks(
    db: Session,
    business_id: UUID,
    question: str,
    top_k: int = 5,

) -> list[RetrievedChunks]:
    """Return the top_k chunks of THIS business closest in meaning to the question."""
    question_vector = embed_text(question)
    distance = DocumentChunk.chunk_embedding.cosine_distance(question_vector)

    statement = (
        select (DocumentChunk, distance.label("distance"))
        .where(
            DocumentChunk.business_id == business_id,
            col(DocumentChunk.chunk_embedding).is_not(None),
        )
        .order_by(distance)
        .limit(top_k)
    )

    rows = db.exec(statement).all()

    return [
        RetrievedChunks(
            chunk=chunk,
            distance=distance,
            similarity=1 - distance,
        ) for chunk, distance in rows
    ]