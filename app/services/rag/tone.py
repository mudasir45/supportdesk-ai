"""Customer-facing voice, acknowledgements, and follow-up limits.

The model writes the words. This module only blocks filler, repeated
questions, and a voice that claims to be the owner.
"""

from __future__ import annotations

import re

from app.services.rag.schemas import ChatTurn, Intent

_ACK = re.compile(
    r"^(sure|ok|okay|great|nice|awesome|perfect|alright|cool|got it|"
    r"thanks|thank you|thx|"
    r"(no[, ]*)?that'?s enough|"
    r"no thanks)"
    r"[\s.!~]*$",
    re.IGNORECASE,
)

_FOLLOWUP = re.compile(
    r"^(would you like|what would you like|do you want|anything else|"
    r"let me know|shall i|want me to|want more|how can i|"
    r"if you (need|have|want)|"
    r"feel free|great question|i appreciate your response)\b",
    re.IGNORECASE,
)

_BANNED = (
    "let me know",
    "i appreciate your response",
    "great question",
    "feel free",
    "if you have other questions",
    "if you need anything",
    "what would you like to know",
    "knowledge base",
)

_ACK_LINES = (
    "Got it.",
    "Sounds good.",
    "Alright.",
    "Okay.",
    "Sure.",
    "Understood.",
    "Thanks.",
)

_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def voice_rule(voice: str, business_name: str) -> str:
    """One persona line shared by every customer-facing prompt."""
    name = business_name.strip() or "this business"
    if voice == "first_person":
        return (
            f"Voice: first person. You are {name}. "
            "Use I and my for your own work, links, and experience. "
            "Keep that voice for the whole reply, including notes to the customer."
        )
    return (
        f"Voice: assistant. You are SupportDesk AI, an assistant for {name}. "
        f"Talk about {name} in the third person, using their name or they/their. "
        'Never claim their experience or accounts as your own: no "I have", '
        '"my GitHub", "my LinkedIn", or "my experience" about them. '
        "You may introduce yourself once, briefly, as an assistant, and never as the person."
    )


def is_acknowledgment(question: str) -> bool:
    return _ACK.match(question.strip()) is not None


def followup_allowed(history: list[ChatTurn]) -> bool:
    """At most one question in four assistant turns, and never twice in a row."""
    replies = [turn.content.strip() for turn in history if turn.role == "assistant" and turn.content.strip()]
    recent = replies[-4:]
    return not any(text.endswith("?") for text in recent)


def questions_allowed(intent: Intent, history: list[ChatTurn], question: str) -> bool:
    """A question is only for a genuinely ambiguous clarify turn, and not often."""
    if is_acknowledgment(question) or intent != "clarify":
        return False
    return followup_allowed(history)


def guard_voice(text: str, voice: str, business_name: str) -> str:
    """Stop an assistant-voice reply from speaking as the owner."""
    if voice == "first_person":
        return text
    name = business_name.strip() or "They"
    cleaned = re.sub(r"\bI have\b", f"{name} has", text)
    cleaned = re.sub(
        r"\b[Mm]y (GitHub|LinkedIn|experience|profile|resume)\b",
        lambda match: f"{name}'s {match.group(1)}",
        cleaned,
    )
    return cleaned


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE.split(text.strip()) if part.strip()]


def _has_banned_phrase(sentence: str) -> bool:
    lowered = sentence.lower()
    return any(phrase in lowered for phrase in _BANNED)


def _fresh_ack(history: list[ChatTurn]) -> str:
    used = {turn.content.strip() for turn in history if turn.role == "assistant"}
    for line in _ACK_LINES:
        if line not in used:
            return line
    return "Okay."


def polish_reply(
    text: str,
    *,
    history: list[ChatTurn],
    question: str,
    intent: Intent,
    voice: str,
    business_name: str,
) -> str:
    """Drop filler and extra questions. Keep a short acknowledgement when that is the whole turn."""
    cleaned = " ".join(text.split()).strip()
    allow_question = questions_allowed(intent, history, question)
    kept: list[str] = []
    for sentence in _sentences(cleaned):
        if _has_banned_phrase(sentence) or "knowledge base" in sentence.lower():
            continue
        if not allow_question and _FOLLOWUP.match(sentence):
            continue
        kept.append(sentence)
    cleaned = " ".join(kept).strip()
    used = {turn.content.strip() for turn in history if turn.role == "assistant"}
    if is_acknowledgment(question) and (
        not cleaned
        or "?" in cleaned
        or any(phrase in cleaned.lower() for phrase in _BANNED)
        or cleaned in used
    ):
        cleaned = _fresh_ack(history)
    cleaned = guard_voice(cleaned, voice, business_name)
    return cleaned.strip()
