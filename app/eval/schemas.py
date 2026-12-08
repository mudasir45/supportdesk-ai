from typing import Literal

from pydantic import BaseModel, Field

Behavior = Literal[
    "answer_full",
    "answer_partial",
    "handoff",
    "conversation",
    "out_of_scope",
    "human_request",
    "clarify",
]


class HistoryTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class EvalCase(BaseModel):
    id: str
    question: str
    history: list[HistoryTurn] = Field(default_factory=list)
    expected_behavior: Behavior
    must_retrieve: list[str] = Field(default_factory=list)
    must_include: list[str] = Field(default_factory=list)
    must_not_include: list[str] = Field(default_factory=list)


class GoldenSet(BaseModel):
    reviewed: bool
    business_slug: str
    document: str | None = None
    cases: list[EvalCase]
