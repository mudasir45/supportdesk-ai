from typing import Literal

from pydantic import BaseModel

Intent = Literal["conversation", "business", "human_request", "out_of_scope"]
Answerability = Literal["full", "partial", "none"]
Mode = Literal["conversation", "out_of_scope", "grounded", "partial", "handoff"]


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Route(BaseModel):
    intent: Intent
    standalone_query: str


class GenerationResult(BaseModel):
    """Structured output of the grounded answer call. Every field is required."""

    answerability: Answerability
    answer: str
    citations: list[int]
    missing: str
