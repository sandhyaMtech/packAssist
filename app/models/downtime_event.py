"""DowntimeEvent ORM model.

Captures a period during which a machine was not producing. `end_time` is nullable
to represent an *ongoing* outage. A check constraint guarantees that, when closed,
the event cannot end before it started — a common data-integrity bug this prevents.
Downtime is the raw material for OEE/availability metrics computed in later modules.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.machine import Machine


class DowntimeEvent(Base, TimestampMixin):
    """A downtime interval for a machine."""

    __tablename__ = "downtime_events"

    event_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    machine_id: Mapped[int] = mapped_column(
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    machine: Mapped[Machine] = relationship(back_populates="downtime_events")

    __table_args__ = (
        CheckConstraint(
            "end_time IS NULL OR end_time >= start_time",
            name="downtime_end_after_start",
        ),
        # Time-range scans per machine: "downtime for machine X this week".
        Index("ix_downtime_machine_start", "machine_id", "start_time"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<DowntimeEvent {self.event_id} m{self.machine_id} {self.reason!r}>"
