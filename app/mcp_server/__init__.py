"""Machine Data MCP server package.

Named ``mcp_server`` (not ``mcp``) to avoid shadowing the installed ``mcp`` SDK.
Exposes the factory data as Model Context Protocol tools. Layering:

    tools (app/mcp_server/tools)   -> MCP protocol adapter (thin)
      -> services (app/services)   -> application logic / transactions
        -> repositories (app/repositories) -> SQL
          -> models/database        -> PostgreSQL
"""

from app.mcp_server.server import create_mcp_server, mcp

__all__ = ["create_mcp_server", "mcp"]
