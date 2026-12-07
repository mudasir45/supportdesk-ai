"""One JSON log line per chat turn, taken from the trace."""

import json
import logging
from typing import Any

logger = logging.getLogger("app.chat")
if not logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def chat_event(
    trace: dict[str, Any],
    *,
    business_id: str,
    conversation_id: str,
    message_id: str,
    handoff_created: bool,
) -> dict[str, Any]:
    """Build the request log and write it. Chunk text is not included."""
    event: dict[str, Any] = {
        "event": "chat_turn",
        "business_id": business_id,
        "conversation_id": conversation_id,
        "message_id": message_id,
        "handoff_created": handoff_created,
        "intent": trace.get("intent"),
        "standalone_query": trace.get("standalone_query"),
        "chunks": trace.get("chunks") or [],
        "answerability": trace.get("answerability"),
        "mode": trace.get("mode"),
        "latency_ms": trace.get("latency_ms"),
        "models": trace.get("models"),
    }
    logger.info(json.dumps(event, default=str))
    return event
