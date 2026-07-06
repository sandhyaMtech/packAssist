"""Fleet-health DTOs (Pydantic v2).

Response contract for the fleet-wide predicted-failure-risk sweep. Built from
the ML model + database only (no LLM), so it is cheap to compute on a schedule
or on demand.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.models import MachineStatus, ProductionLine
from app.schemas.prediction import RiskLevel


class FleetMachineRiskDTO(BaseModel):
    """One machine's identity + current predicted failure risk."""

    machine_id: int
    machine_name: str
    production_line: ProductionLine
    status: MachineStatus
    failure_probability: float = Field(description="P(failure) in [0, 1].")
    risk_level: RiskLevel
    top_factors: list[str] = Field(default_factory=list)


class FleetHealthDTO(BaseModel):
    """Fleet-wide risk snapshot: summary counts + machines ranked by risk."""

    generated_at: datetime
    total: int
    high: int
    medium: int
    low: int
    machines: list[FleetMachineRiskDTO] = Field(
        description="All machines, ordered by failure probability (highest first).",
    )
