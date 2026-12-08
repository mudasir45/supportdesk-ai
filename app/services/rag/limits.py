"""In-process sliding windows for chat. No extra dependency."""

from __future__ import annotations

import threading
import time
from collections import defaultdict

from fastapi import HTTPException, Request

from app.core.config import settings

_lock = threading.Lock()
_hits: dict[str, list[float]] = defaultdict(list)
_WINDOW_S = 60.0


def reset_rate_limits() -> None:
    with _lock:
        _hits.clear()


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first = forwarded.split(",", 1)[0].strip()
        if first:
            return first
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _allow(key: str, limit: int, now: float) -> bool:
    if limit <= 0:
        return True
    cutoff = now - _WINDOW_S
    stamps = [stamp for stamp in _hits[key] if stamp > cutoff]
    if len(stamps) >= limit:
        _hits[key] = stamps
        return False
    stamps.append(now)
    _hits[key] = stamps
    return True


def check_chat_rate_limits(ip: str, conversation_id: str | None) -> None:
    """Raise 429 when this IP or conversation is sending too fast."""
    now = time.monotonic()
    with _lock:
        if not _allow(f"ip:{ip}", settings.rate_limit_ip_per_minute, now):
            raise HTTPException(
                status_code=429,
                detail="You're sending messages too quickly. Please wait a moment.",
            )
        if conversation_id is not None:
            if not _allow(
                f"conv:{conversation_id}",
                settings.rate_limit_conversation_per_minute,
                now,
            ):
                raise HTTPException(
                    status_code=429,
                    detail="You're sending messages too quickly. Please wait a moment.",
                )


def check_message_length(question: str) -> str:
    text = question.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    limit = settings.max_message_length
    if len(text) > limit:
        raise HTTPException(
            status_code=400,
            detail=f"Please keep your message under {limit} characters.",
        )
    return text
