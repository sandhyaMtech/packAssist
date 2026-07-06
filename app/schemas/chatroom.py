"""Team chatroom DTOs (Pydantic v2).

A shared room where operators, engineers and supervisors talk. Messages carry
the author's name + role so the UI can attribute and colour them.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ChatroomMessage(BaseModel):
    """A single message in the shared team chatroom."""

    id: int
    author: str
    role: str
    text: str
    system: bool = False
    created_at: datetime


class PostMessageRequest(BaseModel):
    """Body for posting a message (or a system join notice)."""

    author: str = Field(min_length=1, max_length=120)
    role: str = Field(default="operator", max_length=32)
    text: str = Field(min_length=1, max_length=2000)
    system: bool = Field(default=False)
