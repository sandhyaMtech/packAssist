"""Machine Data MCP server: initialization, lifespan and tool registration.

Run it:
    mcp dev app/mcp_server/server.py    # launch with the MCP Inspector (dev)
    mcp run app/mcp_server/server.py    # run over stdio
    python -m app.mcp_server.server     # equivalent direct run

The server uses stdio transport (the default), which is what LangGraph's MCP
client and the MCP Inspector connect to. It hosts the Module 2 machine-data tools
and the Module 5 predictive-maintenance tool (both observational).
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

from app.config.settings import get_settings
from app.core.logging import configure_logging, get_logger
from app.database.session import get_database
from app.mcp_server.context import ServerContext
from app.mcp_server.tools import register_machine_tools, register_predictive_tools
from app.ml.config import get_ml_settings
from app.services import MachineService, PredictionService

logger = get_logger(__name__)

INSTRUCTIONS = (
    "PackAssist Machine Data server. Provides tools over a packaging factory's "
    "live operational database: machine status and sensor metrics, per-line "
    "production job queues, running-machine overviews, downtime logging, and a "
    "machine-learning failure-risk prediction. Prefer these tools over guessing; "
    "ids are integers and lines are named Line-A through Line-E."
)


@asynccontextmanager
async def lifespan(server: FastMCP) -> AsyncIterator[ServerContext]:
    """Open the database on startup, build services, close on shutdown."""
    settings = get_settings()
    ml_settings = get_ml_settings()
    configure_logging(level=settings.log_level, json_logs=settings.log_json)

    database = get_database()
    database.connect()
    logger.info("mcp.startup", server=server.name)
    try:
        yield ServerContext(
            machine_service=MachineService(database.session_factory),
            # The model is loaded lazily on first prediction, so startup succeeds
            # even before `python -m app.ml.train` has produced the artifact.
            prediction_service=PredictionService(
                database.session_factory,
                model_path=ml_settings.model_path,
                medium_risk_threshold=ml_settings.medium_risk_threshold,
                high_risk_threshold=ml_settings.high_risk_threshold,
            ),
        )
    finally:
        await database.disconnect()
        logger.info("mcp.shutdown", server=server.name)


def create_mcp_server() -> FastMCP:
    """Build and configure the FastMCP server instance."""
    server = FastMCP(
        "packassist-machine-data",
        instructions=INSTRUCTIONS,
        lifespan=lifespan,
    )
    register_machine_tools(server)
    register_predictive_tools(server)
    return server


# Module-level instance for `mcp run` / `mcp dev` discovery.
mcp = create_mcp_server()


def main() -> None:
    """Entrypoint for `python -m app.mcp_server.server`."""
    mcp.run()


if __name__ == "__main__":
    main()
