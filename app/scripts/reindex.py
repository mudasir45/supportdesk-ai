"""Rebuild one document's chunks from its source file and embed them.

Usage, from the app container:

    python -m app.scripts.reindex --business testbusiness --file "/code/evals/servio prd.md"
"""

import argparse
from pathlib import Path

from sqlmodel import Session, col, delete, select

from app.db.database import engine
from app.db.models import Business, Document, DocumentChunk, DocumentStatus
from app.services.ingestion import embed_document_chunks, prepare_chunks


def reindex(business_slug: str, file_path: Path) -> None:
    file_bytes = file_path.read_bytes()
    drafts = prepare_chunks(file_bytes, file_path.name)
    if not drafts:
        raise SystemExit(f"No readable text in {file_path}")

    with Session(engine) as session:
        business = session.exec(select(Business).where(Business.slug == business_slug)).first()
        if business is None:
            raise SystemExit(f"No business with slug {business_slug!r}")
        document = session.exec(
            select(Document).where(
                Document.business_id == business.id,
                Document.filename == file_path.name,
            )
        ).first()
        if document is None:
            raise SystemExit(
                f"No document named {file_path.name!r} on {business_slug!r}"
            )

        session.exec(delete(DocumentChunk).where(col(DocumentChunk.document_id) == document.id))
        for index, draft in enumerate(drafts):
            session.add(
                DocumentChunk(
                    document_id=document.id,
                    business_id=business.id,
                    chunk_index=index,
                    chunk_text=draft.text,
                    section_path=draft.section_path,
                    page_number=draft.page_number,
                )
            )
        document.status = DocumentStatus.PROCESSED
        session.add(document)
        session.commit()
        session.refresh(document)
        embedded = embed_document_chunks(session, document)

    print(f"{file_path.name}: {len(drafts)} chunks, {embedded} embedded")


def main() -> None:
    parser = argparse.ArgumentParser(description="Re-chunk and re-embed one document.")
    parser.add_argument("--business", required=True, help="Business slug")
    parser.add_argument("--file", required=True, type=Path, help="Source PDF, TXT, or MD file")
    args = parser.parse_args()
    if not args.file.is_file():
        raise SystemExit(f"File not found: {args.file}")
    reindex(args.business, args.file)


if __name__ == "__main__":
    main()
