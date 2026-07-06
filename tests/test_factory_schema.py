"""Schema-level tests: build the tables and persist the seed dataset.

Uses an in-memory SQLite database so the ORM mapping, constraints and FK wiring
are exercised end-to-end without needing a running PostgreSQL instance. Enum
columns fall back to VARCHAR + CHECK on SQLite, which still validates that the
`values_callable` helper stores enum *values* (lowercase) rather than names.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session

from app.database.seed_data import build_dataset
from app.models import (
    Base,
    DowntimeEvent,
    Machine,
    MaintenanceTicket,
    Operator,
    ProductionJob,
)


@pytest.fixture
def session() -> Iterator[Session]:
    """A SQLite-backed session with the full schema created and seeded."""
    engine = create_engine("sqlite://", future=True)
    # Enforce FK constraints on SQLite (off by default).
    with engine.connect() as conn:
        conn.execute(text("PRAGMA foreign_keys=ON"))
        conn.commit()

    Base.metadata.create_all(engine)

    data = build_dataset(seed=42)
    with Session(engine) as db:
        db.add_all(data["machines"])
        db.add_all(data["operators"])
        db.add_all(data["jobs"])
        db.add_all(data["tickets"])
        db.add_all(data["downtime"])
        db.commit()
        yield db

    Base.metadata.drop_all(engine)


def _count(session: Session, model: type) -> int:
    return int(session.execute(select(func.count()).select_from(model)).scalar_one())


def test_row_counts_persisted(session: Session) -> None:
    assert _count(session, Machine) == 20
    assert _count(session, Operator) == 15
    assert _count(session, ProductionJob) == 100
    assert _count(session, MaintenanceTicket) == 30
    assert _count(session, DowntimeEvent) == 50


def test_foreign_keys_resolved(session: Session) -> None:
    """Persisted children carry a valid FK to an existing machine."""
    machine_ids = {m.machine_id for m in session.execute(select(Machine)).scalars()}
    assert machine_ids  # non-empty

    for job in session.execute(select(ProductionJob)).scalars():
        assert job.assigned_machine in machine_ids
    for ticket in session.execute(select(MaintenanceTicket)).scalars():
        assert ticket.machine_id in machine_ids


def test_enum_stored_as_lowercase_value(session: Session) -> None:
    """The status column stores the enum *value* ('running'), not name ('RUNNING')."""
    raw = session.execute(text("SELECT DISTINCT status FROM machines")).scalars().all()
    allowed = {"running", "idle", "maintenance", "down"}
    assert set(raw).issubset(allowed)


def test_relationship_navigation(session: Session) -> None:
    """ORM relationships load children from a machine."""
    machine = session.execute(select(Machine)).scalars().first()
    assert machine is not None
    # These are lists (possibly empty) — accessing them must not error.
    assert isinstance(machine.jobs, list)
    assert isinstance(machine.tickets, list)
    assert isinstance(machine.downtime_events, list)
