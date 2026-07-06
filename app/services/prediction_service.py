"""Prediction service: predict a machine's failure risk.

Reads the machine's persisted sensors, augments them with the live-gateway
sensors, runs the trained RandomForest, and maps the probability to a risk level
and an actionable recommendation. The model is lazily loaded from its artifact on
first use (or injected directly in tests), so constructing the service never
requires the artifact to exist.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import get_logger
from app.ml.gateway import LiveSensorGateway
from app.ml.model import FailureModel
from app.repositories import MachineRepository
from app.schemas.prediction import FailureRiskDTO, RiskLevel
from app.services.exceptions import MachineNotFoundError, ModelNotTrainedError

logger = get_logger(__name__)

_RECOMMENDATIONS = {
    RiskLevel.HIGH: (
        "High risk: create a maintenance work order now and inspect the top "
        "contributing factors before the next shift."
    ),
    RiskLevel.MEDIUM: (
        "Elevated risk: schedule an inspection and monitor the top factors closely."
    ),
    RiskLevel.LOW: "Low risk: no action needed; continue routine monitoring.",
}


class PredictionService:
    """Application service backing the predict_failure_risk MCP tool."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        *,
        model_path: Path,
        gateway: LiveSensorGateway | None = None,
        medium_risk_threshold: float = 0.34,
        high_risk_threshold: float = 0.67,
        model: FailureModel | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._model_path = model_path
        self._gateway = gateway or LiveSensorGateway()
        self._medium = medium_risk_threshold
        self._high = high_risk_threshold
        self._model = model  # optional preloaded model (tests / warm start)

    def _get_model(self) -> FailureModel:
        if self._model is None:
            try:
                self._model = FailureModel.load(self._model_path)
            except FileNotFoundError as exc:
                raise ModelNotTrainedError() from exc
        return self._model

    def _risk_level(self, probability: float) -> RiskLevel:
        if probability >= self._high:
            return RiskLevel.HIGH
        if probability >= self._medium:
            return RiskLevel.MEDIUM
        return RiskLevel.LOW

    async def predict_failure_risk(self, machine_id: int) -> FailureRiskDTO:
        """Predict failure risk for one machine."""
        async with self._session_factory() as session:
            machine = await MachineRepository(session).get_by_id(machine_id)
            if machine is None:
                raise MachineNotFoundError(machine_id)
            machine_name = machine.machine_name
            readings = self._gateway.readings_for(machine)

        model = self._get_model()
        probability = model.predict_proba_from_readings(readings)
        level = self._risk_level(probability)
        top_factors = list(
            dict(
                sorted(
                    model.feature_importances.items(),
                    key=lambda kv: kv[1],
                    reverse=True,
                )
            )
        )[:3]

        logger.info(
            "ml.predicted",
            machine_id=machine_id,
            probability=round(probability, 4),
            risk_level=level.value,
        )
        return FailureRiskDTO(
            machine_id=machine_id,
            machine_name=machine_name,
            failure_probability=round(probability, 4),
            risk_level=level,
            top_factors=top_factors,
            recommendation=_RECOMMENDATIONS[level],
            model_accuracy=float(model.metrics.get("accuracy", 0.0)),
        )
