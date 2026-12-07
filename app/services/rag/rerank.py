from typing import Protocol

from app.services.retrieval import RetrievedChunk


class Reranker(Protocol):
    def rerank(
        self,
        question: str,
        rows: list[RetrievedChunk],
        top_k: int,
    ) -> list[RetrievedChunk]:
        """Return the rows that should be shown, best first."""


class NoOpReranker:
    """Keep the retrieval order. This is the default until a model is chosen."""

    def rerank(
        self,
        question: str,
        rows: list[RetrievedChunk],
        top_k: int,
    ) -> list[RetrievedChunk]:
        return rows[:top_k]
