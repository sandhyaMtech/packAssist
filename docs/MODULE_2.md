# Module 2 — Machine Data MCP Server

Exposes the packaging-factory database (Module 1) as **Model Context Protocol**
tools using the official MCP Python SDK (`mcp` / FastMCP). An LLM agent
(LangGraph, Module 4+) or the MCP Inspector can call these tools to read live
machine data and log downtime.

## Layering (tool → service → repository → DB)

Strict separation of concerns; dependencies point one way only:

```
app/mcp_server/tools/machine_tools.py   TOOL LAYER
  - declares MCP tool signatures + LLM-facing descriptions
  - resolves the service, maps DomainError -> ToolError
        │ calls
        v
app/services/machine_service.py         SERVICE LAYER
  - owns transactions, business rules (alert thresholds, mark-down-on-downtime)
  - maps ORM rows -> DTOs (app/schemas/machine.py)
        │ calls
        v
app/repositories/*.py                   DATABASE (DATA-ACCESS) LAYER
  - the only place that issues SQL against the ORM models
        │ uses
        v
app/models + app/database (PostgreSQL, async SQLAlchemy 2)
```

The tool layer has no SQL; the service layer has no MCP imports; the repositories
have no business rules. Each layer is unit-testable in isolation.

## Project structure (added in Module 2)

```
app/
├── mcp_server/                       # named to avoid shadowing the `mcp` SDK
│   ├── __init__.py
│   ├── server.py                     # FastMCP init, lifespan, entrypoint
│   ├── context.py                    # typed lifespan context (holds the service)
│   └── tools/
│       ├── __init__.py
│       └── machine_tools.py          # the 5 tools (protocol adapter)
├── services/
│   ├── machine_service.py            # application logic + transactions
│   └── exceptions.py                 # DomainError / MachineNotFoundError
├── repositories/
│   ├── __init__.py
│   ├── machine_repository.py
│   ├── job_repository.py
│   └── downtime_repository.py
└── schemas/
    └── machine.py                    # Pydantic v2 DTOs (tool response contract)
tests/
├── test_machine_service.py           # async service tests on aiosqlite (7)
└── test_mcp_server.py                # tool-registration/schema tests (5)
```

## The five tools

| Tool | Params | Returns | Kind |
|------|--------|---------|------|
| `get_machine_status` | `machine_id: int` | machine snapshot | read |
| `get_machine_metrics` | `machine_id: int` | sensor telemetry + `alerts[]` | read |
| `get_all_running_machines` | – | list of running machines | read |
| `get_job_queue` | `line: ProductionLine` | priority-ordered job queue | read |
| `log_downtime` | `machine_id: int, reason: str` | created event + confirmation | **write** |

`line` is typed as the `ProductionLine` enum, so the tool's JSON schema constrains
it to `Line-A … Line-E` — the LLM cannot invent an invalid line. Unknown machine
ids raise `MachineNotFoundError`, which the tool layer converts into a clean MCP
`ToolError` the agent can read and recover from.

## Server initialization

`app/mcp_server/server.py` builds a `FastMCP` instance with server `instructions`
(read by the client for high-level guidance) and a **lifespan** that owns the
database connection for the server's lifetime:

```python
@asynccontextmanager
async def lifespan(server: FastMCP) -> AsyncIterator[ServerContext]:
    configure_logging(...)
    database = get_database()
    database.connect()                       # open pool once, on startup
    try:
        yield ServerContext(machine_service=MachineService(database.session_factory))
    finally:
        await database.disconnect()          # dispose pool on shutdown

def create_mcp_server() -> FastMCP:
    server = FastMCP("packassist-machine-data", instructions=INSTRUCTIONS, lifespan=lifespan)
    register_machine_tools(server)
    return server

mcp = create_mcp_server()                    # discovered by `mcp run` / `mcp dev`
```

Each tool obtains the pre-built, connection-pooled service from the lifespan
context (`ctx.request_context.lifespan_context`) instead of constructing one per
call. The injected `Context` parameter is automatically excluded from the tool's
public schema, so the LLM never sees it.

## Tool registration

Registration is isolated in `register_machine_tools(server)` (tool layer) rather
than in `server.py`, so the protocol surface is defined in one place and the
server module stays about wiring:

```python
def register_machine_tools(mcp: FastMCP) -> None:
    @mcp.tool()
    async def get_machine_status(machine_id: int, ctx: Context) -> MachineStatusDTO:
        """Get the current operational status of a single machine. ..."""
        try:
            return await _service(ctx).get_machine_status(machine_id)
        except DomainError as exc:
            raise ToolError(str(exc)) from exc
    # ... four more tools
```

## Testing with the MCP Inspector

The Inspector is a browser UI that connects to the server over stdio and lets you
call tools interactively.

```bash
# 1) start the database and apply schema + seed (Modules 0/1)
docker compose up -d postgres qdrant
alembic upgrade head
python -m app.database.seed

# 2) launch the server under the Inspector (installed via mcp[cli])
mcp dev app/mcp_server/server.py
```

The command prints a local URL (e.g. `http://localhost:6274`). Open it, click a
tool under **Tools**, fill in the arguments, and run it. You should see the five
tools listed and each returning structured JSON.

Run headless over stdio instead with:

```bash
mcp run app/mcp_server/server.py     # or:  python -m app.mcp_server.server
```

## Example requests

MCP `tools/call` request payloads (what the client/agent sends):

```json
{ "name": "get_machine_status", "arguments": { "machine_id": 1 } }
```
```json
{ "name": "get_job_queue", "arguments": { "line": "Line-A" } }
```
```json
{ "name": "log_downtime",
  "arguments": { "machine_id": 3, "reason": "Bearing seizure on main drive" } }
```

## Example responses

Real output produced by the service against the seed=42 dataset (structured
content of the tool result):

`get_machine_status(1)`
```json
{
  "machine_id": 1,
  "machine_name": "Cartoner-01",
  "production_line": "Line-C",
  "status": "running",
  "operating_hours": 5538.6,
  "last_service_date": "2025-08-31"
}
```

`get_machine_metrics(1)`
```json
{
  "machine_id": 1,
  "machine_name": "Cartoner-01",
  "status": "running",
  "temperature": 60.2,
  "vibration": 2.11,
  "rpm": 1156,
  "operating_hours": 5538.6,
  "alerts": []
}
```

`get_all_running_machines()` (2 of 11)
```json
[
  { "machine_id": 1, "machine_name": "Cartoner-01", "production_line": "Line-C",
    "temperature": 60.2, "vibration": 2.11, "rpm": 1156 },
  { "machine_id": 5, "machine_name": "Capper-05", "production_line": "Line-C",
    "temperature": 84.9, "vibration": 5.88, "rpm": 2996 }
]
```

`get_job_queue("Line-A")` (count=11, first 2 jobs — note critical/high first)
```json
{
  "line": "Line-A",
  "count": 11,
  "jobs": [
    { "job_id": 71, "product": "Juice Carton 1L", "quantity": 42200,
      "priority": "high", "status": "pending", "due_date": "2026-06-25",
      "assigned_machine": 14 },
    { "job_id": 34, "product": "Coffee Bag 250g", "quantity": 29500,
      "priority": "high", "status": "in_progress", "due_date": "2026-06-27",
      "assigned_machine": 7 }
  ]
}
```

`log_downtime(3, "Bearing seizure on main drive")`
```json
{
  "event_id": 51,
  "machine_id": 3,
  "reason": "Bearing seizure on main drive",
  "start_time": "2026-07-04T12:17:01.907857Z",
  "machine_status": "down",
  "message": "Downtime event 51 opened for machine 3; status set to 'down'."
}
```

An unknown id (e.g. `get_machine_status(9999)`) returns an MCP tool error:
`Machine 9999 was not found.`

## How LangGraph will use these tools later (Module 4+)

LangGraph's ReAct-style agent will consume this server through the MCP adapter
(`langchain-mcp-adapters`), which converts each MCP tool into a LangChain tool
automatically:

```python
from langchain_mcp_adapters.client import MultiServerMCPClient

client = MultiServerMCPClient({
    "machine_data": {
        "command": "python",
        "args": ["-m", "app.mcp_server.server"],
        "transport": "stdio",
    }
})
tools = await client.get_tools()          # -> 5 LangChain tools
agent = create_react_agent(model, tools)  # LangGraph binds them to the LLM
```

At run time the flow is:

1. Operator asks: *"Why is Line-A behind and what's overheating?"*
2. The LLM plans and calls `get_job_queue("Line-A")` and
   `get_all_running_machines()` (the enum-constrained `line` arg keeps calls valid).
3. MCP returns structured JSON; LangGraph appends it as tool messages.
4. The LLM reasons over the results, possibly calls `get_machine_metrics(5)` to
   confirm the overheating machine, and answers — or calls `log_downtime(...)` to
   act. Because tool descriptions and the `alerts[]` field are written for an LLM,
   little glue code is needed.

The clean tool/service/repository split means Module 4 only wires the transport;
no business logic leaks into the agent.

## Run & test

```bash
pip install -r requirements.txt          # now includes mcp[cli]
pytest -v tests/test_machine_service.py tests/test_mcp_server.py
mcp dev app/mcp_server/server.py         # interactive Inspector
```

## Dependency note

Adding the MCP SDK required aligning versions: `mcp 1.28` needs `pydantic>=2.11`
and `starlette>=0.48`, so FastAPI was bumped to `0.139` and Pydantic to `2.13`.
All prior modules' tests still pass under the upgraded stack.

## Git commit message

```
feat: Module 2 — Machine Data MCP server (FastMCP) over factory DB

Expose five MCP tools (get_machine_status, get_machine_metrics,
get_all_running_machines, get_job_queue, log_downtime) built on the official
MCP Python SDK, with strict tool/service/repository layering. Add async
repositories, MachineService (transactions, alert thresholds, mark-down-on-
downtime), Pydantic DTOs, a lifespan-managed DB connection, and domain->tool
error mapping. Include async service tests (aiosqlite) and MCP registration
tests. Align deps for the SDK (fastapi 0.139, pydantic 2.13).
```
