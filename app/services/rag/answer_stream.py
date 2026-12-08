"""Pull the customer-facing answer out of a streaming structured response.

The model emits one JSON object. `answerability` decides whether that answer
is safe to show. Text is released only for a full or partial answer, so a
"none" result never flashes on screen before the handoff line replaces it.
"""

_ANSWERABILITY = frozenset({"full", "partial", "none"})
_WHITESPACE = " \n\r\t"


class GroundedDeltaParser:
    def __init__(self) -> None:
        self._raw = ""
        self._scan = 0
        self._escape = False
        self._key: list[str] | None = None
        self._pending_key: str | None = None
        self._reading: str | None = None
        self._unicode: str | None = None
        self._answerability: str | None = None
        self._answer: list[str] = []
        self._answer_closed = False
        self._released = 0

    @property
    def emitted(self) -> int:
        return self._released

    def push(self, chunk: str) -> str:
        if not chunk:
            return ""
        self._raw += chunk
        self._consume()
        return self._release()

    def _consume(self) -> None:
        raw = self._raw
        while self._scan < len(raw):
            char = raw[self._scan]
            if self._unicode is not None:
                self._unicode += char
                self._scan += 1
                if len(self._unicode) == 4:
                    self._append(chr(int(self._unicode, 16)))
                    self._unicode = None
                    self._escape = False
                continue
            if self._reading is not None:
                if self._escape:
                    if char == "u":
                        self._unicode = ""
                        self._scan += 1
                        continue
                    self._append(
                        {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}.get(char, char)
                    )
                    self._escape = False
                    self._scan += 1
                    continue
                if char == "\\":
                    self._escape = True
                    self._scan += 1
                    continue
                if char == '"':
                    self._close_string()
                    self._scan += 1
                    continue
                self._append(char)
                self._scan += 1
                continue
            if self._key is not None:
                if char == '"':
                    self._pending_key = "".join(self._key)
                    self._key = None
                else:
                    self._key.append(char)
                self._scan += 1
                continue
            if self._pending_key is not None:
                if char in _WHITESPACE:
                    self._scan += 1
                    continue
                if char == ":":
                    self._pending_key = f":{self._pending_key}"
                    self._scan += 1
                    continue
                if char == '"' and self._pending_key.startswith(":"):
                    self._reading = self._pending_key[1:]
                    self._pending_key = None
                    self._scan += 1
                    continue
                self._pending_key = None
            if char == '"':
                self._key = []
            self._scan += 1

    def _append(self, char: str) -> None:
        if self._reading == "answer" and not self._answer_closed:
            self._answer.append(char)
        elif self._reading == "answerability":
            self._answerability = (self._answerability or "") + char

    def _close_string(self) -> None:
        if self._reading == "answer":
            self._answer_closed = True
        elif self._reading == "answerability" and self._answerability not in _ANSWERABILITY:
            self._answerability = None
        self._reading = None

    def _release(self) -> str:
        if self._answerability not in ("full", "partial"):
            return ""
        text = "".join(self._answer)
        fresh = text[self._released :]
        self._released = len(text)
        return fresh
