"""Prediction MCP tool DTO (Pydantic v2)."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    """Coarse risk banding derived from the failure probability."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class FailureRiskDTO(BaseModel):
    """Failure-risk prediction for one machine."""

    machine_id: int
    machine_name: str
    failure_probability: float = Field(description="P(failure) in [0, 1].")
    risk_level: RiskLevel
    top_factors: list[str] = Field(
        description="Most influential model features, highest importance first.",
    )
    recommendation: str = Field(description="Suggested next action for the operator.")
    model_accuracy: float = Field(description="Held-out accuracy of the loaded model.")
