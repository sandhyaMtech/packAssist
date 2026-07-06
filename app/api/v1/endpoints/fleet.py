"""Fleet endpoints: proactive fleet-wide failure-risk sweep.

GET /fleet/health -> every machine ranked by predicted failure risk, with
summary counts per band. Pure DB + ML (no LLM), so it is cheap enough for the
dashboard to poll. Domain errors (e.g. model not trained) are converted to the
structured JSON body by the app-level exception handler.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_fleet_service
from app.schemas.chat import ErrorResponse
from app.schemas.fleet import FleetHealthDTO
from app.services import FleetService

router = APIRouter(tags=["fleet"])


@router.get(
    "/fleet/health",
    response_model=FleetHealthDTO,
    summary="Fleet-wide predicted failure risk (ranked)",
    responses={400: {"model": ErrorResponse}},
)
async def fleet_health(
    service: FleetService = Depends(get_fleet_service),
) -> FleetHealthDTO:
    """Return all machines ranked by predicted failure probability."""
    return await service.fleet_health()
