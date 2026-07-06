"""Deterministic factory-data generators (pure, no database).

These functions build ORM instances in memory. They are intentionally decoupled
from any session so they can be unit-tested without a database and reused by the
async seeder. A seeded RNG makes the dataset reproducible run-to-run, which is
important for stable tests and demos.

FK relationships are wired via ORM `relationship` attributes (e.g. `job.machine =
machine`) rather than raw ids, so the seeder can persist everything in one commit
and let SQLAlchemy resolve insert ordering and foreign keys.
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta, timezone

from app.models import (
    DowntimeEvent,
    JobPriority,
    JobStatus,
    Machine,
    MachineStatus,
    MaintenanceTicket,
    Operator,
    ProductionJob,
    ProductionLine,
    Severity,
    Shift,
    TicketStatus,
)

# ---- target volumes (per Module 1 requirements) ----------------------------
N_MACHINES = 20
N_OPERATORS = 15
N_JOBS = 100
N_DOWNTIME = 50
N_TICKETS = 30

DEFAULT_SEED = 42

# ---- controlled content pools ----------------------------------------------
_MACHINE_TYPES = [
    "Cartoner",
    "Case Packer",
    "Shrink Wrapper",
    "Palletizer",
    "Filler",
    "Capper",
    "Labeler",
    "Sealer",
    "Flow Wrapper",
    "Bagger",
]
_PRODUCTS = [
    "Cereal Box 500g",
    "Snack Pouch 100g",
    "Water Bottle 1L",
    "Detergent Carton 2kg",
    "Coffee Bag 250g",
    "Pasta Box 1kg",
    "Juice Carton 1L",
    "Biscuit Tray 300g",
    "Shampoo Bottle 400ml",
    "Frozen Meal Tray",
]
_TICKET_ISSUES = [
    "Bearing wear detected",
    "Motor overheating",
    "Conveyor belt misalignment",
    "Proximity sensor fault",
    "Hydraulic fluid leak",
    "Excessive vibration on spindle",
    "Pneumatic pressure drop",
    "Feeder jam",
    "Servo drive error",
    "Coolant temperature high",
]
_DOWNTIME_REASONS = [
    "Planned maintenance",
    "Unplanned breakdown",
    "Material shortage",
    "Product changeover",
    "Power failure",
    "Quality hold",
    "Tooling adjustment",
    "Sensor recalibration",
]
_FIRST_NAMES = [
    "Aarav", "Priya", "Marcus", "Sofia", "Chen", "Fatima", "Diego", "Amara",
    "Noah", "Yuki", "Omar", "Elena", "Kwame", "Isabel", "Ravi", "Nadia",
    "Lucas", "Mei", "Tariq", "Grace",
]
_LAST_NAMES = [
    "Sharma", "Okafor", "Novak", "Reyes", "Wang", "Haddad", "Silva", "Kimura",
    "Patel", "Ivanov", "Mensah", "Costa", "Nguyen", "Abbas", "Torres", "Singh",
]


def _random_datetime(rng: random.Random, *, days_back: int) -> datetime:
    """A timezone-aware UTC datetime within the last `days_back` days."""
    seconds = rng.randint(0, days_back * 24 * 3600)
    return datetime.now(timezone.utc) - timedelta(seconds=seconds)


def build_machines(rng: random.Random, count: int = N_MACHINES) -> list[Machine]:
    """Generate `count` machines with realistic sensor readings."""
    lines = list(ProductionLine)
    statuses = (
        [MachineStatus.RUNNING] * 6
        + [MachineStatus.IDLE] * 2
        + [MachineStatus.MAINTENANCE]
        + [MachineStatus.DOWN]
    )
    machines: list[Machine] = []
    for i in range(1, count + 1):
        status = rng.choice(statuses)
        running = status == MachineStatus.RUNNING
        machines.append(
            Machine(
                machine_name=f"{rng.choice(_MACHINE_TYPES)}-{i:02d}",
                production_line=rng.choice(lines),
                status=status,
                operating_hours=round(rng.uniform(200, 22000), 1),
                # Running machines run hotter and vibrate more.
                temperature=round(rng.uniform(55, 92) if running else rng.uniform(20, 45), 1),
                vibration=round(rng.uniform(1.5, 7.5) if running else rng.uniform(0.2, 2.0), 2),
                rpm=rng.randint(800, 3000) if running else rng.randint(0, 400),
                last_service_date=date.today() - timedelta(days=rng.randint(5, 400)),
            )
        )
    return machines


def build_operators(rng: random.Random, count: int = N_OPERATORS) -> list[Operator]:
    """Generate `count` operators across shifts and lines."""
    lines = list(ProductionLine)
    shifts = list(Shift)
    operators: list[Operator] = []
    for _ in range(count):
        name = f"{rng.choice(_FIRST_NAMES)} {rng.choice(_LAST_NAMES)}"
        operators.append(
            Operator(
                name=name,
                shift=rng.choice(shifts),
                assigned_line=rng.choice(lines),
            )
        )
    return operators


def build_jobs(
    rng: random.Random, machines: list[Machine], count: int = N_JOBS
) -> list[ProductionJob]:
    """Generate `count` production jobs assigned to random machines."""
    priorities = (
        [JobPriority.LOW] * 2
        + [JobPriority.MEDIUM] * 4
        + [JobPriority.HIGH] * 3
        + [JobPriority.CRITICAL]
    )
    statuses = (
        [JobStatus.PENDING] * 4
        + [JobStatus.IN_PROGRESS] * 3
        + [JobStatus.COMPLETED] * 4
        + [JobStatus.CANCELLED]
    )
    jobs: list[ProductionJob] = []
    for _ in range(count):
        # Due dates span from 10 days ago (overdue) to 60 days out.
        due = date.today() + timedelta(days=rng.randint(-10, 60))
        job = ProductionJob(
            product=rng.choice(_PRODUCTS),
            quantity=rng.randint(1, 500) * 100,
            priority=rng.choice(priorities),
            due_date=due,
            status=rng.choice(statuses),
        )
        job.machine = rng.choice(machines)  # sets FK via relationship
        jobs.append(job)
    return jobs


def build_tickets(
    rng: random.Random, machines: list[Machine], count: int = N_TICKETS
) -> list[MaintenanceTicket]:
    """Generate `count` maintenance tickets against random machines."""
    severities = (
        [Severity.LOW] * 2 + [Severity.MEDIUM] * 3 + [Severity.HIGH] * 2 + [Severity.CRITICAL]
    )
    statuses = (
        [TicketStatus.OPEN] * 3
        + [TicketStatus.IN_PROGRESS] * 2
        + [TicketStatus.RESOLVED] * 2
        + [TicketStatus.CLOSED] * 2
    )
    tickets: list[MaintenanceTicket] = []
    for _ in range(count):
        ticket = MaintenanceTicket(
            issue=rng.choice(_TICKET_ISSUES),
            severity=rng.choice(severities),
            status=rng.choice(statuses),
            created_at=_random_datetime(rng, days_back=90),
        )
        ticket.machine = rng.choice(machines)
        tickets.append(ticket)
    return tickets


def build_downtime(
    rng: random.Random, machines: list[Machine], count: int = N_DOWNTIME
) -> list[DowntimeEvent]:
    """Generate `count` downtime events; ~10% are still ongoing (end_time=None)."""
    events: list[DowntimeEvent] = []
    for _ in range(count):
        start = _random_datetime(rng, days_back=30)
        ongoing = rng.random() < 0.10
        end = None if ongoing else start + timedelta(minutes=rng.randint(5, 480))
        event = DowntimeEvent(
            reason=rng.choice(_DOWNTIME_REASONS),
            start_time=start,
            end_time=end,
        )
        event.machine = rng.choice(machines)
        events.append(event)
    return events


def build_dataset(seed: int = DEFAULT_SEED) -> dict[str, list]:
    """Build the full, reproducible dataset as lists of ORM instances.

    Returns a dict keyed by entity name. Machines must be created first because
    jobs/tickets/downtime reference them.
    """
    rng = random.Random(seed)
    machines = build_machines(rng)
    operators = build_operators(rng)
    jobs = build_jobs(rng, machines)
    tickets = build_tickets(rng, machines)
    downtime = build_downtime(rng, machines)
    return {
        "machines": machines,
        "operators": operators,
        "jobs": jobs,
        "tickets": tickets,
        "downtime": downtime,
    }
