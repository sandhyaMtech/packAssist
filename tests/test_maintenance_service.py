"""Async transactional tests for the Maintenance service.

Runs the real write paths against a seeded in-memory aiosqlite database, covering
work-order creation, partial updates, engineer assignment (with the auto
in-progress rule), closing, open-ticket listing, and transactional rollback on
error.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.database.seed_data import build_dataset
from app.models import Base, MaintenanceTicket, Severity, TicketStatus
from app.services import MaintenanceService
from app.services.exceptions import MachineNotFoundError, TicketNotFoundError


@pytest_asyncio.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine("sqlite+aiosqlite://", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    data = build_dataset(seed=42)
    async with factory() as session:
        for key in ("machines", "operators", "jobs", "tickets", "downtime"):
            session.add_all(data[key])
        await session.commit()
    yield factory
    await engine.dispose()


@pytest_asyncio.fixture
async def service(session_factory: async_sessionmaker[AsyncSession]) -> MaintenanceService:
    return MaintenanceService(session_factory)


async def _count(factory: async_sessionmaker[AsyncSession]) -> int:
    async with factory() as s:
        return int((await s.execute(select(func.count()).select_from(MaintenanceTicket))).scalar_one())


async def test_create_work_order_persists(
    service: MaintenanceService, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    before = await _count(session_factory)
    result = await service.create_work_order(1, "Coolant leak at pump", Severity.HIGH)
    assert result.ticket.ticket_id > 0
    assert result.ticket.status is TicketStatus.OPEN
    assert result.ticket.severity is Severity.HIGH
    assert await _count(session_factory) == before + 1


async def test_create_work_order_unknown_machine_rolls_back(
    service: MaintenanceService, session_factory: async_sessionmaker[AsyncSession]
) -> None:
    before = await _count(session_factory)
    with pytest.raises(MachineNotFoundError):
        await service.create_work_order(9999, "nope", Severity.LOW)
    # Nothing was committed.
    assert await _count(session_factory) == before


async def test_update_ticket_partial(service: MaintenanceService) -> None:
    created = await service.create_work_order(2, "Vibration high", Severity.LOW)
    tid = created.ticket.ticket_id
    updated = await service.update_ticket(tid, severity=Severity.CRITICAL)
    assert updated.ticket.severity is Severity.CRITICAL
    assert updated.ticket.issue == "Vibration high"  # unchanged


async def test_assign_engineer_moves_open_to_in_progress(
    service: MaintenanceService,
) -> None:
    created = await service.create_work_order(3, "Belt slip", Severity.MEDIUM)
    tid = created.ticket.ticket_id
    assigned = await service.assign_engineer(tid, "Dana Okafor")
    assert assigned.ticket.assigned_engineer == "Dana Okafor"
    assert assigned.ticket.status is TicketStatus.IN_PROGRESS


async def test_close_ticket(service: MaintenanceService) -> None:
    created = await service.create_work_order(4, "Sensor fault", Severity.MEDIUM)
    tid = created.ticket.ticket_id
    closed = await service.close_ticket(tid, resolution="Replaced sensor")
    assert closed.ticket.status is TicketStatus.CLOSED
    assert "Replaced sensor" in closed.message


async def test_get_open_tickets_excludes_closed(service: MaintenanceService) -> None:
    created = await service.create_work_order(5, "Temp open", Severity.LOW)
    tid = created.ticket.ticket_id
    open_before = {t.ticket_id for t in await service.get_open_tickets()}
    assert tid in open_before

    await service.close_ticket(tid)
    open_after = {t.ticket_id for t in await service.get_open_tickets()}
    assert tid not in open_after


async def test_missing_ticket_raises(service: MaintenanceService) -> None:
    with pytest.raises(TicketNotFoundError):
        await service.assign_engineer(999999, "Nobody")
