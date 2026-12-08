"""Heal document status, fill profiles, and refresh chat starters.

Usage, from the app container:

    python -m app.scripts.backfill_document_profiles
"""

from sqlmodel import Session, select

from app.db.database import engine
from app.db.models import Business, Document
from app.services.ingestion import fill_document_profile, heal_document_status
from app.services.starters import (
    display_title_from_filename,
    refresh_business_starters,
    sanitize_suggestions,
)


def main() -> None:
    with Session(engine) as db:
        documents = db.exec(select(Document)).all()
        healed = 0
        profiled = 0
        for document in documents:
            heal_document_status(db, document)
            db.refresh(document)
            healed += 1
            document.display_title = (
                document.display_title or display_title_from_filename(document.filename)
            )
            document.example_questions = sanitize_suggestions(
                document.example_questions or [],
                [document.filename],
            )
            db.add(document)
            db.commit()
            if fill_document_profile(db, document):
                profiled += 1
            print(
                f"{document.filename}: status={document.status.value} "
                f"title={document.display_title!r} "
                f"summary={'yes' if document.summary else 'no'} "
                f"examples={len(document.example_questions or [])}"
            )

        refreshed = 0
        for business in db.exec(select(Business)).all():
            questions = refresh_business_starters(db, business)
            refreshed += 1
            print(f"{business.name}: starters={questions}")
        print(f"healed={healed} new_profiles={profiled} businesses={refreshed}")


if __name__ == "__main__":
    main()
