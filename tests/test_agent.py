"""LangGraph agent tests.

Runs the real graph end-to-end with a deterministic scripted chat model (no LLM
API key) and real, seeded services (aiosqlite DB, in-memory Qdrant RAG with a
fake embedder, and a freshly-trained tiny ML model). This exercises tool
selection, RAG, ML prediction, a maintenance write, multi-tool chaining, error
recovery, and the loop guard.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from qdrant_client import QdrantClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.agent.graph import build_agent
from app.agent.tools import ToolDependencies, build_tools
from app.database.seed_data import build_dataset
from app.ml.config import MlSettings
from app.ml.train import train_model
from app.models import Base
from app.rag.config import RagSettings
from app.rag.ingest import run_ingestion
from app.rag.retriever import ManualRetriever
from app.rag.vector_store import QdrantVectorStore
from app.services import (
    KnowledgeService,
    MachineService,
    MaintenanceService,
    PredictionService,
)


# --------------------------------------------------------------------------
# Test doubles
# --------------------------------------------------------------------------
class FakeEmbedder:
    """Deterministic hashed bag-of-words embedder (lexical similarity)."""

    def __init__(self, dim: int = 512) -> None:
        self._dim = dim

    @property
    def dimension(self) -> int:
        return self._dim

    def _vec(self, text: str) -> list[float]:
        v = [0.0] * self._dim
        for tok in re.findall(r"[a-z0-9]+", text.lower()):
            v[int(hashlib.md5(tok.encode()).hexdigest(), 16) % self._dim] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / n for x in v]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vec(text)


class ScriptedChatModel:
    """Returns a preset sequence of AIMessages, one per ainvoke call."""

    def __init__(self, script: list[AIMessage]) -> None:
        self._script = list(script)
        self._i = 0

    def bind_tools(self, tools: list) -> "ScriptedChatModel":
        return self

    async def ainvoke(self, messages: list) -> AIMessage:
        msg = self._script[min(self._i, len(self._script) - 1)]
        self._i += 1
        return msg


class LoopingChatModel:
    """Always asks for the same tool -- used to test the max-iteration guard."""

    def bind_tools(self, tools: list) -> "LoopingChatModel":
        return self

    async def ainvoke(self, messages: list) -> AIMessage:
        return AIMessage(
            content="",
            tool_calls=[{"name": "get_all_running_machines", "args": {}, "id": "loop"}],
        )


def _tc(name: str, args: dict, call_id: str) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------
@pytest_asyncio.fixture
async def deps() -> AsyncIterator[ToolDependencies]:
    engine = create_async_engine("sqlite+aiosqlite://", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    data = build_dataset(seed=42)
    async with factory() as session:
        for key in ("machines", "operators", "jobs", "tickets", "downtime"):
            session.add_all(data[key])
        await session.commit()

    # RAG: ingest manuals into in-memory Qdrant with the fake embedder.
    rag = RagSettings()
    embedder = FakeEmbedder()
    store = QdrantVectorStore(QdrantClient(":memory:"), "agent_manuals", embedder.dimension)
    run_ingestion(embedder, store, rag, recreate=True)
    knowledge = KnowledgeService(ManualRetriever(embedder, store), top_k=3)

    # ML: train a tiny model and inject it.
    model, _ = train_model(MlSettings(dataset_size=1000, n_estimators=80))

    yield ToolDependencies(
        machine_service=MachineService(factory),
        prediction_service=PredictionService(factory, model_path=None, model=model),  # type: ignore[arg-type]
        knowledge_service=knowledge,
        maintenance_service=MaintenanceService(factory),
    )
    await engine.dispose()


def _agent(deps: ToolDependencies, script: list[AIMessage], **kw):
    return build_agent(ScriptedChatModel(script), build_tools(deps), **kw)


def _messages_of(result, cls):
    return [m for m in result["messages"] if isinstance(m, cls)]


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------
async def test_toolbox_names(deps: ToolDependencies) -> None:
    names = {t.name for t in build_tools(deps)}
    assert {
        "get_machine_status", "get_machine_metrics", "get_all_running_machines",
        "get_job_queue", "log_downtime", "predict_failure_risk", "search_manuals",
        "create_work_order", "update_ticket", "get_open_tickets", "close_ticket",
        "assign_engineer",
    } == names


async def test_graph_structure(deps: ToolDependencies) -> None:
    agent = _agent(deps, [AIMessage(content="done")])
    mermaid = agent.get_graph().draw_mermaid()
    assert "agent" in mermaid and "tools" in mermaid


async def test_prediction_flow(deps: ToolDependencies) -> None:
    script = [
        _tc("predict_failure_risk", {"machine_id": 5}, "c1"),
        AIMessage(content="Machine 5 is at high risk; consider a work order."),
    ]
    result = await _agent(deps, script).ainvoke(
        {"messages": [HumanMessage(content="Is machine 5 going to fail?")]}
    )
    tool_msgs = _messages_of(result, ToolMessage)
    assert any("risk_level" in m.content for m in tool_msgs)
    assert result["messages"][-1].content.startswith("Machine 5")


async def test_rag_flow(deps: ToolDependencies) -> None:
    script = [
        _tc("search_manuals", {"query": "glue temperature out of range fault"}, "c1"),
        AIMessage(content="Per the Cartoner manual, check the thermocouple."),
    ]
    result = await _agent(deps, script).ainvoke(
        {"messages": [HumanMessage(content="How do I fix glue temperature faults?")]}
    )
    tool_msgs = _messages_of(result, ToolMessage)
    assert any("cartoner" in m.content.lower() or "temperature" in m.content.lower() for m in tool_msgs)


async def test_multi_tool_write_flow(deps: ToolDependencies) -> None:
    before = len((await deps.maintenance_service.get_open_tickets()))
    script = [
        _tc("predict_failure_risk", {"machine_id": 5}, "c1"),
        _tc("create_work_order", {"machine_id": 5, "issue": "High failure risk", "severity": "high"}, "c2"),
        AIMessage(content="Opened a high-severity work order for machine 5."),
    ]
    result = await _agent(deps, script).ainvoke(
        {"messages": [HumanMessage(content="Machine 5 looks bad, handle it.")]}
    )
    after = len((await deps.maintenance_service.get_open_tickets()))
    assert after == before + 1
    assert any("ticket" in m.content.lower() for m in _messages_of(result, ToolMessage))
    assert result["messages"][-1].content.startswith("Opened")


async def test_error_recovery(deps: ToolDependencies) -> None:
    script = [
        _tc("get_machine_metrics", {"machine_id": 9999}, "c1"),
        AIMessage(content="I couldn't find machine 9999."),
    ]
    result = await _agent(deps, script).ainvoke(
        {"messages": [HumanMessage(content="Show metrics for 9999")]}
    )
    tool_msgs = _messages_of(result, ToolMessage)
    assert tool_msgs and any(m.status == "error" for m in tool_msgs)
    assert "9999" in result["messages"][-1].content


async def test_max_iteration_guard(deps: ToolDependencies) -> None:
    agent = build_agent(LoopingChatModel(), build_tools(deps), max_iterations=3)
    result = await agent.ainvoke(
        {"messages": [HumanMessage(content="loop forever")]},
        config={"recursion_limit": 50},
    )
    # Guard stops after max_iterations agent turns.
    assert len(_messages_of(result, AIMessage)) == 3
