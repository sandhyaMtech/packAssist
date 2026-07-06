"""Controlled vocabularies (enums) shared across the domain model.

Using database-backed enums (rather than free-text strings) enforces integrity at
the storage layer and gives future MCP tools a stable, discoverable set of values
to filter on (e.g. "list machines where status = 'down'"). Every enum inherits
from `str` so values serialize cleanly to JSON in API/MCP responses.

`ProductionLine` is modelled as a shared enum used by BOTH machines and operators.
This deliberately keeps a single controlled vocabulary for lines without adding a
separate lookup table in Module 1; if lines gain their own attributes later, this
enum is the natural seam to promote into a `production_lines` table.
"""

from __future__ import annotations

from enum import Enum


class ProductionLine(str, Enum):
    """Physical production lines on the shop floor."""

    LINE_A = "Line-A"
    LINE_B = "Line-B"
    LINE_C = "Line-C"
    LINE_D = "Line-D"
    LINE_E = "Line-E"


class MachineStatus(str, Enum):
    """Operational state of a machine."""

    RUNNING = "running"
    IDLE = "idle"
    MAINTENANCE = "maintenance"
    DOWN = "down"


class JobStatus(str, Enum):
    """Lifecycle state of a production job."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class JobPriority(str, Enum):
    """Scheduling priority of a production job."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Severity(str, Enum):
    """Severity of a maintenance issue."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TicketStatus(str, Enum):
    """Lifecycle state of a maintenance ticket."""

    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"


class Shift(str, Enum):
    """Operator work shift."""

    MORNING = "morning"
    AFTERNOON = "afternoon"
    NIGHT = "night"
