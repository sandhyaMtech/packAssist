"""Health service: domain logic for liveness and readiness.

This sits between the API layer and the infrastructure layer (Database). The API
routes stay thin — they call the service and serialize its result. The service
depends only on the `Database` abstraction, honoring the Dependency Inversion
Principle: the web layer never talks to SQLAlchemy or Qdrant directly.
"""

from __future__ import annotations

from app.database.session import Database
from app.schemas.health import (
    DependencyStatus,
    HealthResponse,
    ReadinessResponse,
    Status,
)


class HealthService:
    """Compute liveness and readiness results."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def liveness(self) -> HealthResponse:
        """Process-level liveness. Always healthy if this code runs."""
        return HealthResponse(status=Status.HEALTHY)

    async def readiness(self) -> ReadinessResponse:
        """Probe every external dependency and aggregate an overall status."""
        postgres_ok = await self._database.ping_postgres()
        qdrant_ok = await self._database.ping_qdrant()

        overall = Status.HEALTHY if (postgres_ok and qdrant_ok) else Status.UNHEALTHY

        return ReadinessResponse(
            status=overall,
            postgres=DependencyStatus.UP if postgres_ok else DependencyStatus.DOWN,
            qdrant=DependencyStatus.UP if qdrant_ok else DependencyStatus.DOWN,
        )
