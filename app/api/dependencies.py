"""Reusable FastAPI dependencies.

Dependency-injection wiring for the API layer. Keeping constructors here (rather
than inside endpoint modules) makes it trivial to override them in tests -- the
chat tests swap ``get_chat_service`` for one backed by a scripted model.
"""

from __future__ import annotations

from functools import lru_cache

from app.agent.config import get_agent_settings
from app.agent.graph import build_agent
from app.agent.llm import build_chat_model
from app.agent.tools import ToolDependencies, build_tools
from app.database.session import Database, get_database
from app.ml.config import get_ml_settings
from app.services import (
    ChatService,
    FleetService,
    HealthService,
    MachineService,
    MaintenanceService,
    PredictionService,
)
from app.services.chatroom_service import ChatroomService


def get_health_service() -> HealthService:
    """Provide a HealthService bound to the shared Database instance."""
    database: Database = get_database()
    return HealthService(database)


@lru_cache
def get_maintenance_service() -> MaintenanceService:
    """Provide a MaintenanceService bound to the shared database (read/write)."""
    return MaintenanceService(get_database().session_factory)


@lru_cache
def get_chatroom_service() -> ChatroomService:
    """Provide the process-wide in-memory team chatroom (singleton)."""
    return ChatroomService()


@lru_cache
def get_fleet_service() -> FleetService:
    """Build the production FleetService (singleton).

    Wires the ML-backed PredictionService over the shared database. No LLM is
    involved, so this works without any API key.
    """
    ml_settings = get_ml_settings()
    database = get_database()
    prediction = PredictionService(
        database.session_factory,
        model_path=ml_settings.model_path,
        medium_risk_threshold=ml_settings.medium_risk_threshold,
        high_risk_threshold=ml_settings.high_risk_threshold,
    )
    return FleetService(database.session_factory, prediction_service=prediction)


@lru_cache
def get_chat_service() -> ChatService:
    """Build the production ChatService (singleton).

    Wires the real services (DB, RAG knowledge base, ML model) into the agent and
    a live chat model. Built lazily on first request. Requires a configured LLM
    provider (Groq by default) at runtime; tests override this dependency.
    """
    # Imported here to avoid importing the heavy RAG stack at module load.
    from app.rag.pipeline import build_knowledge_service

    ml_settings = get_ml_settings()
    agent_settings = get_agent_settings()
    database = get_database()

    deps = ToolDependencies(
        machine_service=MachineService(database.session_factory),
        prediction_service=PredictionService(
            database.session_factory,
            model_path=ml_settings.model_path,
            medium_risk_threshold=ml_settings.medium_risk_threshold,
            high_risk_threshold=ml_settings.high_risk_threshold,
        ),
        knowledge_service=build_knowledge_service(),
        maintenance_service=MaintenanceService(database.session_factory),
    )
    agent = build_agent(
        build_chat_model(agent_settings),
        build_tools(deps),
        max_iterations=agent_settings.max_iterations,
    )
    return ChatService(agent, recursion_limit=agent_settings.recursion_limit)
