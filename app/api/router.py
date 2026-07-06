"""Top-level API router aggregation.

`api_router` collects every sub-router so `main.py` includes a single object.
Health probes are mounted at root (version-independent); the chat API is mounted
at root as POST /chat and /chat/stream.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import chat, chatroom, fleet, health, maintenance

api_router = APIRouter()

# Infrastructure probes at root (version-independent).
api_router.include_router(health.router)

# Agent chat API (Module 7).
api_router.include_router(chat.router)

# Fleet health sweep (proactive predicted-risk overview).
api_router.include_router(fleet.router)

# Maintenance work-order approval workflow.
api_router.include_router(maintenance.router)

# Team chatroom (operator / engineer / supervisor).
api_router.include_router(chatroom.router)
