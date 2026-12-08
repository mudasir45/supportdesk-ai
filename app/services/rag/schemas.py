from typing import Literal

from pydantic import BaseModel

Intent = Literal[
    "conversation",
    "business",
    "overview",
    "human_request",
    "out_of_scope",
    "clarify",
]
Answerability = Literal["full", "partial", "none", "unrelated"]
Mode = Literal[
    "conversation",
    "out_of_scope",
    "grounded",
    "partial",
    "handoff",
    "clarify",
]


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class Route(BaseModel):
    intent: Intent
    standalone_query: str
    frustrated: bool = False


class GenerationResult(BaseModel):
    """Structured output of the grounded answer call. Every field is required."""

    answerability: Answerability
    answer: str
    citations: list[int]
    missing: str
