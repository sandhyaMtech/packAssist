"""MCP tool registration modules."""

from app.mcp_server.tools.machine_tools import register_machine_tools
from app.mcp_server.tools.maintenance_tools import register_maintenance_tools
from app.mcp_server.tools.predictive_tools import register_predictive_tools

__all__ = [
    "register_machine_tools",
    "register_maintenance_tools",
    "register_predictive_tools",
]
