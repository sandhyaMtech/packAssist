"""Fleet service: proactive fleet-wide failure-risk sweep.

Runs the predictive-maintenance model over every machine and returns them ranked
by failure probability, with summary counts per risk band. This is the
"proactive" counterpart to the on-demand ``predict_failure_risk`` tool: instead
of waiting to be asked about one machine, it continuously assesses the whole
plant so high-risk assets surface on their own.

It depends only on the database and the ML model — no LLM — so it is fast and
free to run on a schedule or on every dashboard refresh. Business logic lives
here; the API layer just serializes the result.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import get_logger
from app.repositories import MachineRepository
from app.schemas.fleet import FleetHealthDTO, FleetMachineRiskDTO
from app.schemas.prediction import RiskLevel
from app.services.prediction_service import PredictionService

logger = get_logger(__name__)


class FleetService:
    """Assess predicted failure risk across the entire machine fleet."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        prediction_service: PredictionService,
    ) -> None:
        self._session_factory = session_factory
        self._prediction = prediction_service

    async def fleet_health(self) -> FleetHealthDTO:
        """Return every machine ranked by failure probability, plus band counts.

        Raises ``ModelNotTrainedError`` (a DomainError) if the model artifact is
        missing, so the API returns a clean structured error.
        """
        async with self._session_factory() as session:
            machines = await MachineRepository(session).list_all()

        items: list[FleetMachineRiskDTO] = []
        counts = {RiskLevel.HIGH: 0, RiskLevel.MEDIUM: 0, RiskLevel.LOW: 0}

        for machine in machines:
            risk = await self._prediction.predict_failure_risk(machine.machine_id)
            counts[risk.risk_level] = counts.get(risk.risk_level, 0) + 1
            items.append(
                FleetMachineRiskDTO(
                    machine_id=machine.machine_id,
                    machine_name=machine.machine_name,
                    production_line=machine.production_line,
                    status=machine.status,
                    failure_probability=risk.failure_probability,
                    risk_level=risk.risk_level,
                    top_factors=risk.top_factors,
                )
            )

        items.sort(key=lambda m: m.failure_probability, reverse=True)

        logger.info(
            "fleet.assessed",
            total=len(items),
            high=counts[RiskLevel.HIGH],
            medium=counts[RiskLevel.MEDIUM],
        )
        return FleetHealthDTO(
            generated_at=datetime.now(timezone.utc),
            total=len(items),
            high=counts[RiskLevel.HIGH],
            medium=counts[RiskLevel.MEDIUM],
            low=counts[RiskLevel.LOW],
            machines=items,
        )
