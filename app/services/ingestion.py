import io
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from sqlmodel import Session, col, select

from pydantic import BaseModel, Field as PydanticField

from app.core.config import settings
from app.db.models import Document, DocumentChunk, DocumentStatus
from app.services.embeddings import embed_texts, get_client
from app.services.starters import generate_example_questions, sanitize_suggestions

BATCH_SIZE = 100
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


@dataclass(frozen=True)
class ChunkDraft:
    """Raw chunk text for display, plus the heading path used only at embed time."""

    text: str
    section_path: str
    page_number: int | None


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Return the plain text inside an uploaded file."""
    return "\n".join(text for text, _page in extract_pages(file_bytes, filename))


def extract_pages(file_bytes: bytes, filename: str) -> list[tuple[str, int | None]]:
    """Return (page text, page number). Page number is set for PDFs only."""
    name = filename.lower()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        return [
            (page.extract_text() or "", number)
            for number, page in enumerate(reader.pages, start=1)
        ]
    if name.endswith((".txt", ".md")):
        return [(file_bytes.decode("utf-8", errors="ignore"), None)]
    raise ValueError(f"Unsupported file type: {filename}")


def document_title(text: str, filename: str) -> str:
    """Use the first markdown H1, otherwise the filename."""
    for line in text.splitlines():
        match = _HEADING.match(line.strip())
        if match and len(match.group(1)) == 1:
            return _clean_heading(match.group(2))
    return Path(filename).stem


def _clean_heading(text: str) -> str:
    return text.replace("\\.", ".").strip()


def embedding_input(section_path: str | None, chunk_text: str) -> str:
    """Prefix stored text with its heading path. The stored chunk itself stays raw."""
    path = (section_path or "").strip()
    if not path:
        return chunk_text
    return f"{path}\n\n{chunk_text}"


def _split_body(body: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    body = body.strip()
    if not body:
        return []
    if len(body) <= chunk_size:
        return [body]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_text(body)


def chunk_pages(
    pages: list[tuple[str, int | None]],
    title: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[ChunkDraft]:
    """Split pages on markdown headings, carrying the heading stack across pages."""
    stack: list[tuple[int, str]] = []
    if title:
        stack.append((1, title))
    drafts: list[ChunkDraft] = []
    buffer: list[str] = []
    buffer_page: int | None = None

    def flush() -> None:
        nonlocal buffer_page
        path = " > ".join(name for _, name in stack) or title
        for piece in _split_body("\n".join(buffer), chunk_size, chunk_overlap):
            drafts.append(ChunkDraft(text=piece, section_path=path, page_number=buffer_page))
        buffer.clear()
        buffer_page = None

    for page_text, page_number in pages:
        for line in page_text.splitlines():
            match = _HEADING.match(line.strip())
            if match:
                flush()
                level = len(match.group(1))
                heading = _clean_heading(match.group(2))
                if level == 1 and stack and stack[0][1] == heading:
                    continue
                while stack and stack[-1][0] >= level:
                    stack.pop()
                stack.append((level, heading))
                continue
            if buffer_page is None:
                buffer_page = page_number
            buffer.append(line)
        flush()
    return drafts


def merge_short_chunks(pieces: list[str], minimum: int = 160) -> list[str]:
    """Prefix a tiny fragment onto the next real chunk so a header line is not stranded."""
    merged: list[str] = []
    pending = ""
    for piece in pieces:
        text = piece.strip()
        if not text:
            continue
        if len(text) < minimum:
            pending = f"{pending}\n{text}".strip()
            continue
        if pending:
            text = f"{pending}\n{text}"
            pending = ""
        merged.append(text)
    if pending:
        if merged:
            merged[-1] = f"{merged[-1].rstrip()}\n{pending}"
        else:
            merged.append(pending)
    return merged


def prepare_chunks(file_bytes: bytes, filename: str) -> list[ChunkDraft]:
    """Chunk an uploaded file for indexing.

    Heading-sized chunks (about 900 characters, with the heading path prefixed
    onto the embedding) lowered hit@5 from 0.769 to 0.538 on the golden set,
    so the index keeps the 500/100 split and embeds the raw text.
    """
    text = extract_text(file_bytes, filename)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return [
        ChunkDraft(text=piece, section_path=None, page_number=None)
        for piece in merge_short_chunks(splitter.split_text(text))
        if piece.strip()
    ]


def chunk_text(text: str) -> list[str]:
    """Split plain text. Prefer prepare_chunks when the filename is known."""
    drafts = chunk_pages([(text, None)], document_title(text, "document"), settings.chunk_size, settings.chunk_overlap)
    return [draft.text for draft in drafts]


def iter_embed_document_chunks(db: Session, document: Document) -> Iterator[tuple[int, int]]:
    """Embed missing chunks. Yields (done, total) after each batch, including (0, total)."""
    chunks = db.exec(
        select(DocumentChunk)
        .where(
            DocumentChunk.document_id == document.id,
            col(DocumentChunk.chunk_embedding).is_(None),
        )
        .order_by(DocumentChunk.chunk_index)
    ).all()
    total = len(chunks)
    yield 0, total
    if not chunks:
        return

    embedded_count = 0
    for start in range(0, total, BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        vectors = embed_texts([chunk.chunk_text for chunk in batch])
        for chunk, vector in zip(batch, vectors, strict=True):
            chunk.chunk_embedding = vector
        db.commit()
        embedded_count += len(batch)
        yield embedded_count, total


def embed_document_chunks(
    db: Session,
    document: Document,
    on_progress: Callable[[int, int], None] | None = None,
) -> int:
    """Fill embeddings for chunks that do not have one yet.

    The vector is built from the heading path plus the raw chunk. The stored
    chunk text is left unchanged for display and answering.
    """
    embedded_count = 0
    for done, total in iter_embed_document_chunks(db, document):
        embedded_count = done
        if on_progress is not None:
            on_progress(done, total)
    return embedded_count


class DocumentProfile(BaseModel):
    summary: str = PydanticField(min_length=1)
    topics: list[str]
    example_questions: list[str] = PydanticField(default_factory=list)


_PROFILE_INSTRUCTIONS = """Read the document excerpt. Return structured fields only.

summary: 2-3 plain-language sentences a support agent could say out loud.
topics: 3-5 short topic phrases (2-5 words each). Everyday words, not heading dumps,
not version numbers, not architecture jargon unless a customer would ask it that way.
example_questions: 3-5 questions a customer might actually ask about this content.
Each question 8 words or fewer. Never mention the upload name, files, PDFs,
extensions, or copy numbers like (2).

Use only the excerpt. Keep names, numbers, and prices exact. Do not invent offerings.
Write in the language of the document. The filename is metadata, not content."""


def generate_document_profile(text: str, filename: str) -> DocumentProfile | None:
    excerpt = text.strip()[:8000]
    if not excerpt:
        return None
    prompt = (
        f"Internal upload name (metadata only, never quote): {filename}\n\n"
        f"Excerpt:\n<<<\n{excerpt}\n>>>"
    )
    try:
        response = get_client().responses.parse(
            model=settings.talk_model,
            instructions=_PROFILE_INSTRUCTIONS,
            input=prompt,
            text_format=DocumentProfile,
            max_output_tokens=400,
            store=False,
        )
        parsed = response.output_parsed
    except Exception:
        parsed = None
    if parsed is None or not parsed.summary.strip():
        return None
    topics = [item.strip() for item in parsed.topics if item and item.strip()][:5]
    questions = sanitize_suggestions(
        [item.strip() for item in parsed.example_questions if item and item.strip()],
        [filename],
    )
    if len(questions) < 2:
        questions = generate_example_questions(excerpt, filename)
    return DocumentProfile(
        summary=parsed.summary.strip(),
        topics=topics,
        example_questions=questions,
    )


def save_document_profile(document: Document, profile: DocumentProfile | None) -> None:
    if profile is None:
        return
    document.summary = profile.summary
    document.topics = profile.topics
    document.example_questions = profile.example_questions


def chunk_bodies(db: Session, document_id) -> str:
    rows = db.exec(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    ).all()
    return "\n\n".join(row.chunk_text for row in rows)


def fill_document_profile(db: Session, document: Document) -> bool:
    """Generate summary, topics, and example questions when any are missing."""
    cleaned = sanitize_suggestions(document.example_questions or [], [document.filename])
    if cleaned != list(document.example_questions or []):
        document.example_questions = cleaned
        db.add(document)
        db.commit()
    has_summary = bool((document.summary or "").strip())
    has_topics = document.topics is not None
    has_examples = len(cleaned) >= 2
    if has_summary and has_topics and has_examples:
        return False
    text = chunk_bodies(db, document.id)
    profile = generate_document_profile(text, document.filename)
    if profile is None:
        return False
    save_document_profile(document, profile)
    db.add(document)
    db.commit()
    return True


def heal_document_status(db: Session, document: Document) -> Document:
    """Leave every document PROCESSED or FAILED. Retry embeddings when chunks exist."""
    chunks = db.exec(
        select(DocumentChunk).where(DocumentChunk.document_id == document.id)
    ).all()
    if not chunks:
        document.status = DocumentStatus.FAILED
        db.add(document)
        db.commit()
        db.refresh(document)
        return document
    try:
        embed_document_chunks(db, document)
    except Exception:
        document.status = DocumentStatus.FAILED
        db.add(document)
        db.commit()
        db.refresh(document)
        return document
    document.status = DocumentStatus.PROCESSED
    db.add(document)
    db.commit()
    fill_document_profile(db, document)
    db.refresh(document)
    return document
