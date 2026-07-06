"""Machine service: application logic for the Machine Data MCP tools.

The service is the ONLY layer that opens transactions. It composes repositories,
applies business rules (health-alert thresholds, marking a machine down when
downtime is logged) and maps ORM rows into the DTO contract. It has no knowledge
of MCP or HTTP, so it is reusable across transports and easy to unit-test.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.logging import get_logger
from app.models import (
    DowntimeEvent,
    JobStatus,
    MachineStatus,
    ProductionLine,
)
from app.repositories import (
    DowntimeRepository,
    JobRepository,
    MachineRepository,
)
from app.schemas.machine import (
    DowntimeLogDTO,
    JobDTO,
    JobQueueDTO,
    MachineMetricsDTO,
    MachineStatusDTO,
    RunningMachineDTO,
)
from app.services.exceptions import MachineNotFoundError

logger = get_logger(__name__)

# ---- health-alert thresholds (business rules) ------------------------------
TEMPERATURE_ALERT_C = 85.0
VIBRATION_ALERT_MM_S = 6.0
RPM_ALERT = 2800

# Statuses that constitute the active queue for a line.
ACTIVE_JOB_STATUSES = (JobStatus.PENDING, JobStatus.IN_PROGRESS)


class MachineService:
    """Application service backing the Machine Data MCP server."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    # ---- reads -------------------------------------------------------------
    async def get_machine_status(self, machine_id: int) -> MachineStatusDTO:
        """Return a machine's high-level status. Raises if it does not exist."""
        async with self._session_factory() as session:
            machine = await MachineRepository(session).get_by_id(machine_id)
            if machine is None:
                raise MachineNotFoundError(machine_id)
            return MachineStatusDTO.model_validate(machine)

    async def get_machine_metrics(self, machine_id: int) -> MachineMetricsDTO:
        """Return sensor telemetry plus derived threshold alerts."""
        async with self._session_factory() as session:
            machine = await MachineRepository(session).get_by_id(machine_id)
            if machine is None:
                raise MachineNotFoundError(machine_id)
            dto = MachineMetricsDTO.model_validate(machine)
            dto.alerts = self._compute_alerts(
                temperature=machine.temperature,
                vibration=machine.vibration,
                rpm=machine.rpm,
            )
            return dto

    async def get_all_running_machines(self) -> list[RunningMachineDTO]:
        """Return every machine currently in the RUNNING state."""
        async with self._session_factory() as session:
            machines = await MachineRepository(session).list_by_status(
                MachineStatus.RUNNING
            )
            return [RunningMachineDTO.model_validate(m) for m in machines]

    async def get_job_queue(self, line: ProductionLine) -> JobQueueDTO:
        """Return the active (pending/in-progress) job queue for a line."""
        async with self._session_factory() as session:
            jobs = await JobRepository(session).queue_for_line(
                line, ACTIVE_JOB_STATUSES
            )
            job_dtos = [JobDTO.model_validate(j) for j in jobs]
            return JobQueueDTO(line=line, count=len(job_dtos), jobs=job_dtos)

    # ---- writes ------------------------------------------------------------
    async def log_downtime(self, machine_id: int, reason: str) -> DowntimeLogDTO:
        """Open a downtime event for a machine and mark it DOWN.

        This is a single transaction: the event is inserted and the machine's
        status is flipped to ``down`` together, so the system never reports a
        machine as running while an open downtime event exists.
        """
        async with self._session_factory() as session:
            machine = await MachineRepository(session).get_by_id(machine_id)
            if machine is None:
                raise MachineNotFoundError(machine_id)

            event = DowntimeEvent(
                machine_id=machine_id,
                reason=reason,
                start_time=datetime.now(timezone.utc),
                end_time=None,
            )
            event = await DowntimeRepository(session).add(event)
            machine.status = MachineStatus.DOWN
            await session.commit()

            logger.info(
                "downtime.logged",
                machine_id=machine_id,
                event_id=event.event_id,
                reason=reason,
            )
            return DowntimeLogDTO(
                event_id=event.event_id,
                machine_id=machine_id,
                reason=reason,
                start_time=event.start_time,
                machine_status=MachineStatus.DOWN,
                message=(
                    f"Downtime event {event.event_id} opened for machine "
                    f"{machine_id}; status set to 'down'."
                ),
            )

    # ---- business rules ----------------------------------------------------
    @staticmethod
    def _compute_alerts(*, temperature: float, vibration: float, rpm: int) -> list[str]:
        """Return human-readable alerts for any sensor threshold breach."""
        alerts: list[str] = []
        if temperature > TEMPERATURE_ALERT_C:
            alerts.append(f"High temperature: {temperature}°C > {TEMPERATURE_ALERT_C}°C")
        if vibration > VIBRATION_ALERT_MM_S:
            alerts.append(f"High vibration: {vibration} mm/s > {VIBRATION_ALERT_MM_S} mm/s")
        if rpm > RPM_ALERT:
            alerts.append(f"RPM near maximum: {rpm} > {RPM_ALERT}")
        return alerts
