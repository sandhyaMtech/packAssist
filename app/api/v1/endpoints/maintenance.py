"""Maintenance work-order endpoints (REST) — the approval workflow.

The three roles drive tickets through their lifecycle here:
  * operator   -> POST /maintenance/tickets             (raise a request; OPEN, unassigned)
  * supervisor -> GET  /maintenance/pending             (approval inbox: OPEN + unassigned)
                  POST /maintenance/tickets/{id}/assign  (approve + assign an engineer)
                  POST /maintenance/tickets/{id}/reject  (decline; closes the ticket)
  * engineer   -> GET  /maintenance/tickets?engineer=   (their assigned queue)
                  POST /maintenance/tickets/{id}/complete (mark the work done; closes it)

Every write goes through MaintenanceService (transactional). Domain errors are
converted to structured JSON by the app-level exception handler.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_maintenance_service
from app.schemas.chat import ErrorResponse
from app.schemas.maintenance import (
    AssignTicketRequest,
    RaiseTicketRequest,
    TicketActionDTO,
    TicketDTO,
)
from app.services import MaintenanceService

router = APIRouter(tags=["maintenance"])

_ERR = {404: {"model": ErrorResponse}, 400: {"model": ErrorResponse}}


@router.get(
    "/maintenance/tickets",
    response_model=list[TicketDTO],
    summary="List open work orders (optionally by engineer or machine)",
)
async def list_open_tickets(
    engineer: str | None = None,
    machine_id: int | None = None,
    service: MaintenanceService = Depends(get_maintenance_service),
) -> list[TicketDTO]:
    """Return open/in-progress tickets, optionally filtered by engineer/machine."""
    return await service.get_open_tickets(machine_id=machine_id, engineer=engineer)


@router.get(
    "/maintenance/pending",
    response_model=list[TicketDTO],
    summary="Supervisor approval inbox: open, unassigned requests",
)
async def list_pending_approvals(
    service: MaintenanceService = Depends(get_maintenance_service),
) -> list[TicketDTO]:
    """Return OPEN tickets not yet assigned to an engineer (awaiting approval)."""
    return await service.get_pending_approvals()


@router.post(
    "/maintenance/tickets",
    response_model=TicketActionDTO,
    summary="Raise a maintenance request (operator)",
    responses=_ERR,
)
async def raise_ticket(
    body: RaiseTicketRequest,
    service: MaintenanceService = Depends(get_maintenance_service),
) -> TicketActionDTO:
    """Create a new OPEN, unassigned work order for a machine."""
    return await service.create_work_order(body.machine_id, body.issue, body.severity)


@router.post(
    "/maintenance/tickets/{ticket_id}/assign",
    response_model=TicketActionDTO,
    summary="Approve + assign a ticket to an engineer (supervisor)",
    responses=_ERR,
)
async def assign_ticket(
    ticket_id: int,
    body: AssignTicketRequest,
    service: MaintenanceService = Depends(get_maintenance_service),
) -> TicketActionDTO:
    """Assign the ticket to an engineer (moves OPEN -> IN_PROGRESS)."""
    return await service.assign_engineer(ticket_id, body.engineer)


@router.post(
    "/maintenance/tickets/{ticket_id}/reject",
    response_model=TicketActionDTO,
    summary="Reject a request; closes the ticket (supervisor)",
    responses=_ERR,
)
async def reject_ticket(
    ticket_id: int,
    service: MaintenanceService = Depends(get_maintenance_service),
) -> TicketActionDTO:
    """Decline a request by closing the ticket."""
    return await service.close_ticket(ticket_id, resolution="Rejected by supervisor")


@router.post(
    "/maintenance/tickets/{ticket_id}/complete",
    response_model=TicketActionDTO,
    summary="Mark a work order complete; closes the ticket (engineer)",
    responses=_ERR,
)
async def complete_ticket(
    ticket_id: int,
    service: MaintenanceService = Depends(get_maintenance_service),
) -> TicketActionDTO:
    """Engineer marks the assigned work done, which closes the ticket."""
    return await service.close_ticket(ticket_id, resolution="Completed by engineer")
