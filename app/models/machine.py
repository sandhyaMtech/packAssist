"""Machine ORM model — the central entity of the factory schema.

A machine is the aggregate root that production jobs, maintenance tickets and
downtime events all reference. Sensor columns (temperature, vibration, rpm) are
the raw signals a future predictive-maintenance model and MCP tools will read.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    Float,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import MachineStatus, ProductionLine
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.downtime_event import DowntimeEvent
    from app.models.maintenance_ticket import MaintenanceTicket
    from app.models.production_job import ProductionJob


class Machine(Base, TimestampMixin):
    """A packaging machine on a production line."""

    __tablename__ = "machines"

    machine_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    machine_name: Mapped[str] = mapped_column(String(100), nullable=False)
    production_line: Mapped[ProductionLine] = mapped_column(
        enum_column(ProductionLine, "production_line"),
        nullable=False,
    )
    status: Mapped[MachineStatus] = mapped_column(
        enum_column(MachineStatus, "machine_status"),
        nullable=False,
        default=MachineStatus.IDLE,
    )
    operating_hours: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    temperature: Mapped[float] = mapped_column(Float, nullable=False)  # Celsius
    vibration: Mapped[float] = mapped_column(Float, nullable=False)  # mm/s RMS
    rpm: Mapped[int] = mapped_column(Integer, nullable=False)
    last_service_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # ---- relationships (one machine -> many ...) ----
    jobs: Mapped[list[ProductionJob]] = relationship(
        back_populates="machine",
        cascade="all, delete-orphan",
    )
    tickets: Mapped[list[MaintenanceTicket]] = relationship(
        back_populates="machine",
        cascade="all, delete-orphan",
    )
    downtime_events: Mapped[list[DowntimeEvent]] = relationship(
        back_populates="machine",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("operating_hours >= 0", name="operating_hours_non_negative"),
        CheckConstraint("rpm >= 0", name="rpm_non_negative"),
        CheckConstraint(
            "temperature >= -50 AND temperature <= 300",
            name="temperature_realistic_range",
        ),
        CheckConstraint("vibration >= 0", name="vibration_non_negative"),
        # Composite index: the most common MCP query is "machines on line X in
        # status Y" (e.g. what's down on Line-A right now).
        Index("ix_machines_line_status", "production_line", "status"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Machine {self.machine_id} {self.machine_name} [{self.status}]>"
