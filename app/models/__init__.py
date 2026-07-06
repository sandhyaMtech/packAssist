"""ORM models package.

Every concrete model is imported here so a single Base.metadata sees all tables
(required for Alembic autogenerate and create_all), and callers can import models
directly from this package. Models must be imported before the metadata is used.
"""

from app.models.base import Base, TimestampMixin
from app.models.downtime_event import DowntimeEvent
from app.models.enums import (
    JobPriority,
    JobStatus,
    MachineStatus,
    ProductionLine,
    Severity,
    Shift,
    TicketStatus,
)
from app.models.machine import Machine
from app.models.maintenance_ticket import MaintenanceTicket
from app.models.operator import Operator
from app.models.production_job import ProductionJob

__all__ = [
    "Base",
    "TimestampMixin",
    "Machine",
    "Operator",
    "ProductionJob",
    "MaintenanceTicket",
    "DowntimeEvent",
    "MachineStatus",
    "ProductionLine",
    "JobStatus",
    "JobPriority",
    "Severity",
    "TicketStatus",
    "Shift",
]
