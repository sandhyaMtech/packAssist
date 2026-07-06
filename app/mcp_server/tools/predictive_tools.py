"""Predictive-maintenance MCP tool (protocol adapter layer).

Exposes the trained failure-prediction model as a single read tool on the Machine
Data server. Thin by design: it resolves the PredictionService from the lifespan
context and maps domain errors (unknown machine, untrained model) to MCP
``ToolError`` results. All ML logic lives in the service/ml layers.
"""

from __future__ import annotations

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.fastmcp.exceptions import ToolError

from app.mcp_server.context import ServerContext
from app.schemas.prediction import FailureRiskDTO
from app.services import PredictionService
from app.services.exceptions import DomainError


def _service(ctx: Context) -> PredictionService:
    server_ctx: ServerContext = ctx.request_context.lifespan_context
    return server_ctx.prediction_service


def register_predictive_tools(mcp: FastMCP) -> None:
    """Register predictive-maintenance tools on the given FastMCP server."""

    @mcp.tool()
    async def predict_failure_risk(machine_id: int, ctx: Context) -> FailureRiskDTO:
        """Predict a machine's near-term failure risk from its live sensors.

        Runs the trained RandomForest model on the machine's current telemetry and
        returns the failure probability (0-1), a coarse risk level
        (low/medium/high), the most influential sensor factors, and a recommended
        action. Use this to prioritize inspections and to decide whether to open a
        maintenance work order.
        """
        try:
            return await _service(ctx).predict_failure_risk(machine_id)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc
