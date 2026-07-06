"""Pydantic v2 API schemas (request/response contracts)."""

from app.schemas.health import HealthResponse, ReadinessResponse

__all__ = ["HealthResponse", "ReadinessResponse"]
