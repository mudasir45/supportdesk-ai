import asyncio
import threading
from collections.abc import AsyncIterator, Iterator
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel
from sqlmodel import Session, select

from app.db.database import engine, get_session
from app.db.models import Business, Document, DocumentChunk, DocumentStatus, SourceType
from app.services.ingestion import (
    embed_document_chunks,
    fill_document_profile,
    iter_embed_document_chunks,
    prepare_chunks,
)
from app.services.retrieval import retrieve_chunks
from app.services.starters import display_title_from_filename, refresh_business_starters

router = APIRouter(tags=["documents"])

SessionDep = Annotated[Session, Depends(get_session)]

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}

EXT_TO_SOURCE = {
    ".pdf": SourceType.PDF,
    ".txt": SourceType.TXT,
    ".md": SourceType.MARKDOWN,
}

IngestKind = Literal["status", "done"]


class SearchRequest(BaseModel):
    question: str
    top_k: int = 5


def _extension(filename: str) -> str:
    return "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def _require_upload(business_id: UUID, filename: str, file_bytes: bytes, db: Session) -> None:
    if db.get(Business, business_id) is None:
        raise HTTPException(status_code=404, detail="Business not found")
    if _extension(filename) not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF, TXT, and MD files are allowed")
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file")


def _status(phase: str, detail: str, **extra: Any) -> tuple[IngestKind, dict[str, Any]]:
    return ("status", {"phase": phase, "detail": detail, **extra})


def ingest_uploaded_file(
    db: Session,
    business_id: UUID,
    filename: str,
    file_bytes: bytes,
) -> Iterator[tuple[IngestKind, dict[str, Any]]]:
    """Chunk, embed, and profile one file. Yields status updates, then the result."""
    ext = _extension(filename)
    document = Document(
        business_id=business_id,
        filename=filename,
        display_title=display_title_from_filename(filename),
        source_type=EXT_TO_SOURCE[ext],
        status=DocumentStatus.PROCESSING,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        yield _status("chunking", "Splitting the file into searchable pieces.")
        chunks = prepare_chunks(file_bytes, filename)
        if not chunks:
            raise ValueError("No readable text found in the file")
        count = len(chunks)
        yield _status(
            "chunking",
            f"Split into {count} chunk{'s' if count != 1 else ''}.",
            chunks=count,
        )
        yield _status("saving", f"Saving {count} chunks.")
        for index, chunk in enumerate(chunks):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    business_id=business_id,
                    chunk_index=index,
                    chunk_text=chunk.text,
                    section_path=chunk.section_path,
                    page_number=chunk.page_number,
                )
            )
        db.commit()
        yield _status("saving", f"Saved {count} chunks.", chunks=count)

        embedded = 0
        for done, total in iter_embed_document_chunks(db, document):
            embedded = done
            yield _status(
                "embedding",
                f"Embedding {done} of {total} chunks."
                if total
                else "No chunks to embed.",
                done=done,
                total=total,
            )
        yield _status(
            "profiling",
            "Writing a short summary and example questions.",
            chunks=count,
            embedded=embedded,
        )
        fill_document_profile(db, document)
        document.status = DocumentStatus.PROCESSED
        if not (document.display_title or "").strip():
            document.display_title = display_title_from_filename(filename)
        db.add(document)
        db.commit()
        db.refresh(document)
        business = db.get(Business, business_id)
        if business is not None:
            refresh_business_starters(db, business)
    except Exception as exc:
        document.status = DocumentStatus.FAILED
        db.add(document)
        db.commit()
        business = db.get(Business, business_id)
        if business is not None:
            refresh_business_starters(db, business)
        if isinstance(exc, ValueError):
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        raise HTTPException(status_code=500, detail="Document processing failed") from exc

    yield (
        "done",
        {
            "document_id": document.id,
            "filename": filename,
            "chunks_created": count,
            "chunks_embedded": embedded,
            "status": document.status,
            "summary": document.summary,
            "topics": document.topics or [],
        },
    )


def _run_ingest(
    business_id: UUID,
    filename: str,
    file_bytes: bytes,
) -> dict[str, Any]:
    with Session(engine) as db:
        result: dict[str, Any] | None = None
        for kind, payload in ingest_uploaded_file(db, business_id, filename, file_bytes):
            if kind == "done":
                result = payload
        if result is None:
            raise HTTPException(status_code=500, detail="Document processing failed")
        return result


def _ingest_sse(
    business_id: UUID,
    filename: str,
    file_bytes: bytes,
) -> Iterator[ServerSentEvent]:
    yield ServerSentEvent(
        data={"phase": "reading", "detail": f"Received {filename}."},
        event="status",
    )
    with Session(engine) as db:
        for kind, payload in ingest_uploaded_file(db, business_id, filename, file_bytes):
            yield ServerSentEvent(data=payload, event=kind)


async def _upload_events(
    business_id: UUID,
    filename: str,
    file_bytes: bytes,
) -> AsyncIterator[ServerSentEvent]:
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[object] = asyncio.Queue()
    finished = object()

    def produce() -> None:
        try:
            for event in _ingest_sse(business_id, filename, file_bytes):
                loop.call_soon_threadsafe(queue.put_nowait, event)
        except HTTPException as exc:
            detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
            loop.call_soon_threadsafe(
                queue.put_nowait,
                ServerSentEvent(data={"detail": detail}, event="error"),
            )
        except Exception:
            loop.call_soon_threadsafe(
                queue.put_nowait,
                ServerSentEvent(
                    data={"detail": "Document processing failed"},
                    event="error",
                ),
            )
        finally:
            loop.call_soon_threadsafe(queue.put_nowait, finished)

    threading.Thread(target=produce, name="document-ingest", daemon=True).start()
    while True:
        item = await queue.get()
        if item is finished:
            break
        if isinstance(item, ServerSentEvent):
            yield item


@router.post("/business/{business_id}/documents")
async def upload_document(
    business_id: UUID,
    file: Annotated[UploadFile, File()],
    db: SessionDep,
) -> dict:
    filename = file.filename or ""
    file_bytes = await file.read()
    _require_upload(business_id, filename, file_bytes, db)
    return _run_ingest(business_id, filename, file_bytes)


@router.post(
    "/business/{business_id}/documents/stream",
    response_class=EventSourceResponse,
)
async def upload_document_stream(
    business_id: UUID,
    file: Annotated[UploadFile, File()],
    db: SessionDep,
) -> AsyncIterator[ServerSentEvent]:
    filename = file.filename or ""
    file_bytes = await file.read()
    _require_upload(business_id, filename, file_bytes, db)
    async for event in _upload_events(business_id, filename, file_bytes):
        yield event


@router.get("/business/{business_id}/documents")
def list_documents(business_id: UUID, db: SessionDep) -> list[dict]:
    if db.get(Business, business_id) is None:
        raise HTTPException(status_code=404, detail="Business not found")

    documents = db.exec(
        select(Document).where(Document.business_id == business_id)
    ).all()
    return [
        {
            "id": document.id,
            "filename": document.filename,
            "display_title": document.display_title
            or display_title_from_filename(document.filename),
            "status": document.status,
            "summary": document.summary,
            "topics": document.topics or [],
            "created_at": document.created_at.isoformat() if document.created_at else None,
        }
        for document in documents
    ]


@router.get("/business/{business_id}/documentchunks")
def list_document_chunks(
    business_id: UUID,
    db: SessionDep,
) -> list[dict]:
    if db.get(Business, business_id) is None:
        raise HTTPException(status_code=404, detail="Business not found")

    document_chunks = db.exec(
        select(DocumentChunk).where(DocumentChunk.business_id == business_id)
    ).all()

    return [
        {
            "id": document_chunk.id,
            "document_id": document_chunk.document_id,
            "chunk_index": document_chunk.chunk_index,
            "chunk_text": document_chunk.chunk_text,
            "chunk_embedding": document_chunk.chunk_embedding,
            "created_at": document_chunk.created_at.isoformat() if document_chunk.created_at else None,
        }
        for document_chunk in document_chunks
    ]


@router.post("/business/{business_id}/documents/{document_id}/embed")
def embed_existing_document(
    business_id: UUID,
    document_id: UUID,
    db: SessionDep,
):
    document = (
        db.exec(
            select(Document).where(
                Document.id == document_id,
                Document.business_id == business_id,
            )
        ).first()
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    embedded = embed_document_chunks(db, document)
    return {
        "document_id": str(document.id),
        "chunks_embedded": embedded,
        "status": str(document.status),
    }


@router.post("/business/{business_id}/search")
def search_chunks(
    business_id: UUID,
    request: SearchRequest,
    db: SessionDep,
):
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    results = retrieve_chunks(
        db,
        business_id=business_id,
        question=request.question,
        top_k=request.top_k,
    )

    return [
        {
            "chunk_id": str(result.chunk.id),
            "document_id": str(result.chunk.document_id),
            "chunk_index": result.chunk.chunk_index,
            "chunk_text": result.chunk.chunk_text,
            "similarity": round(result.similarity, 4),
            "distance": round(result.distance, 4),
        }
        for result in results
    ]
