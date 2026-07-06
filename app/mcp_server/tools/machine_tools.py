"""Machine Data MCP tools (protocol adapter layer).

These functions are the thin boundary between the MCP protocol and the
application service. Responsibilities kept here (and ONLY here):
  * declare the tool signature/description the LLM sees,
  * resolve the service from the lifespan context,
  * translate domain errors into MCP ``ToolError`` results.

All real work is delegated to ``MachineService``. Docstrings are written for an
LLM audience because MCP surfaces them as the tool description used for planning.
"""

from __future__ import annotations

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from app.mcp_server.context import ServerContext
from app.models import ProductionLine
from app.schemas.machine import (
    DowntimeLogDTO,
    JobQueueDTO,
    MachineMetricsDTO,
    MachineStatusDTO,
    RunningMachineDTO,
)
from app.services import MachineService
from app.services.exceptions import DomainError


def _service(ctx: Context) -> MachineService:
    """Extract the shared MachineService from the lifespan context."""
    server_ctx: ServerContext = ctx.request_context.lifespan_context
    return server_ctx.machine_service


def register_machine_tools(mcp: FastMCP) -> None:
    """Register all Machine Data tools on the given FastMCP server."""

    @mcp.tool()
    async def get_machine_status(machine_id: int, ctx: Context) -> MachineStatusDTO:
        """Get the current operational status of a single machine.

        Returns the machine's name, production line, status
        (running/idle/maintenance/down), cumulative operating hours and last
        service date. Use this to answer "is machine N up?" style questions.
        """
        try:
            return await _service(ctx).get_machine_status(machine_id)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool()
    async def get_machine_metrics(machine_id: int, ctx: Context) -> MachineMetricsDTO:
        """Get live sensor telemetry for a machine (temperature, vibration, rpm).

        Also returns ``alerts``: a list of human-readable threshold breaches
        (e.g. high temperature). An empty ``alerts`` list means all readings are
        nominal. Use this for diagnostics and predictive-maintenance questions.
        """
        try:
            return await _service(ctx).get_machine_metrics(machine_id)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc

    @mcp.tool()
    async def get_all_running_machines(ctx: Context) -> list[RunningMachineDTO]:
        """List every machine currently in the RUNNING state.

        Returns a compact record per machine (id, name, line, and key sensor
        readings). Use this to get a shop-floor overview of active equipment.
        """
        return await _service(ctx).get_all_running_machines()

    @mcp.tool()
    async def get_job_queue(line: ProductionLine, ctx: Context) -> JobQueueDTO:
        """Get the active production-job queue for a line.

        ``line`` must be one of the known production lines (Line-A ... Line-E).
        Returns pending and in-progress jobs ordered by priority (critical
        first) then due date, with a total ``count``.
        """
        return await _service(ctx).get_job_queue(line)

    @mcp.tool()
    async def log_downtime(machine_id: int, reason: str, ctx: Context) -> DowntimeLogDTO:
        """Record a new downtime event for a machine and mark it DOWN.

        Opens an ongoing downtime event (no end time) with the given free-text
        ``reason`` and sets the machine's status to 'down' in the same
        transaction. Returns the created event id and a confirmation message.
        This is a WRITE operation and changes system state.
        """
        try:
            return await _service(ctx).log_downtime(machine_id, reason)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc
