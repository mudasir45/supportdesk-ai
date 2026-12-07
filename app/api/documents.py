from typing import Annotated
from uuid import UUID
from pydantic import BaseModel

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session, select

from app.db.models import Business, Document, DocumentChunk, SourceType, DocumentStatus
from app.db.database import get_session
from app.services.ingestion import embed_document_chunks, prepare_chunks
from app.services.retrieval import retrieve_chunks
router = APIRouter(tags=["documents"])

SessionDep = Annotated[Session, Depends(get_session)]

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md"}

EXT_TO_SOURCE = {
    ".pdf": SourceType.PDF,
    ".txt": SourceType.TXT,
    ".md": SourceType.MARKDOWN,
}

class SearchRequest(BaseModel):
    question: str
    top_k: int = 5


@router.post("/business/{business_id}/documents")
async def upload_document(
    business_id: UUID,
    file: Annotated[UploadFile, File()],
    db: SessionDep,
) -> dict:
    business = db.get(Business, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    filename = file.filename or ""
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only PDF, TXT, and MD files are allowed")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty file")

    document = Document(
        business_id=business_id,
        filename=filename,
        source_type=EXT_TO_SOURCE[ext],
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        chunks = prepare_chunks(file_bytes, filename)
        if not chunks:
            raise ValueError("No readable text found in the file")
    except ValueError as exc:
        document.status = DocumentStatus.FAILED
        db.commit()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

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
    document.status = DocumentStatus.PROCESSED
    db.commit()
    db.refresh(document)
    ambedded = embed_document_chunks(db, document)

    return {
        "document_id": document.id,
        "filename": filename,
        "chunks_created": len(chunks),
        "chunks_embedded": ambedded,
        "status": document.status,
    }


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
        db.exec(select(Document)
        .where(
            Document.id == document_id,
            Document.business_id == business_id,        
        ))
        .first()
    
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