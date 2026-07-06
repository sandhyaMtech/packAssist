"""Chat endpoints: expose the LangGraph agent over HTTP.

POST /chat         -> structured JSON (ChatResponse) with the answer + tool trace.
POST /chat/stream  -> Server-Sent Events streaming the agent's steps as they run.

Both accept an optional ``session_id`` to continue a conversation; the server
returns the id to reuse on the next turn. Domain errors are converted to
structured JSON by the app-level exception handler (see app/main.py).
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.dependencies import get_chat_service
from app.core.logging import get_logger
from app.schemas.chat import ChatRequest, ChatResponse, ErrorResponse
from app.services import ChatService, DomainError

logger = get_logger(__name__)

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask the PackAssist agent (request/response)",
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
)
async def chat(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    """Run one conversational turn and return the structured answer."""
    return await service.chat(request.message, request.session_id)


@router.post(
    "/chat/stream",
    summary="Ask the PackAssist agent (streaming, Server-Sent Events)",
)
async def chat_stream(
    request: ChatRequest,
    service: ChatService = Depends(get_chat_service),
) -> StreamingResponse:
    """Stream the agent's steps (tool calls, tool results, final answer) as SSE.

    Each event is a JSON object on a ``data:`` line; the stream ends with
    ``data: [DONE]``.
    """

    async def event_source() -> AsyncIterator[str]:
        try:
            async for event in service.stream_chat(request.message, request.session_id):
                yield f"data: {json.dumps(event)}\n\n"
        except DomainError as exc:  # surfaced mid-stream (status already sent)
            logger.warning("chat.stream_error", error=str(exc))
            payload = {"type": "error", "error": type(exc).__name__, "detail": str(exc)}
            yield f"data: {json.dumps(payload)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
