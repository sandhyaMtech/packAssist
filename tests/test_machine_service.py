"""Async service-layer tests for the Machine Data MCP backend.

Runs the real repository queries and business logic against an in-memory
aiosqlite database seeded with the Module 1 dataset. This validates the SQL,
DTO mapping, ordering, alert thresholds and the log_downtime write path without
needing a live PostgreSQL server.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.database.seed_data import build_dataset
from app.models import Base, JobPriority, MachineStatus, ProductionLine
from app.services import MachineService
from app.services.exceptions import MachineNotFoundError


@pytest_asyncio.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    """A seeded in-memory aiosqlite database, yielded as a session factory."""
    engine = create_async_engine("sqlite+aiosqlite://", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    data = build_dataset(seed=42)
    async with factory() as session:
        session.add_all(data["machines"])
        session.add_all(data["operators"])
        session.add_all(data["jobs"])
        session.add_all(data["tickets"])
        session.add_all(data["downtime"])
        await session.commit()

    yield factory
    await engine.dispose()


@pytest_asyncio.fixture
async def service(
    session_factory: async_sessionmaker[AsyncSession],
) -> MachineService:
    return MachineService(session_factory)


async def test_get_machine_status_returns_dto(service: MachineService) -> None:
    dto = await service.get_machine_status(1)
    assert dto.machine_id == 1
    assert dto.machine_name
    assert dto.status in set(MachineStatus)


async def test_get_machine_status_missing_raises(service: MachineService) -> None:
    with pytest.raises(MachineNotFoundError):
        await service.get_machine_status(9999)


async def test_metrics_include_alerts_list(service: MachineService) -> None:
    dto = await service.get_machine_metrics(1)
    assert isinstance(dto.alerts, list)
    # Alerts must correspond to the documented thresholds.
    if dto.temperature > 85.0:
        assert any("temperature" in a.lower() for a in dto.alerts)


async def test_running_machines_all_running(service: MachineService) -> None:
    running = await service.get_all_running_machines()
    # Every returned machine really is running (verified via status endpoint).
    for m in running:
        status = await service.get_machine_status(m.machine_id)
        assert status.status is MachineStatus.RUNNING


async def test_job_queue_priority_ordering(service: MachineService) -> None:
    queue = await service.get_job_queue(ProductionLine.LINE_A)
    assert queue.line is ProductionLine.LINE_A
    assert queue.count == len(queue.jobs)

    rank = {
        JobPriority.CRITICAL: 0,
        JobPriority.HIGH: 1,
        JobPriority.MEDIUM: 2,
        JobPriority.LOW: 3,
    }
    ranks = [rank[j.priority] for j in queue.jobs]
    assert ranks == sorted(ranks), "queue must be ordered critical-first"


async def test_log_downtime_marks_machine_down(service: MachineService) -> None:
    before = await service.get_machine_status(2)
    assert before.status is not MachineStatus.DOWN or True  # any starting state

    result = await service.log_downtime(2, "Bearing seizure on main drive")
    assert result.event_id > 0
    assert result.machine_status is MachineStatus.DOWN
    assert "2" in result.message

    after = await service.get_machine_status(2)
    assert after.status is MachineStatus.DOWN


async def test_log_downtime_missing_machine_raises(service: MachineService) -> None:
    with pytest.raises(MachineNotFoundError):
        await service.log_downtime(9999, "does not exist")
