"""MCP protocol-layer tests for the Maintenance server."""

from __future__ import annotations

import asyncio

from app.mcp_server.maintenance_server import create_maintenance_server

EXPECTED_TOOLS = {
    "create_work_order",
    "update_ticket",
    "get_open_tickets",
    "close_ticket",
    "assign_engineer",
}


def _tools():
    mcp = create_maintenance_server()
    return {t.name: t for t in asyncio.run(mcp.list_tools())}


def test_all_expected_tools_registered() -> None:
    assert set(_tools()) == EXPECTED_TOOLS


def test_context_hidden_from_schema() -> None:
    for tool in _tools().values():
        assert "ctx" not in tool.inputSchema.get("properties", {})


def test_create_work_order_params() -> None:
    props = _tools()["create_work_order"].inputSchema["properties"]
    assert {"machine_id", "issue", "severity"} <= set(props)


def test_tools_have_descriptions() -> None:
    for tool in _tools().values():
        assert tool.description and len(tool.description) > 20
