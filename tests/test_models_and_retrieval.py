from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlmodel import Session

from app.db.models import (
    Business,
    Document,
    DocumentChunk,
    DocumentStatus,
    SourceType,
)
from app.services.retrieval import retrieve_chunks
from tests.conftest import delete_business

EMBEDDING_DIM = 1536


def test_updated_at_changes_and_description_is_not_unique(db: Session) -> None:
    shared = f"shared-{uuid4().hex}"
    first = Business(name="First", slug=f"first-{uuid4().hex[:12]}", description=shared)
    second = Business(name="Second", slug=f"second-{uuid4().hex[:12]}", description=shared)
    db.add(first)
    db.add(second)
    db.commit()
    db.refresh(first)
    db.refresh(second)
    try:
        first.updated_at = datetime(2020, 1, 1, tzinfo=UTC)
        db.add(first)
        db.commit()
        db.refresh(first)

        first.name = "First renamed"
        db.add(first)
        db.commit()
        db.refresh(first)

        assert first.updated_at.year == datetime.now(UTC).year
        assert second.description == shared
    finally:
        delete_business(db, first.id)
        delete_business(db, second.id)


def test_retrieval_skips_chunks_from_unprocessed_documents(
    db: Session,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vector = [0.1] * EMBEDDING_DIM
    monkeypatch.setattr("app.services.retrieval.embed_text", lambda text: vector)

    ready = Document(
        business_id=business.id,
        filename="ready.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.PROCESSED,
    )
    failed = Document(
        business_id=business.id,
        filename="failed.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.FAILED,
    )
    db.add(ready)
    db.add(failed)
    db.commit()
    db.refresh(ready)
    db.refresh(failed)

    db.add(
        DocumentChunk(
            document_id=ready.id,
            business_id=business.id,
            chunk_index=0,
            chunk_text="ready chunk",
            chunk_embedding=vector,
        )
    )
    db.add(
        DocumentChunk(
            document_id=failed.id,
            business_id=business.id,
            chunk_index=0,
            chunk_text="failed chunk",
            chunk_embedding=vector,
        )
    )
    db.commit()

    results = retrieve_chunks(db, business_id=business.id, question="anything", top_k=5)

    assert [result.chunk.chunk_text for result in results] == ["ready chunk"]
