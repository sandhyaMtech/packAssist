"""Health & readiness endpoints.

`/health`  -> liveness  : is the process running? (used by simple uptime checks)
`/health/ready` -> readiness : are all dependencies reachable? (used by
orchestrators to decide whether to route traffic to this instance)

These live at the application root (not under the versioned prefix) because
infrastructure probes should not be coupled to an API version.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status

from app.api.dependencies import get_health_service
from app.schemas.health import HealthResponse, ReadinessResponse, Status
from app.services.health_service import HealthService

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Liveness probe",
)
async def health(
    service: HealthService = Depends(get_health_service),
) -> HealthResponse:
    """Return `{"status": "healthy"}` when the process is up."""
    return service.liveness()


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
)
async def readiness(
    response: Response,
    service: HealthService = Depends(get_health_service),
) -> ReadinessResponse:
    """Report dependency health; return 503 if anything is down."""
    result = await service.readiness()
    if result.status is not Status.HEALTHY:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
