"""Unit tests for the pure data generators (no database required)."""

from __future__ import annotations

from app.database.seed_data import (
    N_DOWNTIME,
    N_JOBS,
    N_MACHINES,
    N_OPERATORS,
    N_TICKETS,
    build_dataset,
)
from app.models import MachineStatus


def test_dataset_has_required_volumes() -> None:
    """The seeder must produce at least the mandated row counts."""
    data = build_dataset(seed=42)

    assert len(data["machines"]) == N_MACHINES == 20
    assert len(data["operators"]) == N_OPERATORS == 15
    assert len(data["jobs"]) == N_JOBS == 100
    assert len(data["tickets"]) == N_TICKETS == 30
    assert len(data["downtime"]) == N_DOWNTIME == 50


def test_child_rows_reference_real_machines() -> None:
    """Every job/ticket/downtime row points at a generated machine."""
    data = build_dataset(seed=42)
    machines = set(data["machines"])

    for job in data["jobs"]:
        assert job.machine in machines
    for ticket in data["tickets"]:
        assert ticket.machine in machines
    for event in data["downtime"]:
        assert event.machine in machines


def test_dataset_is_deterministic() -> None:
    """Same seed => identical machine names (reproducible demos/tests)."""
    names_a = [m.machine_name for m in build_dataset(seed=42)["machines"]]
    names_b = [m.machine_name for m in build_dataset(seed=42)["machines"]]
    assert names_a == names_b


def test_enum_values_are_valid() -> None:
    """Generated machine statuses are members of the MachineStatus enum."""
    data = build_dataset(seed=42)
    valid = set(MachineStatus)
    assert all(m.status in valid for m in data["machines"])
