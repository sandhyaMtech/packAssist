"""MaintenanceTicket ORM model.

Records a reported issue against a machine (a maintenance work order). ``created_at``
is provided explicitly by the schema requirements and defaults to the server clock.
The ``TimestampMixin`` also adds an ``updated_at`` audit column so ticket state
changes are traceable.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import Severity, TicketStatus
from app.models.types import enum_column

if TYPE_CHECKING:
    from app.models.machine import Machine


class MaintenanceTicket(Base, TimestampMixin):
    """A maintenance issue raised against a machine."""

    __tablename__ = "maintenance_tickets"

    ticket_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    machine_id: Mapped[int] = mapped_column(
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    issue: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[Severity] = mapped_column(
        enum_column(Severity, "ticket_severity"),
        nullable=False,
        default=Severity.MEDIUM,
    )
    status: Mapped[TicketStatus] = mapped_column(
        enum_column(TicketStatus, "ticket_status"),
        nullable=False,
        default=TicketStatus.OPEN,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    # Added in Module 4: the maintenance engineer assigned to this work order.
    # Nullable because a ticket may be unassigned when first raised. Kept as a
    # name string (not an FK) since maintenance engineers are not modelled as a
    # table yet; promoting this to an ``engineers`` FK is a future migration.
    assigned_engineer: Mapped[str | None] = mapped_column(String(120), nullable=True)

    machine: Mapped[Machine] = relationship(back_populates="tickets")

    __table_args__ = (
        # "open critical tickets" is the canonical MCP query for this table.
        Index("ix_tickets_status_severity", "status", "severity"),
        # "tickets assigned to engineer X" (maintenance workload queries).
        Index("ix_tickets_assigned_engineer", "assigned_engineer"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<MaintenanceTicket {self.ticket_id} m{self.machine_id} [{self.severity}]>"
