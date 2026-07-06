"""Typed lifespan contexts shared with every tool invocation.

FastMCP passes whatever the lifespan yields to each tool via
``ctx.request_context.lifespan_context``. Each server yields its own typed
dataclass so tools get a typed handle to the already-constructed, connection-
pooled services rather than building them per call.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.services import MachineService, MaintenanceService, PredictionService


@dataclass(slots=True)
class ServerContext:
    """Resources for the Machine Data server (Modules 2 + 5)."""

    machine_service: MachineService
    prediction_service: PredictionService


@dataclass(slots=True)
class MaintenanceContext:
    """Resources for the Maintenance server (Module 4)."""

    maintenance_service: MaintenanceService
