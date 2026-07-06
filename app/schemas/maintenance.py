"""Maintenance MCP tool DTOs (Pydantic v2).

``TicketDTO`` is the response contract for every maintenance tool. Like the other
DTOs it is decoupled from the ORM model and maps via ``from_attributes``. Enum
fields serialize to their string values for clean, LLM-friendly output.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import Severity, TicketStatus


class TicketDTO(BaseModel):
    """A maintenance ticket / work order."""

    model_config = ConfigDict(from_attributes=True)

    ticket_id: int
    machine_id: int
    issue: str
    severity: Severity
    status: TicketStatus
    assigned_engineer: str | None = None
    created_at: datetime
    updated_at: datetime


class TicketActionDTO(BaseModel):
    """Result of a state-changing maintenance action: the ticket plus a message."""

    ticket: TicketDTO
    message: str


class RaiseTicketRequest(BaseModel):
    """Body for an operator raising a maintenance request (work order)."""

    machine_id: int = Field(ge=1, description="Machine the issue is on.")
    issue: str = Field(min_length=1, max_length=255, description="What's wrong.")
    severity: Severity = Field(default=Severity.MEDIUM)


class AssignTicketRequest(BaseModel):
    """Body for a supervisor approving + assigning a ticket to an engineer."""

    engineer: str = Field(min_length=1, max_length=120, description="Engineer name.")
