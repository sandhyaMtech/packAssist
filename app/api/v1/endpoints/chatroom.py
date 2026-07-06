"""Team chatroom endpoints.

GET  /chatroom/messages?since=<id>  -> new messages (polled by the UI)
POST /chatroom/messages             -> post a message or a system join notice

A single shared room for all roles. Read-only history + append; no auth (demo).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_chatroom_service
from app.schemas.chatroom import ChatroomMessage, PostMessageRequest
from app.services.chatroom_service import ChatroomService

router = APIRouter(tags=["chatroom"])


@router.get(
    "/chatroom/messages",
    response_model=list[ChatroomMessage],
    summary="List team-chat messages (optionally only newer than `since`)",
)
async def list_messages(
    since: int = 0,
    service: ChatroomService = Depends(get_chatroom_service),
) -> list[ChatroomMessage]:
    """Return messages with id greater than `since` (0 returns the whole log)."""
    return service.list(since=since)


@router.post(
    "/chatroom/messages",
    response_model=ChatroomMessage,
    summary="Post a message (or a system join notice) to the team chat",
)
async def post_message(
    body: PostMessageRequest,
    service: ChatroomService = Depends(get_chatroom_service),
) -> ChatroomMessage:
    """Append a message and return it."""
    return service.post(body.author, body.role, body.text, system=body.system)
