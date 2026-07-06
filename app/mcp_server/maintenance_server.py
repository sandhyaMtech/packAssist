"""Maintenance MCP server: initialization, lifespan and tool registration.

A SEPARATE MCP server from the Machine Data server (Module 2). Splitting them is
deliberate: this server exposes write/action tools that mutate maintenance state,
so it can be granted, audited and rate-limited independently of the read-mostly
telemetry server.

Run it:
    mcp dev app/mcp_server/maintenance_server.py     # MCP Inspector
    mcp run app/mcp_server/maintenance_server.py      # stdio
    python -m app.mcp_server.maintenance_server       # direct
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

from app.config.settings import get_settings
from app.core.logging import configure_logging, get_logger
from app.database.session import get_database
from app.mcp_server.context import MaintenanceContext
from app.mcp_server.tools.maintenance_tools import register_maintenance_tools
from app.services import MaintenanceService

logger = get_logger(__name__)

INSTRUCTIONS = (
    "PackAssist Maintenance server. Provides tools to manage maintenance work "
    "orders against factory machines: create work orders, update/re-triage "
    "tickets, list open tickets, assign engineers, and close tickets. These "
    "tools CHANGE system state and run inside database transactions. Ticket and "
    "machine ids are integers; severity is low/medium/high/critical; status is "
    "open/in_progress/resolved/closed."
)


@asynccontextmanager
async def lifespan(server: FastMCP) -> AsyncIterator[MaintenanceContext]:
    """Open the database on startup, build the service, close on shutdown."""
    settings = get_settings()
    configure_logging(level=settings.log_level, json_logs=settings.log_json)

    database = get_database()
    database.connect()
    logger.info("mcp.startup", server=server.name)
    try:
        yield MaintenanceContext(
            maintenance_service=MaintenanceService(database.session_factory)
        )
    finally:
        await database.disconnect()
        logger.info("mcp.shutdown", server=server.name)


def create_maintenance_server() -> FastMCP:
    """Build and configure the Maintenance FastMCP server instance."""
    server = FastMCP(
        "packassist-maintenance",
        instructions=INSTRUCTIONS,
        lifespan=lifespan,
    )
    register_maintenance_tools(server)
    return server


# Module-level instance for `mcp run` / `mcp dev` discovery.
mcp = create_maintenance_server()


def main() -> None:
    """Entrypoint for `python -m app.mcp_server.maintenance_server`."""
    mcp.run()


if __name__ == "__main__":
    main()
