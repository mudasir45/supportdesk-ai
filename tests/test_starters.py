from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db.models import Business, Document, DocumentStatus, SourceType
from app.services.starters import (
    display_title_from_filename,
    fallback_starters,
    mix_document_questions,
    refresh_business_starters,
    sanitize_suggestions,
)


RESUME = "mudassir amin python ai engineer resume (2).pdf"


def test_display_title_strips_extension_and_copy_suffix() -> None:
    assert display_title_from_filename("My_File-final (2).PDF") == "My File Final"
    assert display_title_from_filename(RESUME) == "Mudassir Amin Python Ai Engineer Resume"


def test_sanitizer_drops_filename_leaks_and_junk() -> None:
    cleaned = sanitize_suggestions(
        [
            "Can you tell me about mudassir amin python ai engineer resume (2)?",
            "Read resume (2).pdf",
            "See https://example.com/cv",
            f"Open {uuid4()}",
            "Python experience",
            "What is your Python experience?",
            "What is your Python experience?",
            "How many years have you built AI systems?",
            "Tell me about your backend work in great exhausting exhausting exhausting detail please",
        ],
        [RESUME],
    )
    joined = " ".join(cleaned).lower()
    assert RESUME.lower() not in joined
    assert "resume (2)" not in joined
    assert ".pdf" not in joined
    assert "(2)" not in joined
    assert "https://" not in joined
    assert cleaned[0] == "What is your Python experience?"
    assert "How many years have you built AI systems?" in cleaned


def test_fallback_is_neutral_not_commerce() -> None:
    prompts = fallback_starters("Its Mudassir")
    text = " ".join(prompts).lower()
    assert "what services do you offer?" not in text
    assert "Its Mudassir" in prompts[0]
    assert prompts[1] == "What can you help me with?"


def test_resume_filename_never_reaches_starters(
    db: Session,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.starters.generate_business_starters",
        lambda *_args, **_kwargs: [
            "Can you tell me about mudassir amin python ai engineer resume (2)?",
            "What skills are on the resume (2).pdf?",
        ],
    )
    document = Document(
        business_id=business.id,
        filename=RESUME,
        display_title=display_title_from_filename(RESUME),
        source_type=SourceType.PDF,
        status=DocumentStatus.PROCESSED,
        summary="Python and AI engineering work.",
        topics=["Python", "AI"],
        example_questions=[
            "Can you tell me about mudassir amin python ai engineer resume (2)?",
            "What is your Python experience?",
            "Which AI projects have you shipped?",
        ],
    )
    db.add(document)
    db.commit()

    questions = refresh_business_starters(db, business)
    blob = " ".join(questions).lower()
    assert RESUME.lower() not in blob
    assert "resume (2)" not in blob
    assert ".pdf" not in blob
    assert "(2)" not in blob
    assert len(questions) >= 2


def test_invalid_llm_twice_uses_neutral_fallback(
    db: Session,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.starters.generate_business_starters",
        lambda *_args, **_kwargs: ["What services do you offer?", "See file.pdf"],
    )
    document = Document(
        business_id=business.id,
        filename=RESUME,
        status=DocumentStatus.PROCESSED,
        example_questions=["See file.pdf", "upload ready"],
    )
    db.add(document)
    db.commit()
    business.name = "Its Mudassir"
    db.add(business)
    db.commit()

    questions = refresh_business_starters(db, business)
    assert questions == fallback_starters("Its Mudassir")
    assert "What services do you offer?" not in questions


def test_no_processed_documents_means_no_starters(
    client: TestClient,
    business: Business,
    db: Session,
) -> None:
    pending = Document(
        business_id=business.id,
        filename="soon.pdf",
        status=DocumentStatus.PENDING,
    )
    db.add(pending)
    db.commit()
    empty = client.get(f"/business/{business.id}/starters")
    assert empty.status_code == 200
    body = empty.json()
    assert body["questions"] == []
    assert body["processed_count"] == 0
    assert body["document_count"] == 1


def test_multiple_documents_mix_in_stable_order(db: Session, business: Business) -> None:
    first = Document(
        business_id=business.id,
        filename="a.txt",
        status=DocumentStatus.PROCESSED,
        example_questions=["What is project Alpha?", "Who leads Alpha?"],
    )
    second = Document(
        business_id=business.id,
        filename="b.txt",
        status=DocumentStatus.PROCESSED,
        example_questions=["What is project Beta?", "Who leads Beta?"],
    )
    db.add(first)
    db.commit()
    db.add(second)
    db.commit()
    db.refresh(first)
    db.refresh(second)
    mixed = mix_document_questions(
        sorted([second, first], key=lambda row: (row.created_at, row.id))
    )
    assert mixed[0] == "What is project Alpha?"
    assert mixed[1] == "What is project Beta?"
    assert mixed[2] == "Who leads Alpha?"
    questions = refresh_business_starters(db, business)
    again = refresh_business_starters(db, business)
    assert questions == again
    assert "What is project Alpha?" in questions
    assert "What is project Beta?" in questions
