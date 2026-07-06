# Module 1 — Factory Database & Seed Data

A normalized PostgreSQL schema modelling a packaging factory, with SQLAlchemy 2
models, an Alembic migration, and a reproducible seeder.

## Folder structure (added in Module 1)

```
app/
├── models/
│   ├── base.py                 # Declarative Base + TimestampMixin + naming convention
│   ├── enums.py                # Controlled vocabularies (status, priority, severity, ...)
│   ├── types.py                # enum_column() helper (stores enum VALUES, not names)
│   ├── machine.py              # Machine (aggregate root)
│   ├── operator.py             # Operator
│   ├── production_job.py       # ProductionJob (FK -> machines)
│   ├── maintenance_ticket.py   # MaintenanceTicket (FK -> machines)
│   └── downtime_event.py       # DowntimeEvent (FK -> machines)
├── database/
│   ├── seed_data.py            # Pure, deterministic data generators (no DB)
│   └── seed.py                 # Async seeder CLI (python -m app.database.seed)
alembic/versions/
└── 0001_initial_factory_schema.py   # Hand-authored migration (tables/enums/indexes)
docs/
├── erd.mermaid                 # Entity-relationship diagram (renders in the app)
└── MODULE_1.md                 # This document
tests/
├── test_seed_data.py           # Generator counts / determinism / FK wiring (no DB)
└── test_factory_schema.py      # SQLite create_all + seed + query verification
```

## ER diagram (see `docs/erd.mermaid`)

`MACHINES` is the aggregate root. Three entities hang off it as one-to-many:

```
MACHINES ||--o{ PRODUCTION_JOBS      (a machine runs many jobs)
MACHINES ||--o{ MAINTENANCE_TICKETS  (a machine raises many tickets)
MACHINES ||--o{ DOWNTIME_EVENTS      (a machine experiences many outages)
MACHINES }o..o{ OPERATORS            (soft link via shared production_line vocabulary)
```

`OPERATORS` are not hard-linked to a machine row — an operator is assigned to a
*line*, not a machine. Both `machines.production_line` and `operators.assigned_line`
draw from the same `production_line` enum, so they can be joined on line membership
(e.g. "who staffs the line this down machine sits on?") without a brittle FK.

## Relationships

| Parent   | Child                | FK column                    | On delete |
|----------|----------------------|------------------------------|-----------|
| machines | production_jobs      | `assigned_machine`           | CASCADE   |
| machines | maintenance_tickets  | `machine_id`                 | CASCADE   |
| machines | downtime_events      | `machine_id`                 | CASCADE   |

`CASCADE` keeps the dataset referentially clean: deleting a decommissioned machine
removes its dependent operational records rather than orphaning them. In the ORM,
`relationship(..., cascade="all, delete-orphan")` mirrors this at the session level.

## Indexes (and why)

| Index                              | Table               | Columns                      | Serves query |
|------------------------------------|---------------------|------------------------------|--------------|
| `ix_machines_line_status`          | machines            | (production_line, status)    | "what's down on Line-A?" |
| `ix_production_jobs_assigned_machine` | production_jobs  | (assigned_machine)           | join to machine / per-machine backlog |
| `ix_jobs_status_due`               | production_jobs     | (status, due_date)           | "pending jobs due soonest" |
| `ix_jobs_priority`                 | production_jobs     | (priority)                   | "critical jobs" |
| `ix_maintenance_tickets_machine_id`| maintenance_tickets | (machine_id)                 | per-machine ticket history |
| `ix_tickets_status_severity`       | maintenance_tickets | (status, severity)           | "open critical tickets" |
| `ix_downtime_events_machine_id`    | downtime_events     | (machine_id)                 | per-machine downtime |
| `ix_downtime_machine_start`        | downtime_events     | (machine_id, start_time)     | "downtime for machine X this week" |
| `ix_operators_line_shift`          | operators           | (assigned_line, shift)       | "operators on Line-A, night shift" |

Indexes are chosen to match the read patterns future MCP tools will issue, not
added speculatively.

## Constraints

- **Foreign keys** — every child references `machines.machine_id` with `ON DELETE CASCADE`.
- **Enums** — `production_line`, `machine_status`, `job_priority`, `job_status`,
  `ticket_severity`, `ticket_status`, `operator_shift` restrict columns to valid values.
- **Check constraints**
  - `machines`: `operating_hours >= 0`, `rpm >= 0`, `vibration >= 0`,
    `temperature BETWEEN -50 AND 300`.
  - `production_jobs`: `quantity > 0`.
  - `downtime_events`: `end_time IS NULL OR end_time >= start_time`
    (NULL end = ongoing outage).
- **Deterministic constraint names** via the `NAMING_CONVENTION` on `Base.metadata`
  so migrations are stable across environments.

## How future MCP servers will query this database

Module 2+ exposes read-only MCP tools that translate an operator's natural-language
question into safe, parameterized SQL over this schema. The indexes above exist to
make exactly those queries cheap. Representative tool-to-SQL mappings:

- `get_machine_status(line)` →
  `SELECT machine_id, machine_name, status, temperature, vibration, rpm
   FROM machines WHERE production_line = :line;` (uses `ix_machines_line_status`)
- `list_open_critical_tickets()` →
  `SELECT * FROM maintenance_tickets WHERE status = 'open' AND severity = 'critical'
   ORDER BY created_at DESC;` (uses `ix_tickets_status_severity`)
- `get_job_backlog(machine_id)` →
  `SELECT * FROM production_jobs WHERE assigned_machine = :id AND status = 'pending'
   ORDER BY due_date;` (uses `ix_production_jobs_assigned_machine`, `ix_jobs_status_due`)
- `machine_downtime(machine_id, since)` →
  `SELECT reason, start_time, end_time FROM downtime_events
   WHERE machine_id = :id AND start_time >= :since ORDER BY start_time DESC;`

Because enums store lowercase values, the MCP layer can pass user-facing strings
("open", "critical", "Line-A") straight through as bind parameters, and results
serialize to clean JSON with no name/value translation.

## Run instructions

```bash
# 1) start infra
docker compose up -d postgres qdrant

# 2) apply the schema
alembic upgrade head

# 3) seed realistic data (idempotent; --force to wipe & reseed)
python -m app.database.seed
```

## Testing

```bash
pytest -v tests/test_seed_data.py tests/test_factory_schema.py
```

- `test_seed_data.py` — asserts volumes (20/15/100/30/50), FK wiring, determinism.
- `test_factory_schema.py` — builds the schema on SQLite, seeds it, and verifies
  counts, foreign keys, enum storage, and relationship navigation.

## Expected database output

After `alembic upgrade head` and `python -m app.database.seed`:

```
packassist=# \dt
              List of relations
 Schema |        Name          | Type  |   Owner
--------+----------------------+-------+-----------
 public | alembic_version      | table | packassist
 public | downtime_events      | table | packassist
 public | machines             | table | packassist
 public | maintenance_tickets  | table | packassist
 public | operators            | table | packassist
 public | production_jobs      | table | packassist

packassist=# SELECT
  (SELECT count(*) FROM machines)            AS machines,
  (SELECT count(*) FROM operators)           AS operators,
  (SELECT count(*) FROM production_jobs)     AS jobs,
  (SELECT count(*) FROM maintenance_tickets) AS tickets,
  (SELECT count(*) FROM downtime_events)     AS downtime;
 machines | operators | jobs | tickets | downtime
----------+-----------+------+---------+----------
       20 |        15 |  100 |      30 |       50

packassist=# SELECT machine_name, production_line, status, temperature, rpm
             FROM machines LIMIT 3;
   machine_name  | production_line | status  | temperature | rpm
-----------------+-----------------+---------+-------------+------
 Flow Wrapper-01 | Line-C          | running |        78.4 | 2140
 Palletizer-02   | Line-A          | idle    |        31.2 |  120
 Capper-03       | Line-E          | running |        84.1 | 1890
```

(Exact sensor values are RNG-seeded and reproducible for seed=42.)

## Common mistakes this module avoids

- **Enum stores names, not values** — SQLAlchemy's default persists `RUNNING`, not
  `running`. `enum_column()` sets `values_callable` so the DB holds clean values.
- **Duplicate `CREATE TYPE`** — `production_line` is shared by two tables; the
  migration creates each enum type exactly once and columns use `create_type=False`.
- **Forgetting to import models before migrations** — `app/models/__init__.py`
  imports every model so `Base.metadata` is complete for autogenerate/`create_all`.
- **Non-reproducible seeds** — a fixed RNG seed makes demos and tests stable.
- **Orphaned records** — FKs use `ON DELETE CASCADE` instead of leaving dangling rows.
- **Invalid time ranges** — a check constraint blocks `end_time < start_time`.

## Git commit message

```
feat: Module 1 — normalized packaging-factory schema + seed data

Add SQLAlchemy 2 models for machines, operators, production_jobs,
maintenance_tickets and downtime_events with DB-backed enums, check
constraints, FKs (ON DELETE CASCADE) and read-pattern indexes. Include a
hand-authored Alembic migration (enum types created once, shared
production_line reused), a deterministic async seeder (20 machines, 15
operators, 100 jobs, 30 tickets, 50 downtime events), a Mermaid ERD, and
schema/seed tests. Enum columns persist values (not names) for clean MCP/JSON.
```
