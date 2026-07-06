"""Application lifespan management.

FastAPI's `lifespan` context manager is the single place where long-lived
resources are opened on startup and closed on shutdown. Centralizing this here
(rather than using deprecated `@app.on_event` hooks) keeps `main.py` thin and
makes the resource lifecycle explicit and testable.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config.settings import get_settings
from app.core.logging import get_logger
from app.database.session import get_database

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Open resources on startup, guarantee cleanup on shutdown."""
    settings = get_settings()
    logger.info("app.startup", app_env=settings.app_env, version=app.version)

    database = get_database()
    database.connect()

    try:
        yield
    finally:
        await database.disconnect()
        logger.info("app.shutdown")
