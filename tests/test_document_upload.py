import json

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.db.models import Business, Document, DocumentStatus
from app.services.ingestion import ChunkDraft


def _prepare(_file_bytes: bytes, _filename: str) -> list[ChunkDraft]:
    return [
        ChunkDraft(text="First piece of the document.", section_path=None, page_number=None),
        ChunkDraft(text="Second piece of the document.", section_path=None, page_number=None),
    ]


def _embed(_db: Session, _document: Document):
    yield 0, 2
    yield 2, 2


def _stub_ingest(monkeypatch) -> None:
    monkeypatch.setattr("app.api.documents.prepare_chunks", _prepare)
    monkeypatch.setattr("app.api.documents.iter_embed_document_chunks", _embed)
    monkeypatch.setattr("app.api.documents.fill_document_profile", lambda db, document: None)


def test_json_upload_still_returns_the_result(
    client: TestClient,
    business: Business,
    monkeypatch,
) -> None:
    _stub_ingest(monkeypatch)
    response = client.post(
        f"/business/{business.id}/documents",
        files={"file": ("guide.txt", b"hello from the guide", "text/plain")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "guide.txt"
    assert body["chunks_created"] == 2
    assert body["chunks_embedded"] == 2
    assert body["status"] == DocumentStatus.PROCESSED


def test_stream_upload_reports_chunking_and_embedding(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch,
) -> None:
    _stub_ingest(monkeypatch)
    with client.stream(
        "POST",
        f"/business/{business.id}/documents/stream",
        files={"file": ("guide.txt", b"hello from the guide", "text/plain")},
    ) as response:
        assert response.status_code == 200
        body = "".join(response.iter_text())

    assert "event: status" in body
    assert "event: done" in body
    phases = []
    done = None
    for block in body.split("\n\n"):
        event = None
        data = None
        for line in block.splitlines():
            if line.startswith("event:"):
                event = line.removeprefix("event:").strip()
            elif line.startswith("data:"):
                data = json.loads(line.removeprefix("data:").strip())
        if event == "status" and isinstance(data, dict):
            phases.append(data.get("phase"))
        if event == "done":
            done = data
    assert "reading" in phases
    assert "chunking" in phases
    assert "saving" in phases
    assert "embedding" in phases
    assert "profiling" in phases
    assert done is not None
    assert done["filename"] == "guide.txt"
    assert done["chunks_created"] == 2
    row = db.exec(select(Document).where(Document.business_id == business.id)).first()
    assert row is not None
    assert row.status == DocumentStatus.PROCESSED


def test_upload_rejects_an_empty_file(client: TestClient, business: Business) -> None:
    response = client.post(
        f"/business/{business.id}/documents",
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert response.status_code == 400
