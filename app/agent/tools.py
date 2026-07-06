"""Agent tools.

Each tool is a LangChain ``StructuredTool`` that mirrors one of the MCP tools from
Modules 2/4/5 and the RAG search from Module 3, calling the SAME application
services. Wrapping the services in-process keeps the agent fully testable (no
subprocesses, no network) while the tool *contracts* are identical to the MCP
tools -- so swapping to the real MCP transport (see ``app.agent.mcp_client``)
requires no change to the graph or prompts.

Tools return JSON strings so the model reads structured, parseable results.
Domain errors propagate; the graph's tools node converts them into error
ToolMessages the model can recover from.
"""

from __future__ import annotations

import functools
import json
from dataclasses import dataclass
from typing import Any

import anyio
from langchain_core.tools import StructuredTool
from pydantic import BaseModel

from app.models import ProductionLine, Severity, TicketStatus
from app.services import (
    KnowledgeService,
    MachineService,
    MaintenanceService,
    PredictionService,
)


@dataclass(slots=True)
class ToolDependencies:
    """The constructed services the tools delegate to."""

    machine_service: MachineService
    prediction_service: PredictionService
    knowledge_service: KnowledgeService
    maintenance_service: MaintenanceService


def _dump(obj: Any) -> str:
    """Serialize a DTO / list of DTOs / value to a compact JSON string."""
    if isinstance(obj, BaseModel):
        return obj.model_dump_json()
    if isinstance(obj, list):
        return json.dumps([json.loads(o.model_dump_json()) if isinstance(o, BaseModel) else o for o in obj])
    return json.dumps(obj)


def build_tools(deps: ToolDependencies) -> list[StructuredTool]:
    """Build the full agent toolbox bound to the given services."""

    # ---- machine data (Module 2) ----
    async def get_machine_status(machine_id: int) -> str:
        """Get a machine's high-level operational status (running/idle/maintenance/down), line, hours."""
        return _dump(await deps.machine_service.get_machine_status(machine_id))

    async def get_machine_metrics(machine_id: int) -> str:
        """Get live sensor telemetry (temperature, vibration, rpm) and alerts for a machine."""
        return _dump(await deps.machine_service.get_machine_metrics(machine_id))

    async def get_all_running_machines() -> str:
        """List every machine currently running, with key sensor readings."""
        return _dump(await deps.machine_service.get_all_running_machines())

    async def get_job_queue(line: ProductionLine) -> str:
        """Get the active production job queue for a line (Line-A..Line-E), priority-ordered."""
        return _dump(await deps.machine_service.get_job_queue(line))

    async def log_downtime(machine_id: int, reason: str) -> str:
        """Record a downtime event for a machine and mark it down (write)."""
        return _dump(await deps.machine_service.log_downtime(machine_id, reason))

    # ---- ML prediction (Module 5) ----
    async def predict_failure_risk(machine_id: int) -> str:
        """Predict a machine's failure probability and risk level using the ML model."""
        return _dump(await deps.prediction_service.predict_failure_risk(machine_id))

    # ---- RAG manuals (Module 3) ----
    async def search_manuals(query: str, machine_type: str | None = None) -> str:
        """Search the machine-manual knowledge base for procedures, fault codes, or how-to."""
        # KnowledgeService.search_manuals is synchronous and CPU/IO-bound (embedding
        # + Qdrant round-trip). Offload it to a worker thread so it never blocks the
        # asyncio event loop that serves the agent / chat API.
        results = await anyio.to_thread.run_sync(
            functools.partial(
                deps.knowledge_service.search_manuals, query, machine_type=machine_type
            )
        )
        return _dump(results)

    # ---- maintenance actions (Module 4) ----
    async def create_work_order(machine_id: int, issue: str, severity: Severity = Severity.MEDIUM) -> str:
        """Create a maintenance work order (ticket) for a machine (write)."""
        return _dump(await deps.maintenance_service.create_work_order(machine_id, issue, severity))

    async def update_ticket(
        ticket_id: int,
        issue: str | None = None,
        severity: Severity | None = None,
        status: TicketStatus | None = None,
    ) -> str:
        """Update (re-triage) a ticket's issue, severity and/or status; omit fields to leave unchanged (write)."""
        return _dump(
            await deps.maintenance_service.update_ticket(
                ticket_id, issue=issue, severity=severity, status=status
            )
        )

    async def get_open_tickets(machine_id: int | None = None) -> str:
        """List open maintenance tickets, optionally for one machine."""
        return _dump(await deps.maintenance_service.get_open_tickets(machine_id=machine_id))

    async def close_ticket(ticket_id: int, resolution: str | None = None) -> str:
        """Close a maintenance ticket, setting its status to CLOSED; optional resolution note (write)."""
        return _dump(await deps.maintenance_service.close_ticket(ticket_id, resolution=resolution))

    async def assign_engineer(ticket_id: int, engineer: str) -> str:
        """Assign a maintenance engineer to a ticket (write; moves open tickets to in-progress)."""
        return _dump(await deps.maintenance_service.assign_engineer(ticket_id, engineer))

    functions = [
        get_machine_status,
        get_machine_metrics,
        get_all_running_machines,
        get_job_queue,
        log_downtime,
        predict_failure_risk,
        search_manuals,
        create_work_order,
        update_ticket,
        get_open_tickets,
        close_ticket,
        assign_engineer,
    ]
    return [
        StructuredTool.from_function(coroutine=fn, name=fn.__name__, description=(fn.__doc__ or "").strip())
        for fn in functions
    ]
