"""Health/readiness response schemas.

Separating the API contract (schemas) from the domain logic (services) is a
Clean Architecture boundary: the transport layer depends on these Pydantic
models, never on internal service types.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Status(str, Enum):
    """Coarse-grained service status."""

    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"


class DependencyStatus(str, Enum):
    """Per-dependency readiness state."""

    UP = "up"
    DOWN = "down"


class HealthResponse(BaseModel):
    """Liveness response. Answers: 'is the process up?'"""

    status: Status = Field(default=Status.HEALTHY, examples=["healthy"])


class ReadinessResponse(BaseModel):
    """Readiness response. Answers: 'can the process serve traffic?'

    Reports the app status plus the state of each external dependency so
    orchestrators (Kubernetes, Docker healthchecks) can gate traffic correctly.
    """

    status: Status = Field(examples=["healthy"])
    postgres: DependencyStatus = Field(examples=["up"])
    qdrant: DependencyStatus = Field(examples=["up"])
