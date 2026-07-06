"""Production transport: load agent tools from the live MCP servers.

This is the alternative to the in-process ``build_tools``: instead of wrapping
services directly, it connects to the two MCP servers over stdio and converts
their tools into LangChain tools via ``langchain-mcp-adapters``. The graph and
prompts are unchanged -- only the tool *source* differs -- which is the whole
point of the MCP boundary.

Used by operators/deployments that want the servers running as separate,
independently-scalable processes. Imported lazily so the dependency is optional.
"""

from __future__ import annotations

from typing import Any


async def load_mcp_tools() -> list[Any]:
    """Return LangChain tools loaded from the machine-data and maintenance servers."""
    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "langchain-mcp-adapters is required for the MCP transport. "
            "Install it (pip install langchain-mcp-adapters)."
        ) from exc

    client = MultiServerMCPClient(
        {
            "machine_data": {
                "command": "python",
                "args": ["-m", "app.mcp_server.server"],
                "transport": "stdio",
            },
            "maintenance": {
                "command": "python",
                "args": ["-m", "app.mcp_server.maintenance_server"],
                "transport": "stdio",
            },
        }
    )
    return await client.get_tools()
