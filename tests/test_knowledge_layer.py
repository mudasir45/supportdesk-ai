import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.db.models import Business, Document, DocumentChunk, DocumentStatus, SourceType
from app.services.ingestion import DocumentProfile, heal_document_status
from app.services.rag.generation import GroundedAnswer
from app.services.rag.router import fallback_route, quick_intent, route_message
from app.services.rag.schemas import ChatTurn, Route
from app.services.retrieval import overview_chunks


def _route(intent: str, question: str) -> Route:
    return Route(intent=intent, standalone_query=question)  # type: ignore[arg-type]


def test_overview_quick_path_keeps_the_original_wording() -> None:
    text = "can I get more info about your bussiness"
    assert quick_intent(text) == "overview"
    route, model = route_message("imergix", None, [], text)
    assert route.intent == "overview"
    assert route.standalone_query == text
    assert model is None


def test_rewrite_never_translates_without_history() -> None:
    route = fallback_route(
        Route(intent="business", standalone_query="Aapka business kya karta hai?"),
        "what does your business do?",
        history=[],
    )
    assert route.standalone_query == "what does your business do?"


def test_rewrite_with_history_keeps_the_parsed_query() -> None:
    route = fallback_route(
        Route(intent="business", standalone_query="How can I book a service?"),
        "and booking?",
        history=[ChatTurn(role="user", content="What services do you offer?")],
    )
    assert route.standalone_query == "How can I book a service?"


def test_overview_does_not_vector_search(
    client: TestClient,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = {"retrieve": 0, "overview": 0}

    def retrieve(*args, **kwargs):
        calls["retrieve"] += 1
        raise AssertionError("overview must not vector-search")

    def overview(*args, **kwargs):
        calls["overview"] += 1
        return []

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("overview", args[-1]), None),
    )
    monkeypatch.setattr("app.services.rag.pipeline.retrieve_chunks", retrieve)
    monkeypatch.setattr("app.services.rag.pipeline.overview_chunks", overview)
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_from_chunks",
        lambda *args, **kwargs: GroundedAnswer(
            "full",
            "We publish an agentic AI engineer roadmap covering APIs and RAG.",
            [],
            None,
        ),
    )

    response = client.post(
        f"/business/{business.id}/chat",
        json={"question": "can I get more info about your bussiness"},
    )
    assert response.status_code == 200
    body = response.json()
    assert calls["retrieve"] == 0
    assert calls["overview"] == 1
    assert "roadmap" in body["answer"]


def test_overview_with_chunks_is_grounded(
    client: TestClient,
    business: Business,
    db: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = Document(
        business_id=business.id,
        filename="guide.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.PROCESSED,
        summary="A training roadmap.",
        topics=["APIs", "RAG"],
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    chunk = DocumentChunk(
        document_id=document.id,
        business_id=business.id,
        chunk_index=0,
        chunk_text="Learn FastAPI then RAG.",
        chunk_embedding=[0.1] * 1536,
    )
    db.add(chunk)
    db.commit()
    db.refresh(chunk)

    monkeypatch.setattr(
        "app.services.rag.pipeline.route_message",
        lambda *args, **kwargs: (_route("overview", "what do you offer"), None),
    )
    monkeypatch.setattr(
        "app.services.rag.pipeline.retrieve_chunks",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("no vector search")),
    )
    monkeypatch.setattr(
        "app.services.rag.pipeline.generate_from_chunks",
        lambda question, rows, **kwargs: GroundedAnswer(
            "full",
            "The documents cover a FastAPI and RAG training path.",
            [1] if rows else [],
            None,
        ),
    )

    response = client.post(
        f"/business/{business.id}/chat",
        json={"question": "what services are you offering?"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "grounded"
    assert body["handoff_created"] is False
    assert "FastAPI" in body["answer"]


def test_grounded_instructions_require_language_and_strict_none() -> None:
    from app.services.rag.generation import GROUNDED_INSTRUCTIONS

    assert "genuinely unrelated" in GROUNDED_INSTRUCTIONS
    assert LANGUAGE_SNIPPET in GROUNDED_INSTRUCTIONS


LANGUAGE_SNIPPET = "language of the customer's latest message"


def test_heal_pending_document_with_chunks(
    db: Session,
    business: Business,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("app.services.ingestion.embed_document_chunks", lambda db, document: 0)
    monkeypatch.setattr(
        "app.services.ingestion.generate_document_profile",
        lambda text, filename: DocumentProfile(summary="Short summary.", topics=["RAG"]),
    )
    document = Document(
        business_id=business.id,
        filename="stuck.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.PENDING,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    db.add(
        DocumentChunk(
            document_id=document.id,
            business_id=business.id,
            chunk_index=0,
            chunk_text="RAG chapter",
        )
    )
    db.commit()

    healed = heal_document_status(db, document)
    assert healed.status == DocumentStatus.PROCESSED
    assert healed.summary == "Short summary."
    assert healed.topics == ["RAG"]


def test_heal_pending_document_without_chunks_fails(
    db: Session,
    business: Business,
) -> None:
    document = Document(
        business_id=business.id,
        filename="empty.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.PENDING,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    healed = heal_document_status(db, document)
    assert healed.status == DocumentStatus.FAILED


def test_overview_chunks_are_first_n_per_processed_document(
    db: Session,
    business: Business,
) -> None:
    ready = Document(
        business_id=business.id,
        filename="ready.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.PROCESSED,
    )
    pending = Document(
        business_id=business.id,
        filename="later.txt",
        source_type=SourceType.TXT,
        status=DocumentStatus.PENDING,
    )
    db.add(ready)
    db.add(pending)
    db.commit()
    db.refresh(ready)
    db.refresh(pending)
    for index in range(4):
        db.add(
            DocumentChunk(
                document_id=ready.id,
                business_id=business.id,
                chunk_index=index,
                chunk_text=f"chunk-{index}",
            )
        )
    db.add(
        DocumentChunk(
            document_id=pending.id,
            business_id=business.id,
            chunk_index=0,
            chunk_text="ignored",
        )
    )
    db.commit()

    rows = overview_chunks(db, business.id, per_document=2)
    assert [row.chunk.chunk_text for row in rows] == ["chunk-0", "chunk-1"]
