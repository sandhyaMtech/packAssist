"""In-memory team chatroom.

A single shared room joined by every signed-in user (operator, engineer,
supervisor). Whoever opens the room posts a "joined" system notice, so newcomers
are announced to everyone. Messages are process-local and reset on restart — a
demo-grade implementation; a production build would persist to a store and push
updates over WebSockets instead of polling.
"""

from __future__ import annotations

from datetime import datetime, timezone
from itertools import count
from threading import Lock

from app.core.logging import get_logger
from app.schemas.chatroom import ChatroomMessage

logger = get_logger(__name__)


class ChatroomService:
    """Thread-safe, capped, in-memory message log for the shared team room."""

    def __init__(self, max_messages: int = 500) -> None:
        self._messages: list[ChatroomMessage] = []
        self._ids = count(1)
        self._lock = Lock()
        self._max = max_messages

    def post(self, author: str, role: str, text: str, *, system: bool = False) -> ChatroomMessage:
        """Append a message (or system notice) and return it."""
        with self._lock:
            message = ChatroomMessage(
                id=next(self._ids),
                author=author,
                role=role,
                text=text,
                system=system,
                created_at=datetime.now(timezone.utc),
            )
            self._messages.append(message)
            if len(self._messages) > self._max:
                self._messages = self._messages[-self._max :]
            return message

    def list(self, *, since: int = 0) -> list[ChatroomMessage]:
        """Return messages with id greater than ``since`` (0 = all)."""
        with self._lock:
            return [m for m in self._messages if m.id > since]
