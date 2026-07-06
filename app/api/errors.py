"""Centralized exception handlers that return the structured ErrorResponse JSON.

Domain errors from the service layer are mapped to appropriate HTTP status codes
so clients always receive a consistent ``{error, detail}`` body instead of an
opaque 500. Registered once on the app in the factory.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.logging import get_logger
from app.schemas.chat import ErrorResponse
from app.services import (
    DomainError,
    MachineNotFoundError,
    TicketNotFoundError,
)

logger = get_logger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach structured-JSON exception handlers to the app."""

    @app.exception_handler(DomainError)
    async def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
        status_code = (
            404 if isinstance(exc, (MachineNotFoundError, TicketNotFoundError)) else 400
        )
        logger.warning("api.domain_error", error=type(exc).__name__, detail=str(exc))
        body = ErrorResponse(error=type(exc).__name__, detail=str(exc))
        return JSONResponse(status_code=status_code, content=body.model_dump())
