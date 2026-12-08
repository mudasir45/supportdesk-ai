import re
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, literal_column
from sqlmodel import Session, col, select

from app.core.config import settings
from app.db.models import Document, DocumentChunk, DocumentStatus
from app.services.embeddings import embed_text

@dataclass
class RetrievedChunk:
    """A retrieved chunk with its distance and similarity to the question."""
    chunk: DocumentChunk
    distance: float
    similarity: float


def cosine_similarity(left: list[float], right: list[float]) -> float:
    dot = 0.0
    left_norm = 0.0
    right_norm = 0.0
    for a, b in zip(left, right, strict=False):
        dot += a * b
        left_norm += a * a
        right_norm += b * b
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / ((left_norm ** 0.5) * (right_norm ** 0.5))


def reciprocal_rank_fusion(rankings: list[list[UUID]], k: int = 60) -> list[UUID]:
    """Merge ranked id lists. A higher fused score sorts first."""
    scores: dict[UUID, float] = {}
    for ranking in rankings:
        for index, item_id in enumerate(ranking, start=1):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + index)
    return sorted(scores, key=lambda item_id: scores[item_id], reverse=True)


def maximal_marginal_relevance(
    rows: list[RetrievedChunk],
    top_k: int,
    relevance_weight: float,
) -> list[RetrievedChunk]:
    """Pick top_k chunks, preferring relevant ones that are not copies of each other."""
    if top_k <= 0 or not rows:
        return []
    selected: list[RetrievedChunk] = []
    remaining = list(rows)
    while remaining and len(selected) < top_k:
        if not selected:
            best = max(remaining, key=lambda row: row.similarity)
        else:
            best = max(remaining, key=lambda row: _mmr_score(row, selected, relevance_weight))
        remaining.remove(best)
        selected.append(best)
    return selected


def _mmr_score(
    row: RetrievedChunk,
    selected: list[RetrievedChunk],
    relevance_weight: float,
) -> float:
    redundancy = max(_pair_similarity(row, other) for other in selected)
    return relevance_weight * row.similarity - (1.0 - relevance_weight) * redundancy


def _pair_similarity(left: RetrievedChunk, right: RetrievedChunk) -> float:
    if left.chunk.chunk_embedding is None or right.chunk.chunk_embedding is None:
        return 0.0
    return cosine_similarity(list(left.chunk.chunk_embedding), list(right.chunk.chunk_embedding))


def _processed_filter(business_id: UUID):
    return (
        DocumentChunk.business_id == business_id,
        Document.status == DocumentStatus.PROCESSED,
        col(DocumentChunk.chunk_embedding).is_not(None),
    )


def _vector_search(
    db: Session,
    business_id: UUID,
    question_vector: list[float],
    limit: int,
) -> list[RetrievedChunk]:
    distance = DocumentChunk.chunk_embedding.cosine_distance(question_vector)
    statement = (
        select(DocumentChunk, distance.label("distance"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(*_processed_filter(business_id))
        .order_by(distance)
        .limit(limit)
    )
    rows = db.exec(statement).all()
    return [
        RetrievedChunk(
            chunk=chunk,
            distance=float(distance),
            similarity=1 - float(distance),
        )
        for chunk, distance in rows
    ]


def _from_embedding(chunk: DocumentChunk, question_vector: list[float]) -> RetrievedChunk:
    similarity = 0.0
    if chunk.chunk_embedding is not None:
        similarity = cosine_similarity(question_vector, list(chunk.chunk_embedding))
    return RetrievedChunk(chunk=chunk, distance=1 - similarity, similarity=similarity)


_KEYWORD_STOP = frozenset(
    {
        "and",
        "or",
        "the",
        "a",
        "an",
        "to",
        "of",
        "for",
        "me",
        "my",
        "your",
        "you",
        "give",
        "what",
        "about",
        "how",
        "is",
        "are",
        "do",
        "does",
        "can",
        "please",
        "with",
        "that",
        "this",
        "from",
    }
)


def keyword_terms(question: str) -> list[str]:
    """Content words for lexical search. Short filler like 'and' is dropped."""
    tokens = re.findall(r"[0-9A-Za-z]+", question.lower())
    kept = [token for token in tokens if len(token) >= 3 and token not in _KEYWORD_STOP]
    if not kept:
        kept = [token for token in tokens if len(token) >= 3]
    chosen: list[str] = []
    for token in kept:
        if token not in chosen:
            chosen.append(token)
    return chosen[:8]


def _keyword_search(
    db: Session,
    business_id: UUID,
    question: str,
    limit: int,
    question_vector: list[float],
) -> list[RetrievedChunk]:
    """Lexical search with the simple text config so Roman Urdu is not stemmed away.

    Terms are OR-ed. plainto_tsquery AND-ed every token, so 'and linkedin' missed
    a line that contains linkedin but not the word and.
    """
    terms = keyword_terms(question)
    if not terms:
        return []
    search_vector = literal_column("documentchunk.search_vector")
    tsquery = func.to_tsquery("simple", " | ".join(terms))
    rank = func.ts_rank(search_vector, tsquery)
    statement = (
        select(DocumentChunk)
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(*_processed_filter(business_id), search_vector.op("@@")(tsquery))
        .order_by(rank.desc())
        .limit(limit)
    )
    return [_from_embedding(chunk, question_vector) for chunk in db.exec(statement).all()]


def _with_neighbors(
    db: Session,
    rows: list[RetrievedChunk],
    question_vector: list[float],
) -> list[RetrievedChunk]:
    """Add the previous and next chunk of the strongest hits."""
    seen = {row.chunk.id for row in rows}
    expanded = list(rows)
    for row in rows[:3]:
        for offset in (-1, 1):
            neighbor = db.exec(
                select(DocumentChunk).where(
                    DocumentChunk.document_id == row.chunk.document_id,
                    DocumentChunk.chunk_index == row.chunk.chunk_index + offset,
                    col(DocumentChunk.chunk_embedding).is_not(None),
                )
            ).first()
            if neighbor is None or neighbor.id in seen:
                continue
            seen.add(neighbor.id)
            expanded.append(_from_embedding(neighbor, question_vector))
    return expanded


def overview_chunks(
    db: Session,
    business_id: UUID,
    per_document: int | None = None,
) -> list[RetrievedChunk]:
    """First N chunks of each PROCESSED document. No vector search."""
    limit = per_document if per_document is not None else settings.overview_chunks_per_document
    documents = db.exec(
        select(Document)
        .where(
            Document.business_id == business_id,
            Document.status == DocumentStatus.PROCESSED,
        )
        .order_by(col(Document.created_at), col(Document.id))
    ).all()
    rows: list[RetrievedChunk] = []
    for document in documents:
        chunks = db.exec(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document.id)
            .order_by(col(DocumentChunk.chunk_index), col(DocumentChunk.id))
            .limit(max(limit, 0))
        ).all()
        for chunk in chunks:
            rows.append(RetrievedChunk(chunk=chunk, distance=0.0, similarity=1.0))
    return rows


def retrieve_chunks(
    db: Session,
    business_id: UUID,
    question: str,
    top_k: int = 5,
) -> list[RetrievedChunk]:
    """Return the top_k processed chunks for this business.

    Vector search is always on. Hybrid search and neighbor expansion are
    settings, so each can be measured on its own.
    """
    question_vector = embed_text(question)
    use_pool = settings.hybrid_search or settings.neighbor_expansion
    limit = settings.retrieval_candidate_k if use_pool else top_k
    vector_hits = _vector_search(db, business_id, question_vector, limit)
    if not use_pool:
        return _rerank(question, vector_hits, top_k)

    by_id = {row.chunk.id: row for row in vector_hits}
    rankings = [[row.chunk.id for row in vector_hits]]
    if settings.hybrid_search:
        keyword_hits = _keyword_search(
            db, business_id, question, settings.retrieval_candidate_k, question_vector
        )
        for row in keyword_hits:
            by_id.setdefault(row.chunk.id, row)
        rankings.append([row.chunk.id for row in keyword_hits])

    ordered = [by_id[chunk_id] for chunk_id in reciprocal_rank_fusion(rankings, settings.rrf_k) if chunk_id in by_id]
    if settings.neighbor_expansion:
        ordered = _with_neighbors(db, ordered, question_vector)
        ordered = maximal_marginal_relevance(ordered, top_k, settings.mmr_lambda)
    else:
        ordered = ordered[:top_k]
    return _rerank(question, ordered, top_k)


def _rerank(question: str, rows: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]:
    from app.services.rag.rerank import NoOpReranker

    return NoOpReranker().rerank(question, rows, top_k)
