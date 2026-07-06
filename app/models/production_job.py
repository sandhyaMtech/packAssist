"""ProductionJob ORM model.

A unit of work scheduled on a machine. `assigned_machine` is a FK to
`machines.machine_id`; jobs are deleted with their machine (cascade) to keep the
schema referentially clean in this teaching/portfolio dataset.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import JobPriority, JobStatus
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.machine import Machine


class ProductionJob(Base, TimestampMixin):
    """A production order assigned to a machine."""

    __tablename__ = "production_jobs"

    job_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    priority: Mapped[JobPriority] = mapped_column(
        enum_column(JobPriority, "job_priority"),
        nullable=False,
        default=JobPriority.MEDIUM,
    )
    assigned_machine: Mapped[int] = mapped_column(
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[JobStatus] = mapped_column(
        enum_column(JobStatus, "job_status"),
        nullable=False,
        default=JobStatus.PENDING,
    )

    machine: Mapped[Machine] = relationship(back_populates="jobs")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        # Backlog queries: "pending/high-priority jobs due soonest".
        Index("ix_jobs_status_due", "status", "due_date"),
        Index("ix_jobs_priority", "priority"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<ProductionJob {self.job_id} {self.product} x{self.quantity}>"
