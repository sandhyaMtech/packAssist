"""MCP protocol-layer tests: server construction and tool registration.

These assert the MCP surface (tool names, parameters, structured-output schema)
without needing a database, complementing the service tests that exercise the
data path.
"""

from __future__ import annotations

import asyncio

from app.mcp_server.server import create_mcp_server

EXPECTED_TOOLS = {
    "get_machine_status",
    "get_machine_metrics",
    "get_all_running_machines",
    "get_job_queue",
    "log_downtime",
    "predict_failure_risk",
}


def _list_tools():
    mcp = create_mcp_server()
    return {t.name: t for t in asyncio.run(mcp.list_tools())}


def test_all_expected_tools_registered() -> None:
    tools = _list_tools()
    assert set(tools) == EXPECTED_TOOLS


def test_context_param_hidden_from_schema() -> None:
    """The injected Context must not appear as an LLM-visible parameter."""
    tools = _list_tools()
    for tool in tools.values():
        assert "ctx" not in tool.inputSchema.get("properties", {})


def test_tool_parameters() -> None:
    tools = _list_tools()
    assert set(tools["get_machine_status"].inputSchema["properties"]) == {"machine_id"}
    assert set(tools["log_downtime"].inputSchema["properties"]) == {"machine_id", "reason"}
    assert tools["get_all_running_machines"].inputSchema.get("properties", {}) == {}


def test_job_queue_line_is_enum_constrained() -> None:
    """get_job_queue.line should be constrained to the ProductionLine values."""
    tools = _list_tools()
    schema = tools["get_job_queue"].inputSchema
    defs = schema.get("$defs", {})
    assert "ProductionLine" in defs
    assert set(defs["ProductionLine"]["enum"]) == {
        "Line-A", "Line-B", "Line-C", "Line-D", "Line-E",
    }


def test_tools_have_descriptions() -> None:
    """Every tool must carry a description (the LLM relies on it for planning)."""
    tools = _list_tools()
    for tool in tools.values():
        assert tool.description and len(tool.description) > 20
