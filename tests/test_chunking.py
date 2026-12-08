from app.services.ingestion import (
    chunk_pages,
    document_title,
    embedding_input,
    merge_short_chunks,
    prepare_chunks,
)


MARKDOWN = """# Servio

Intro line.

## 1\\. Pricing

A contact reveal costs 5 coins, which is PKR 50. The starter grant is separate.

## Cities

Launch cities are Depalpur and Okara.
"""


def test_chunks_keep_the_heading_path_and_store_raw_text() -> None:
    title = document_title(MARKDOWN, "servio prd.md")
    drafts = chunk_pages([(MARKDOWN, None)], title, chunk_size=900, chunk_overlap=150)

    paths = [draft.section_path for draft in drafts]
    assert title == "Servio"
    assert "Servio > 1. Pricing" in paths
    assert "Servio > Cities" in paths
    pricing = next(draft for draft in drafts if draft.section_path.endswith("Pricing"))
    assert "PKR 50" in pricing.text
    assert "Servio >" not in pricing.text
    assert embedding_input(pricing.section_path, pricing.text).startswith(
        "Servio > 1. Pricing\n\n"
    )
    assert all(draft.page_number is None for draft in drafts)


def test_long_section_splits_near_the_chunk_size() -> None:
    body = " ".join(["coin"] * 400)
    text = f"# Guide\n\n## Rules\n\n{body}\n"
    drafts = chunk_pages([(text, None)], "Guide", chunk_size=200, chunk_overlap=40)
    rules = [draft for draft in drafts if draft.section_path == "Guide > Rules"]
    assert len(rules) > 1
    assert all(len(draft.text) <= 200 for draft in rules)


def test_pdf_pages_keep_their_page_number() -> None:
    pages = [
        ("# Handbook\n\n## Setup\n\nTurn it on.", 1),
        ("Leave it running overnight.", 2),
    ]
    drafts = chunk_pages(pages, "Handbook", chunk_size=900, chunk_overlap=150)
    assert [(draft.page_number, draft.section_path) for draft in drafts] == [
        (1, "Handbook > Setup"),
        (2, "Handbook > Setup"),
    ]


def test_short_header_is_kept_with_the_following_chunk() -> None:
    header = "LinkedIn: linkedin.com/in/example"
    body = "\n\n".join("Backend work " * 40 for _ in range(6))
    drafts = prepare_chunks(f"{header}\n\n{body}".encode(), "resume.txt")
    assert drafts
    assert "linkedin.com/in/example" in drafts[0].text
    assert len(drafts[0].text) > len(header)
    assert merge_short_chunks([header, "A full paragraph about projects and tools."])[0].startswith(
        "LinkedIn:"
    )


def test_prepare_chunks_reads_markdown_bytes() -> None:
    drafts = prepare_chunks(MARKDOWN.encode(), "servio prd.md")
    assert any("Depalpur" in draft.text for draft in drafts)
