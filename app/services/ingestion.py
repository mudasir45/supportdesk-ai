import io

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sqlmodel import Session, col, select

from app.db.models import Document, DocumentChunk
from app.services.embeddings import embed_texts

BATCH_SIZE = 100

def extract_text(file_bytes: bytes, filename: str) -> str:
    """ Return the plain text inside an uploaded file. """
    name = filename.lower()
    if name.endswith(".pdf"):
        return _extract_pdf(file_bytes)
    if name.endswith((".txt", ".md")):
        return file_bytes.decode("utf-8", errors="ignore")
    raise ValueError(f"Unsupported file type: {filename}")


def _extract_pdf(file_bytes: bytes) -> str:
    """ Return the plain text inside a PDF file. """
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages)

def chunk_text(text: str) -> list[str]:
    """ Split the text into chunks of 1000 characters. """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_text(text)


def embed_document_chunks(db: Session, document: Document) -> int:
    """ Fill the embedding colum for all un-embedded chunks of a document. 
    Returns how many chunks were embedded in this call."""

    chunks = db.exec(
        select(DocumentChunk)
        .where(
            DocumentChunk.document_id == document.id,
            col(DocumentChunk.chunk_embedding).is_(None),
        )
        .order_by(DocumentChunk.chunk_index)
    ).all()
    if not chunks:
        return 0

    embedded_count = 0
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start: start + BATCH_SIZE]
        vectors = embed_texts([chunk.chunk_text for chunk in batch])
        for chunk, vector in zip(batch, vectors, strict=True):
            chunk.chunk_embedding = vector
        db.commit()
        embedded_count += len(batch)

    return embedded_count


