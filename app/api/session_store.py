"""In-memory conversation session store.

Maps a session id to its running list of chat messages so POST /chat can support
multi-turn conversation history. This implementation is process-local and is
intended for a single-instance deployment or development; for horizontal scaling
swap it for a shared store (Redis, or a LangGraph checkpointer backed by
Postgres) behind the same tiny interface.
"""

from __future__ import annotations

import uuid

from langchain_core.messages import BaseMessage


class SessionStore:
    """Thread-of-conversation storage keyed by session id."""

    def __init__(self) -> None:
        self._sessions: dict[str, list[BaseMessage]] = {}

    @staticmethod
    def new_session_id() -> str:
        """Generate a fresh, URL-safe session id."""
        return uuid.uuid4().hex

    def get(self, session_id: str) -> list[BaseMessage]:
        """Return the message history for a session (empty if unknown)."""
        return list(self._sessions.get(session_id, []))

    def set(self, session_id: str, messages: list[BaseMessage]) -> None:
        """Replace the stored history for a session."""
        self._sessions[session_id] = list(messages)

    def exists(self, session_id: str) -> bool:
        return session_id in self._sessions
