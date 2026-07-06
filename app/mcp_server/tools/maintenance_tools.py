"""Maintenance MCP tools (protocol adapter layer).

Thin boundary between MCP and ``MaintenanceService``. Every tool here is a WRITE
or a query in service of writes: creating and evolving work orders. Domain errors
(machine/ticket not found) are converted to MCP ``ToolError`` results. All
transactional logic lives in the service, not here.
"""

from __future__ import annotations

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from app.mcp_server.context import MaintenanceContext
from app.models import Severity, TicketStatus
from app.schemas.maintenance import TicketActionDTO, TicketDTO
from app.services import MaintenanceService
from app.services.exceptions import DomainError


def _service(ctx: Context) -> MaintenanceService:
    """Extract the shared MaintenanceService from the lifespan context."""
    maintenance_ctx: MaintenanceContext = ctx.request_context.lifespan_context
    return maintenance_ctx.maintenance_service


def register_maintenance_tools(mcp: FastMCP) -> None:
    """Register all Maintenance tools on the given FastMCP server."""

    @mcp.tool()
    async def create_work_order(
        machine_id: int,
        issue: str,
        ctx: Context,
        severity: Severity = Severity.MEDIUM,
    ) -> TicketActionDTO:
        """Create a new maintenance work order (ticket) for a machine.

        Provide the ``machine_id`` and a short ``issue`` description; ``severity``
        defaults to medium. The ticket is created in the OPEN state. This is a
        WRITE operation. Fails if the machine does not exist.
        """
        try:
            return await _service(ctx).create_work_order(machine_id, issue, severity)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool()
    async def update_ticket(
        ticket_id: int,
        ctx: Context,
        issue: str | None = None,
        severity: Severity | None = None,
        status: TicketStatus | None = None,
    ) -> TicketActionDTO:
        """Update fields on an existing ticket (issue, severity and/or status).

        Only the provided fields change; omit a field to leave it unchanged.
        Use this to re-triage a ticket. This is a WRITE operation.
        """
        try:
            return await _service(ctx).update_ticket(
                ticket_id, issue=issue, severity=severity, status=status
            )
        except DomainError as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool()
    async def get_open_tickets(
        ctx: Context, machine_id: int | None = None
    ) -> list[TicketDTO]:
        """List open work orders (status open or in-progress).

        Optionally pass ``machine_id`` to scope the list to one machine. Results
        are ordered most-recent first. Read-only.
        """
        return await _service(ctx).get_open_tickets(machine_id=machine_id)

    @mcp.tool()
    async def close_ticket(
        ticket_id: int, ctx: Context, resolution: str | None = None
    ) -> TicketActionDTO:
        """Close a ticket, setting its status to CLOSED.

        Optionally record a free-text ``resolution`` note in the confirmation.
        This is a WRITE operation. Fails if the ticket does not exist.
        """
        try:
            return await _service(ctx).close_ticket(ticket_id, resolution=resolution)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool()
    async def assign_engineer(
        ticket_id: int, engineer: str, ctx: Context
    ) -> TicketActionDTO:
        """Assign a maintenance engineer (by name) to a ticket.

        If the ticket is still OPEN, assigning an engineer moves it to
        IN_PROGRESS. This is a WRITE operation. Fails if the ticket does not
        exist.
        """
        try:
            return await _service(ctx).assign_engineer(ticket_id, engineer)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc
