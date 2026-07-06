# Module 4 — Maintenance MCP Server

A second MCP server that lets the AI *act* on the factory: it manages the full
lifecycle of maintenance work orders (tickets) in PostgreSQL. Every state change
runs inside a database transaction.

## Tools

| Tool | Params | Effect | Kind |
|------|--------|--------|------|
| `create_work_order` | `machine_id, issue, severity?` | insert an OPEN ticket (validates machine) | write |
| `update_ticket` | `ticket_id, issue?, severity?, status?` | partial re-triage | write |
| `get_open_tickets` | `machine_id?` | list open/in-progress tickets | read |
| `close_ticket` | `ticket_id, resolution?` | set status = CLOSED | write |
| `assign_engineer` | `ticket_id, engineer` | set engineer; OPEN → IN_PROGRESS | write |

Enum params (`severity`, `status`) are typed with the domain enums, so the tool
schema constrains them to valid values the LLM cannot violate.

## Project structure (added in Module 4)

```
app/
├── mcp_server/
│   ├── maintenance_server.py            # 2nd FastMCP server (separate from Machine Data)
│   ├── context.py                       # + MaintenanceContext
│   └── tools/maintenance_tools.py       # the 5 tools (protocol adapter)
├── services/
│   ├── maintenance_service.py           # transactional work-order logic
│   └── exceptions.py                    # + TicketNotFoundError
├── repositories/maintenance_repository.py
└── schemas/maintenance.py               # TicketDTO, TicketActionDTO
alembic/versions/
└── 0002_add_assigned_engineer.py        # schema change for assignment
tests/
├── test_maintenance_service.py          # async transactional tests (7)
└── test_maintenance_server.py           # tool-registration tests (4)
```

## Schema change (migration 0002)

`assign_engineer` needs somewhere to record the engineer, so Module 4 adds a
nullable `assigned_engineer VARCHAR(120)` column to `maintenance_tickets` plus an
index for "tickets for engineer X". It is a name string rather than an FK because
maintenance engineers are not yet modelled as a table (a future migration can
promote it). The column is nullable with no default, so the migration applies to
the already-seeded table without a rewrite:

```bash
alembic upgrade head          # applies 0002 on top of 0001
```

## Transactions — where and why

Each write method opens one session and commits once, so multi-step changes are
atomic and the session context manager rolls back on any error:

```python
async def create_work_order(self, machine_id, issue, severity=Severity.MEDIUM):
    async with self._session_factory() as session:
        if await MachineRepository(session).get_by_id(machine_id) is None:
            raise MachineNotFoundError(machine_id)      # nothing written
        ticket = await MaintenanceRepository(session).add(MaintenanceTicket(...))
        await session.commit()                          # single atomic commit
        await session.refresh(ticket)                   # load server timestamps
        return self._action(ticket, "...")
```

`assign_engineer` is the clearest example of a transaction guarding an invariant:
it sets the engineer **and** flips OPEN → IN_PROGRESS together, so the ticket can
never be seen as "assigned but still open". Reads (`get_open_tickets`) take no
transaction. A test asserts that a `create_work_order` for a non-existent machine
leaves the row count unchanged (rollback verified).

## How this differs from the Machine Data MCP server (Module 2)

| Aspect | Machine Data server (M2) | Maintenance server (M4) |
|--------|--------------------------|--------------------------|
| Primary intent | **Read** telemetry & status (observe) | **Write** work-order actions (act) |
| DB operations | mostly `SELECT`; one write (`log_downtime`) | mostly `INSERT`/`UPDATE` |
| Transactions | minimal (reads) | every action is a single committed transaction |
| Failure risk | low (read) | high (state change) → strict validation + rollback |
| Invariants enforced | few | e.g. assign ⇒ in-progress; create validates machine |
| Why a separate server | — | so write tools can be granted, audited, and rate-limited independently of read tools; smaller blast radius; clearer least-privilege boundary for the agent |

Both servers share the *same* clean layering (tool → service → repository → DB)
and the same lifespan-managed connection pattern, so the split adds a security/
operational boundary without duplicating architecture. The service and repository
layers are reused, not forked.

## Example work-order lifecycle (real output)

```
create_work_order(5, "Overheating...", HIGH)  -> ticket 31, status "open", engineer null
assign_engineer(31, "Dana Okafor")            -> status "in_progress", engineer "Dana Okafor"
update_ticket(31, severity=critical)          -> severity "critical"
get_open_tickets(machine_id=5)                -> includes ticket 31
close_ticket(31, resolution="Replaced ...")   -> status "closed"
```

`create_work_order` response:
```json
{
  "ticket": {
    "ticket_id": 31, "machine_id": 5,
    "issue": "Overheating: temp 84.9C, vibration high",
    "severity": "high", "status": "open", "assigned_engineer": null,
    "created_at": "2026-07-04T13:13:58", "updated_at": "2026-07-04T13:13:58"
  },
  "message": "Work order 31 created for machine 5 (severity high)."
}
```

`assign_engineer(31, "Dana Okafor")` response (note the auto status change):
```json
{
  "ticket": { "ticket_id": 31, "status": "in_progress",
              "assigned_engineer": "Dana Okafor", "...": "..." },
  "message": "Engineer 'Dana Okafor' assigned to ticket 31 (status in_progress)."
}
```

A missing ticket/machine returns a clean MCP tool error, e.g.
`Maintenance ticket 999 was not found.`

## Testing instructions

Unit / integration (no server, no PostgreSQL — in-memory aiosqlite):

```bash
pip install -r requirements.txt
pytest -v tests/test_maintenance_service.py tests/test_maintenance_server.py
```

- `test_maintenance_service.py` (7): create + persist, rollback on unknown
  machine, partial update, assign⇒in-progress, close, open-list excludes closed,
  not-found errors.
- `test_maintenance_server.py` (4): all five tools registered, Context hidden,
  parameters, descriptions present.

Interactive against a real database:

```bash
docker compose up -d postgres qdrant
alembic upgrade head            # includes migration 0002
python -m app.database.seed
mcp dev app/mcp_server/maintenance_server.py     # MCP Inspector UI
```

In the Inspector, call `create_work_order` (machine_id=5, issue="Overheating",
severity="high"), then `assign_engineer`, `update_ticket`, `get_open_tickets`,
and `close_ticket`, watching the ticket state change. Verify persistence in psql:

```sql
SELECT ticket_id, machine_id, status, severity, assigned_engineer
FROM maintenance_tickets ORDER BY ticket_id DESC LIMIT 5;
```

## How LangGraph uses both servers (Module 6+)

The agent connects to *both* MCP servers at once via `MultiServerMCPClient`
(`machine_data` + `maintenance`). A single request — "machine 5 is overheating,
open a critical work order and assign it to Dana" — becomes: `get_machine_metrics(5)`
(read, M2) → `search_manuals("overheating")` (M3) → `create_work_order(5, ...)`
and `assign_engineer(...)` (write, M4). The read/write split lets the agent (and
its guardrails) treat observation and action differently.

## Git commit message

```
feat: Module 4 — Maintenance MCP server (transactional work orders)

Add a second FastMCP server exposing create_work_order, update_ticket,
get_open_tickets, close_ticket and assign_engineer over PostgreSQL. Each
write runs in a single committed transaction with validation and rollback;
assign_engineer enforces the open->in-progress invariant. Add
MaintenanceService, MaintenanceRepository, TicketDTO/TicketActionDTO,
TicketNotFoundError, and Alembic migration 0002 (assigned_engineer column +
index). Include async transactional tests and MCP registration tests.
```
