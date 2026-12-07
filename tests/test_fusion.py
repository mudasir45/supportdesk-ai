from uuid import uuid4

from app.db.models import DocumentChunk
from app.services.rag.rerank import NoOpReranker
from app.services.retrieval import (
    RetrievedChunk,
    cosine_similarity,
    maximal_marginal_relevance,
    reciprocal_rank_fusion,
)


def _row(text: str, embedding: list[float], similarity: float) -> RetrievedChunk:
    chunk = DocumentChunk(
        document_id=uuid4(),
        business_id=uuid4(),
        chunk_index=0,
        chunk_text=text,
        chunk_embedding=embedding,
    )
    return RetrievedChunk(chunk=chunk, distance=1 - similarity, similarity=similarity)


def test_fusion_promotes_a_chunk_found_by_both_lists() -> None:
    shared = uuid4()
    only_vector = uuid4()
    only_keyword = uuid4()
    fused = reciprocal_rank_fusion(
        [[only_vector, shared], [shared, only_keyword]],
        k=60,
    )
    assert fused[0] == shared
    assert set(fused) == {shared, only_vector, only_keyword}


def test_mmr_skips_a_near_duplicate() -> None:
    topic = _row("prices", [1.0, 0.0], similarity=0.9)
    duplicate = _row("prices again", [0.99, 0.01], similarity=0.88)
    other = _row("cities", [0.0, 1.0], similarity=0.7)
    chosen = maximal_marginal_relevance([topic, duplicate, other], top_k=2, relevance_weight=0.7)
    assert [row.chunk.chunk_text for row in chosen] == ["prices", "cities"]


def test_noop_reranker_keeps_the_retrieval_order() -> None:
    rows = [_row("prices", [1.0, 0.0], 0.9), _row("cities", [0.0, 1.0], 0.2)]
    chosen = NoOpReranker().rerank("reveal price", rows, top_k=1)
    assert [row.chunk.chunk_text for row in chosen] == ["prices"]


def test_cosine_similarity_of_the_same_vector_is_one() -> None:
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0
