"""Service layer: application/domain logic, independent of the web framework."""

from app.services.chat_service import ChatService
from app.services.exceptions import (
    DomainError,
    MachineNotFoundError,
    ModelNotTrainedError,
    TicketNotFoundError,
)
from app.services.fleet_service import FleetService
from app.services.health_service import HealthService
from app.services.knowledge_service import KnowledgeService
from app.services.machine_service import MachineService
from app.services.maintenance_service import MaintenanceService
from app.services.prediction_service import PredictionService

__all__ = [
    "HealthService",
    "MachineService",
    "KnowledgeService",
    "MaintenanceService",
    "PredictionService",
    "FleetService",
    "ChatService",
    "DomainError",
    "MachineNotFoundError",
    "TicketNotFoundError",
    "ModelNotTrainedError",
]
