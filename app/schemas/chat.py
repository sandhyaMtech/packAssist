"""Chat API request/response schemas (Pydantic v2).

Structured JSON contract for POST /chat. Requests carry the user message and an
optional session id; responses return the assistant's answer plus a compact trace
of which tools the agent invoked, so clients can display the reasoning.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """A single turn from the client."""

    message: str = Field(min_length=1, description="The operator's question.")
    session_id: str | None = Field(
        default=None,
        description="Existing session id to continue a conversation; omit to start a new one.",
    )


class ToolCallInfo(BaseModel):
    """A tool the agent invoked while answering."""

    name: str
    args: dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    """Structured assistant reply."""

    session_id: str = Field(description="Session id to pass back on the next turn.")
    answer: str = Field(description="The assistant's final natural-language answer.")
    tool_calls: list[ToolCallInfo] = Field(
        default_factory=list,
        description="Tools the agent called this turn, in order.",
    )
    message_count: int = Field(description="Total messages retained in the session.")


class ErrorResponse(BaseModel):
    """Structured error body returned for any handled failure."""

    error: str = Field(description="Error type, e.g. 'MachineNotFoundError'.")
    detail: str = Field(description="Human-readable explanation.")
