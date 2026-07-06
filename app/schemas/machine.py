"""MCP tool response DTOs (Pydantic v2).

These are the CONTRACT returned by the MCP tools. They are deliberately separate
from the ORM models: tools should expose a stable, serializable, LLM-friendly
shape, not leak ORM internals or lazy-loaded relationships. ``from_attributes``
lets the service build them straight from ORM rows with ``model_validate``.

Enum-typed fields serialize to their string *values* (e.g. "running", "Line-A"),
which is exactly what an LLM/LangGraph agent consumes.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import (
    JobPriority,
    JobStatus,
    MachineStatus,
    ProductionLine,
)


class MachineStatusDTO(BaseModel):
    """High-level operational snapshot of one machine."""

    model_config = ConfigDict(from_attributes=True)

    machine_id: int
    machine_name: str
    production_line: ProductionLine
    status: MachineStatus
    operating_hours: float
    last_service_date: date | None = None


class MachineMetricsDTO(BaseModel):
    """Sensor telemetry for one machine, plus derived health alerts."""

    model_config = ConfigDict(from_attributes=True)

    machine_id: int
    machine_name: str
    status: MachineStatus
    temperature: float = Field(description="Degrees Celsius")
    vibration: float = Field(description="mm/s RMS")
    rpm: int
    operating_hours: float
    alerts: list[str] = Field(
        default_factory=list,
        description="Human-readable threshold breaches, empty if nominal.",
    )


class JobDTO(BaseModel):
    """A single production job in a queue."""

    model_config = ConfigDict(from_attributes=True)

    job_id: int
    product: str
    quantity: int
    priority: JobPriority
    status: JobStatus
    due_date: date
    assigned_machine: int


class JobQueueDTO(BaseModel):
    """The ordered job queue for a production line."""

    line: ProductionLine
    count: int
    jobs: list[JobDTO]


class RunningMachineDTO(BaseModel):
    """Compact view of a currently-running machine."""

    model_config = ConfigDict(from_attributes=True)

    machine_id: int
    machine_name: str
    production_line: ProductionLine
    temperature: float
    vibration: float
    rpm: int


class DowntimeLogDTO(BaseModel):
    """Result of logging a downtime event."""

    event_id: int
    machine_id: int
    reason: str
    start_time: datetime
    machine_status: MachineStatus
    message: str
