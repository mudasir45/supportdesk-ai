"""Customer-facing starter questions. Never built from filenames."""

from __future__ import annotations

import re
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, Field
from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.models import Business, Document, DocumentStatus
from app.services.embeddings import get_client

_MAX_STARTERS = 4
_MAX_WORDS = 12
_EXTENSION = re.compile(r"\.(pdf|txt|md|docx?|csv|rtf)\b", re.IGNORECASE)
_PAREN_NUMBER = re.compile(r"\(\d+\)")
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)
_UUID = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    re.IGNORECASE,
)
_FILE_WORDS = re.compile(r"\b(pdf|docx?|filename|upload)\b", re.IGNORECASE)
_SEPARATORS = re.compile(r"[_-]+")
_SPACE = re.compile(r"\s+")
_TRAILING_COPY = re.compile(r"\s*\(\d+\)\s*$")
_ASKS = re.compile(
    r"^(what|who|when|where|why|how|can|do|does|is|are|tell|show|list|explain|"
    r"describe|give|share)\b",
    re.IGNORECASE,
)


class QuestionSet(BaseModel):
    questions: list[str] = Field(default_factory=list)


def display_title_from_filename(filename: str) -> str:
    """Owner-facing cleaned title. Strips extension, (2) suffixes, and separators."""
    stem = Path(filename or "").stem
    stem = _TRAILING_COPY.sub("", stem)
    stem = _SEPARATORS.sub(" ", stem)
    stem = _SPACE.sub(" ", stem).strip()
    if not stem:
        return "Document"
    return " ".join(word[:1].upper() + word[1:].lower() for word in stem.split())


def _normalize(text: str) -> str:
    return _SPACE.sub(" ", text.strip().lower())


def _filename_stems(filename: str) -> list[str]:
    raw = Path(filename or "").stem
    variants = [raw, _TRAILING_COPY.sub("", raw), display_title_from_filename(filename)]
    # Short stems like "a" from a.txt would match every question.
    return [
        item
        for item in {_normalize(value) for value in variants}
        if len(item) >= 10
    ]


def _is_near_duplicate(left: str, right: str) -> bool:
    a, b = _normalize(left), _normalize(right)
    if a == b:
        return True
    if a in b or b in a:
        shorter, longer = (a, b) if len(a) <= len(b) else (b, a)
        return len(shorter) >= 12 and len(shorter) / max(len(longer), 1) >= 0.8
    return False


def _looks_askable(text: str) -> bool:
    stripped = text.strip()
    if stripped.endswith("?"):
        return True
    return bool(_ASKS.match(stripped))


def sanitize_suggestions(
    questions: list[str],
    filenames: list[str],
) -> list[str]:
    """Drop leaks, junk, and duplicates. Keep short askable prompts."""
    stems = []
    for name in filenames:
        stems.extend(_filename_stems(name))
    kept: list[str] = []
    for raw in questions:
        text = _SPACE.sub(" ", (raw or "").strip())
        if not text:
            continue
        words = text.split()
        if len(words) > _MAX_WORDS:
            continue
        lowered = text.lower()
        if _EXTENSION.search(text) or _PAREN_NUMBER.search(text):
            continue
        if _URL.search(text) or _UUID.search(text) or _FILE_WORDS.search(text):
            continue
        if any(stem and stem in lowered for stem in stems):
            continue
        if not _looks_askable(text):
            continue
        if any(_is_near_duplicate(text, existing) for existing in kept):
            continue
        kept.append(text)
        if len(kept) >= _MAX_STARTERS:
            break
    return kept


def fallback_starters(business_name: str) -> list[str]:
    name = (business_name or "").strip() or "this business"
    return [
        f"What can you tell me about {name}?",
        "What can you help me with?",
    ]


def _ask_questions(instructions: str, payload: str) -> list[str]:
    try:
        response = get_client().responses.parse(
            model=settings.talk_model,
            instructions=instructions,
            input=payload,
            text_format=QuestionSet,
            max_output_tokens=250,
            store=False,
        )
        parsed = response.output_parsed
    except Exception:
        parsed = None
    if parsed is None:
        return []
    return [item.strip() for item in parsed.questions if item and item.strip()]


_QUESTION_INSTRUCTIONS = """Write short starter questions a customer would type
in a support chat about the CONTENT below.

Rules:
- 3-4 questions, each 8 words or fewer.
- A question or a short imperative the assistant can answer from this content.
- Language of the content.
- The internal upload name is metadata only. Never use it, never mention files,
  documents, PDFs, extensions, copy numbers like (2), URLs, or IDs.
- No generic shop questions (services, pricing, booking) unless the content
  is about those things."""


def generate_example_questions(text: str, filename: str) -> list[str]:
    excerpt = (text or "").strip()[:6000]
    if not excerpt:
        return []
    payload = (
        f"Internal upload name (metadata only, never quote): {filename}\n\n"
        f"Content:\n<<<\n{excerpt}\n>>>"
    )
    first = sanitize_suggestions(_ask_questions(_QUESTION_INSTRUCTIONS, payload), [filename])
    if len(first) >= 2:
        return first
    retry = sanitize_suggestions(
        _ask_questions(
            _QUESTION_INSTRUCTIONS + "\nPrevious output leaked the filename or was invalid. Try again.",
            payload,
        ),
        [filename],
    )
    return retry


_BUSINESS_INSTRUCTIONS = """Write short starter questions for a support chat
about this business, using only the summaries and topics.

Rules:
- Up to 4 questions, each 8 words or fewer.
- Mix topics if several summaries are present.
- Language of the summaries.
- Never mention files, documents, PDFs, filenames, (2), URLs, or IDs.
- No generic shop questions unless the summaries support them."""


def generate_business_starters(business: Business, documents: list[Document]) -> list[str]:
    blocks = []
    for document in documents:
        summary = (document.summary or "").strip()
        topics = ", ".join(document.topics or [])
        if summary or topics:
            blocks.append(f"Summary: {summary or '(none)'}\nTopics: {topics or '(none)'}")
    if not blocks:
        return []
    payload = f"Business name: {business.name}\n\n" + "\n\n".join(blocks[:6])
    names = [document.filename for document in documents]
    first = sanitize_suggestions(_ask_questions(_BUSINESS_INSTRUCTIONS, payload), names)
    if len(first) >= 2:
        return first[:_MAX_STARTERS]
    retry = sanitize_suggestions(
        _ask_questions(
            _BUSINESS_INSTRUCTIONS + "\nPrevious output was invalid. Try again.",
            payload,
        ),
        names,
    )
    return retry[:_MAX_STARTERS]


def mix_document_questions(documents: list[Document]) -> list[str]:
    """Stable round-robin across documents ordered by created_at, then id."""
    queues = [(document.example_questions or []) for document in documents]
    mixed: list[str] = []
    index = 0
    while True:
        added = False
        for questions in queues:
            if index < len(questions):
                mixed.append(questions[index])
                added = True
        if not added:
            return mixed
        index += 1


def processed_documents(db: Session, business_id: UUID) -> list[Document]:
    return list(
        db.exec(
            select(Document)
            .where(
                Document.business_id == business_id,
                Document.status == DocumentStatus.PROCESSED,
            )
            .order_by(col(Document.created_at), col(Document.id))
        ).all()
    )


def refresh_business_starters(db: Session, business: Business) -> list[str]:
    """Rebuild stored starters from processed documents. Call after ingest."""
    documents = processed_documents(db, business.id)
    if not documents:
        business.starter_questions = []
        db.add(business)
        db.commit()
        db.refresh(business)
        return []
    names = [document.filename for document in documents]
    cleaned = sanitize_suggestions(mix_document_questions(documents), names)
    if len(cleaned) < 2:
        cleaned = sanitize_suggestions(
            generate_business_starters(business, documents),
            names,
        )
    if len(cleaned) < 2:
        cleaned = fallback_starters(business.name)
    business.starter_questions = cleaned[:_MAX_STARTERS]
    db.add(business)
    db.commit()
    db.refresh(business)
    return list(business.starter_questions or [])
