# PackAssist — API Reference

Two surfaces: the **HTTP API** (FastAPI, consumed by the frontend) and the **MCP
tool catalog** (consumed by the agent / MCP clients). Interactive HTTP docs are
served at `/docs` (Swagger) and `/redoc` when `APP_ENV` is not `production`.

- [HTTP API](#http-api)
  - [GET /health](#get-health)
  - [GET /health/ready](#get-healthready)
  - [POST /chat](#post-chat)
  - [POST /chat/stream (SSE)](#post-chatstream-sse)
  - [Error model](#error-model)
- [MCP tool catalog](#mcp-tool-catalog)
- [Data types (DTOs & enums)](#data-types-dtos--enums)

---

## HTTP API

Base URL: `http://localhost:8000` (dev). All bodies are JSON.

### GET /health

Liveness. Always `200` while the process is up.

```json
{ "status": "healthy" }
```

### GET /health/ready

Readiness. Probes PostgreSQL and Qdrant. Returns **200** when both are up,
**503** when any dependency is down (body still parses).

```json
{ "status": "healthy", "postgres": "up", "qdrant": "up" }
```

### POST /chat

Run one conversational turn (request/response). Requires the agent to be
configured (a free `GROQ_API_KEY` by default).

**Request** — `ChatRequest`

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `message` | string | yes | Non-empty (min length 1) |
| `session_id` | string \| null | no | Omit to start a new conversation; pass back to continue |

```json
{ "message": "Is machine 5 going to fail?", "session_id": null }
```

**Response** — `ChatResponse`

| Field | Type | Notes |
|-------|------|-------|
| `session_id` | string | Reuse on the next turn |
| `answer` | string | Final natural-language answer |
| `tool_calls` | `ToolCallInfo[]` | `{ name, args }` the agent invoked, in order |
| `message_count` | int | Total messages retained in the session |

```json
{
  "session_id": "9fb76d1e85624f8e93e2ba40955e7fd6",
  "answer": "Machine 5 (Capper-05) is HIGH risk (p≈0.96). I recommend a work order.",
  "tool_calls": [{ "name": "predict_failure_risk", "args": { "machine_id": 5 } }],
  "message_count": 4
}
```

### POST /chat/stream (SSE)

Same request body as `/chat`. Returns `text/event-stream`: one JSON object per
`data:` line, terminated by `data: [DONE]`.

**Event types**

| `type` | Fields | Meaning |
|--------|--------|---------|
| `session` | `session_id` | Emitted first; the session id for this turn |
| `tool_call` | `name`, `args` | The agent decided to call a tool |
| `tool_result` | `status` (`success`\|`error`), `content` | Tool output — **truncated to 500 chars** |
| `answer` | `content` | The final answer text |
| `done` | `session_id`, `answer`, `message_count` | End of turn |
| `error` | `error`, `detail` | A domain/stream error mid-flight (200 already sent) |

```
data: {"type": "session", "session_id": "…"}
data: {"type": "tool_call", "name": "predict_failure_risk", "args": {"machine_id": 5}}
data: {"type": "tool_result", "status": "success", "content": "{\"risk_level\":\"high\",…}"}
data: {"type": "answer", "content": "Machine 5 is at high risk …"}
data: {"type": "done", "session_id": "…", "answer": "…", "message_count": 4}
data: [DONE]
```

> `tool_call` and `tool_result` events carry no shared id; clients pair them FIFO
> (the tools node executes calls in request order). The frontend does this in
> `services/toolResultParser.ts`.

### Error model

Domain errors are returned as a structured body by a central handler:

```json
{ "error": "MachineNotFoundError", "detail": "Machine 42 was not found." }
```

| Status | When |
|--------|------|
| `422` | Validation (e.g. empty `message`) — FastAPI standard body |
| `404` | `MachineNotFoundError`, `TicketNotFoundError` |
| `400` | Other `DomainError` subclasses |

Tool failures *inside* the agent do **not** fail the request — they become part
of the answer (and appear as `tool_result` with `status: "error"` in the stream).

---

## MCP tool catalog

Twelve capabilities across two MCP servers. The agent's in-process wrappers mirror
these contracts exactly. Enum-typed arguments constrain what the model can pass.

### Server: `packassist-machine-data` (reads + prediction)

| Tool | Arguments | Returns | Kind |
|------|-----------|---------|------|
| `get_machine_status` | `machine_id: int` | `MachineStatusDTO` | read |
| `get_machine_metrics` | `machine_id: int` | `MachineMetricsDTO` (with `alerts[]`) | read |
| `get_all_running_machines` | — | `RunningMachineDTO[]` | read |
| `get_job_queue` | `line: ProductionLine` | `JobQueueDTO` | read |
| `log_downtime` | `machine_id: int`, `reason: str` | `DowntimeLogDTO` | **write** |
| `predict_failure_risk` | `machine_id: int` | `FailureRiskDTO` | read (ML) |

### Server: `packassist-maintenance` (transactional writes)

| Tool | Arguments | Returns | Kind |
|------|-----------|---------|------|
| `create_work_order` | `machine_id: int`, `issue: str`, `severity: Severity = medium` | `TicketActionDTO` | **write** |
| `update_ticket` | `ticket_id: int`, `issue?`, `severity?`, `status?` | `TicketActionDTO` | **write** |
| `get_open_tickets` | `machine_id?: int` | `TicketDTO[]` | read |
| `close_ticket` | `ticket_id: int`, `resolution?: str` | `TicketActionDTO` | **write** |
| `assign_engineer` | `ticket_id: int`, `engineer: str` | `TicketActionDTO` | **write** (open → in_progress) |

Invalid ids raise a domain error the tool converts to an MCP `ToolError`
(e.g. `"Machine 9999 was not found."`).

---

## Data types (DTOs & enums)

### Enums

| Enum | Values |
|------|--------|
| `ProductionLine` | `Line-A`, `Line-B`, `Line-C`, `Line-D`, `Line-E` |
| `MachineStatus` | `running`, `idle`, `maintenance`, `down` |
| `JobPriority` | `low`, `medium`, `high`, `critical` |
| `JobStatus` | `pending`, `in_progress`, `completed`, `cancelled` |
| `Severity` | `low`, `medium`, `high`, `critical` |
| `TicketStatus` | `open`, `in_progress`, `resolved`, `closed` |
| `RiskLevel` | `low`, `medium`, `high` |

### Selected DTOs

```jsonc
// MachineStatusDTO
{ "machine_id": 1, "machine_name": "Cartoner-01", "production_line": "Line-C",
  "status": "running", "operating_hours": 5538.6, "last_service_date": "2025-08-31" }

// MachineMetricsDTO
{ "machine_id": 1, "machine_name": "Cartoner-01", "status": "running",
  "temperature": 60.2, "vibration": 2.11, "rpm": 1156, "operating_hours": 5538.6,
  "alerts": [] }

// FailureRiskDTO
{ "machine_id": 5, "machine_name": "Capper-05", "failure_probability": 0.9557,
  "risk_level": "high", "top_factors": ["vibration_wear", "temperature", "vibration"],
  "recommendation": "High risk: create a maintenance work order now …",
  "model_accuracy": 0.793 }

// TicketDTO (inside TicketActionDTO as { "ticket": …, "message": … })
{ "ticket_id": 31, "machine_id": 5, "issue": "Overheating …", "severity": "high",
  "status": "open", "assigned_engineer": null,
  "created_at": "2026-07-04T13:13:58Z", "updated_at": "2026-07-04T13:13:58Z" }

// RetrievedChunk (search_manuals)
{ "text": "### Fault E-205: Glue temperature out of range …", "source": "cartoner_cx200.md",
  "machine_type": "Cartoner", "model": "CX-200",
  "section": "Troubleshooting > Fault E-205: Glue temperature out of range",
  "chunk_index": 12, "score": 0.83 }
```

Full definitions live in `app/schemas/`. Enum fields serialize to their string
**values** (e.g. `"running"`, `"Line-A"`), which is what the LLM and JSON
consumers receive.
