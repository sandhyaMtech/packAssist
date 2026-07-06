# PackAssist — Architecture

This document explains the system design end to end: the high-level topology, the
request lifecycle (sequence diagram), every significant architectural decision and
its rationale, and why the two headline technologies — **MCP** and **LangGraph** —
were chosen. It closes with how predictive maintenance folds into the agent and how
the whole thing maps to real enterprise manufacturing software.

- [1. Design principles](#1-design-principles)
- [2. High-level architecture](#2-high-level-architecture)
- [3. Layered dependencies](#3-layered-dependencies)
- [4. Request sequence (Operator → Response)](#4-request-sequence-operator--response)
- [5. Component responsibilities](#5-component-responsibilities)
- [6. Architectural decisions (and why)](#6-architectural-decisions-and-why)
- [7. Why MCP?](#7-why-mcp)
- [8. Why LangGraph?](#8-why-langgraph)
- [9. How predictive maintenance integrates into the agent](#9-how-predictive-maintenance-integrates-into-the-agent)
- [10. Alignment with enterprise manufacturing software](#10-alignment-with-enterprise-manufacturing-software)

---

## 1. Design principles

PackAssist follows **Clean / Hexagonal Architecture**. Dependencies point strictly
inward:

```
Transports (FastAPI, MCP servers, Agent tools)
        │  depend on
        ▼
Application services  (business rules, transactions, DTO mapping)
        │  depend on
        ▼
Repositories  →  ORM models  →  PostgreSQL / Qdrant / ML artifact
```

Three rules hold everywhere in the codebase and are the backbone of the design:

1. **Adapters contain no business logic.** MCP tools and HTTP endpoints only
   translate protocol ↔ service call and map domain errors.
2. **Services contain no protocol knowledge.** No `MachineService` imports FastAPI
   or `mcp`; they are reusable across every transport and trivially unit-testable.
3. **Only repositories issue SQL.** Persistence details never leak upward.

The payoff: a **single core of services + repositories is exposed through four
transports** — two MCP servers, the in-process LangGraph agent, and the FastAPI
chat API — with zero duplicated business logic.

---

## 2. High-level architecture

```mermaid
flowchart TB
    subgraph Client["React Operator Console (Module 8)"]
        UI["Operations Console · Copilot · History"]
    end

    subgraph API["FastAPI Backend (Modules 0 & 7)"]
        REST["/health · /chat · /chat/stream (SSE)"]
        ERR["Structured domain-error handlers"]
        CHATSVC["ChatService + SessionStore"]
    end

    subgraph Agent["LangGraph Agent (Module 6)"]
        GRAPH["StateGraph: agent &lt;-&gt; tools loop"]
        ROUTE["conditional edge + max-iteration guard"]
        LLM["Claude (tool-calling LLM)"]
    end

    subgraph MCP["MCP Servers (Modules 2, 4, 5)"]
        MD["packassist-machine-data<br/>get_machine_status/metrics,<br/>running, job_queue, log_downtime,<br/>predict_failure_risk"]
        MT["packassist-maintenance<br/>create/update/close/assign,<br/>get_open_tickets"]
    end

    subgraph Services["Application Services"]
        MS["MachineService"]
        MTS["MaintenanceService"]
        KS["KnowledgeService"]
        PS["PredictionService"]
        REPO["Repositories"]
    end

    subgraph Data["Infrastructure"]
        PG[("PostgreSQL<br/>machines · jobs · tickets · downtime · operators")]
        QD[("Qdrant<br/>manual chunk embeddings")]
        ML["RandomForest<br/>failure_model.joblib"]
        GW["LiveSensorGateway<br/>(PLC/historian seam)"]
    end

    UI -->|HTTP + SSE| REST
    REST --> CHATSVC --> GRAPH
    GRAPH <--> LLM
    GRAPH -->|in-process tools (default)<br/>OR stdio via mcp_client| MCP
    MD --> MS
    MD --> PS
    MT --> MTS
    KS -->|embed + search| QD
    MS --> REPO
    MTS --> REPO
    PS --> REPO
    PS --> GW
    PS -->|predict_proba| ML
    REPO --> PG
```

> The agent reaches the same tools two ways: **in-process** wrappers
> (`app/agent/tools.py`, default — fast, hermetic, used by the Chat API) or the
> **stdio MCP transport** (`app/agent/mcp_client.py`) that launches the servers as
> independent processes. The graph and prompts are identical either way; the MCP
> boundary is the seam.

Standalone diagram source: [`architecture.mermaid`](architecture.mermaid). The
compiled agent graph is in [`agent_graph.mermaid`](agent_graph.mermaid); the
database ERD in [`erd.mermaid`](erd.mermaid).

---

## 3. Layered dependencies

```mermaid
flowchart LR
    subgraph T["Transport / adapters"]
        A1["FastAPI endpoints"]
        A2["MCP tool functions"]
        A3["Agent tool wrappers"]
    end
    subgraph S["Application services"]
        S1["Machine / Maintenance / Knowledge / Prediction"]
    end
    subgraph R["Repositories"]
        R1["Machine / Job / Downtime / Maintenance repos"]
    end
    subgraph I["Infrastructure"]
        I1["ORM models"]
        I2["PostgreSQL"]
        I3["Qdrant"]
        I4["ML artifact"]
    end
    A1 --> S1
    A2 --> S1
    A3 --> S1
    S1 --> R1
    R1 --> I1 --> I2
    S1 -.RAG.-> I3
    S1 -.inference.-> I4
```

Everything above the service line is a swappable adapter; everything below is a
swappable infrastructure detail (interfaces: the `Embedder` and `ChatModel`
protocols, the `Database` handle, the repository classes).

---

## 4. Request sequence (Operator → Response)

The canonical multi-tool request — *"Machine 5 is overheating; will it fail, what
does the manual say, and open a ticket if needed?"* — flows through every layer:

```mermaid
sequenceDiagram
    autonumber
    actor Operator
    participant UI as React Console
    participant API as FastAPI /chat/stream
    participant Chat as ChatService
    participant Graph as LangGraph Agent
    participant LLM as Claude (LLM)
    participant MCP as MCP Tool Layer
    participant Svc as Services
    participant PG as PostgreSQL
    participant QD as Qdrant
    participant ML as ML Model

    Operator->>UI: Ask question
    UI->>API: POST /chat/stream {message, session_id?}
    API->>Chat: stream_chat(message, session_id)
    Chat->>Graph: ainvoke({messages: history + [Human]})

    rect rgb(238,242,255)
    note over Graph,ML: Loop 1 — PREDICT
    Graph->>LLM: plan next step (tools bound)
    LLM-->>Graph: tool_call predict_failure_risk(5)
    Graph->>MCP: execute predict_failure_risk
    MCP->>Svc: PredictionService.predict_failure_risk(5)
    Svc->>PG: SELECT machine 5 (sensors)
    Svc->>ML: predict_proba(features)
    ML-->>Svc: p(failure)=0.95 → HIGH
    Svc-->>Graph: FailureRiskDTO (ToolMessage)
    end

    rect rgb(236,253,245)
    note over Graph,QD: Loop 2 — RETRIEVE (RAG)
    Graph->>LLM: reconsider with result
    LLM-->>Graph: tool_call search_manuals("overheating")
    Graph->>MCP: execute search_manuals
    MCP->>Svc: KnowledgeService.search_manuals(...)
    Svc->>QD: embed query + cosine search
    QD-->>Svc: top-k manual chunks + scores
    Svc-->>Graph: RetrievedChunk[] (ToolMessage)
    end

    rect rgb(254,242,242)
    note over Graph,PG: Loop 3 — ACT (write)
    Graph->>LLM: reconsider
    LLM-->>Graph: tool_call create_work_order(5, ..., high)
    Graph->>MCP: execute create_work_order
    MCP->>Svc: MaintenanceService.create_work_order(...)
    Svc->>PG: BEGIN · validate machine · INSERT ticket · COMMIT
    PG-->>Svc: ticket 31 (open)
    Svc-->>Graph: TicketActionDTO (ToolMessage)
    end

    Graph->>LLM: reconsider (no more tools needed)
    LLM-->>Graph: final grounded answer
    Graph-->>Chat: messages (answer + tool trace)
    Chat-->>API: SSE events (tool_call / tool_result / answer / done)
    API-->>UI: text/event-stream
    UI-->>Operator: Streamed answer + tool timeline
```

Key properties visible in the sequence:

- **The LLM never touches the database.** It only emits tool calls; the MCP/service
  layers perform all I/O and return typed DTOs.
- **Every write is one transaction.** `create_work_order` validates then commits
  atomically; a failure rolls back, leaving no half-written ticket.
- **Reads and writes cross different MCP servers** — observation and action are
  separately governable.
- **The stream surfaces reasoning**, not just the final answer: each `tool_call`
  and `tool_result` is emitted live for the UI timeline.

Standalone diagram source: [`sequence.mermaid`](sequence.mermaid).

---

## 5. Component responsibilities

| Layer | Module(s) | Responsibility |
|-------|-----------|----------------|
| React console | 8 | Operator UX; streams the agent; derives console cards from tool results |
| FastAPI API | 0, 7 | HTTP surface, SSE streaming, session threading, structured error mapping |
| LangGraph agent | 6 | Plans/executes tool calls in an `agent ↔ tools` loop; error recovery; loop guard |
| MCP servers | 2, 4, 5 | Protocol adapters exposing tools; read/write least-privilege split |
| Services | 2, 4, 5, 3 | Business rules, transactions, DTO mapping — reused by every transport |
| Repositories | 1+ | The only SQL; intention-revealing query methods |
| RAG pipeline | 3 | Load → split → embed → upsert; embed query → cosine search |
| ML pipeline | 5 | Synthetic dataset → clean/engineer → RandomForest → joblib artifact |
| Data | 0, 1 | PostgreSQL (async SQLAlchemy 2), Qdrant, model artifact |

---

## 6. Architectural decisions (and why)

Each decision is stated as **what** was chosen and **why**, with the trade-off
acknowledged.

**D1 — Clean/Hexagonal layering.** *Why:* keeps business logic transport-agnostic
so the same services back MCP, the agent, and HTTP; makes every layer unit-testable
in isolation. *Trade-off:* more files/indirection than a flat app — justified for an
"enterprise" reference.

**D2 — Two separate MCP servers (read vs write).** Machine-Data (reads + predict)
and Maintenance (writes) are distinct servers. *Why:* least privilege and a smaller
blast radius — write tools can be granted, audited and rate-limited independently of
read tools; clearer security boundary for the agent. *Trade-off:* two lifespans to
run — mitigated by sharing the same service/repository core.

**D3 — In-process agent tools by default, MCP transport optional.** The Chat API
wires services directly into LangChain tools (`build_tools`); `mcp_client.py` can
instead load the tools over stdio. *Why:* in-process is fast and hermetic for tests
and single-node deploys; the MCP transport enables independent process scaling
without changing the graph. *Trade-off:* two tool-loading paths to keep in sync —
addressed by mirroring contracts exactly (12 agent tools ↔ 11 MCP tools + RAG).

**D4 — Database-backed enums storing *values*, not names.** `enum_column()` sets
`values_callable` so PostgreSQL holds `running` / `Line-A`, not `RUNNING` /
`LINE_A`. *Why:* clean SQL and JSON; the LLM can pass user-facing strings straight
through as bind parameters. *Trade-off:* a small custom column helper — centralized
in one place (`app/models/types.py`).

**D5 — Shared `production_line` enum instead of a lookup table.** Machines and
operators reference the same vocabulary; the migration creates the type once
(`create_type=False` on columns). *Why:* avoids a brittle FK for a soft, by-line
association while keeping integrity. *Trade-off:* promoting lines to a table later is
a migration — the enum is the natural seam.

**D6 — Service layer owns transactions; repositories only flush.** Writes open one
session and commit once; repositories `add`/`flush`/`refresh` but never commit.
*Why:* multi-step invariants (e.g. `assign_engineer` sets engineer *and* flips
OPEN→IN_PROGRESS) stay atomic; the session context manager rolls back on error.
*Trade-off:* services must be transaction-aware — which is exactly where that
concern belongs.

**D7 — DTOs (Pydantic) decoupled from ORM models.** Tools/endpoints return DTOs via
`model_validate`. *Why:* a stable, serializable, LLM-friendly contract that never
leaks ORM internals or lazy relationships. *Trade-off:* mapping boilerplate — worth
it for contract stability.

**D8 — Protocols for the heavy dependencies (`Embedder`, `ChatModel`).** Retriever
and graph depend on interfaces, not on torch or a provider SDK. *Why:* the full
suite runs with a fake embedder and a scripted LLM — no GPU, model download, or API
key. *Trade-off:* an extra abstraction — pays for itself in test speed and hermetic
CI.

**D9 — Async SQLAlchemy 2 + asyncpg, one `Database` handle.** Opened once by the
FastAPI/MCP lifespan, disposed on shutdown; `pool_pre_ping` recycles stale
connections. *Why:* non-blocking I/O under concurrency; deterministic lifecycle;
health probes without leaking client details. *Trade-off:* async ORM ergonomics —
contained in repositories.

**D10 — Synchronous RAG offloaded to a worker thread in the agent tool.**
`search_manuals` (CPU-bound embedding + Qdrant) runs via `anyio.to_thread`. *Why:*
never block the asyncio event loop that serves the API. *Trade-off:* a thread hop —
negligible versus blocking.

**D11 — Hand-authored Alembic migrations.** Enum types are created explicitly once;
autogenerate is available but migrations are curated. *Why:* deterministic
constraint names and enum handling that autogenerate gets wrong for shared types.
*Trade-off:* manual authoring — but stable across environments.

**D12 — SSE for streaming (not WebSockets).** `/chat/stream` emits `data:` frames;
the client reads them via `fetch` + `ReadableStream`. *Why:* one-way server→client
streaming fits HTTP/SSE perfectly, is proxy-friendly, and needs no extra protocol.
*Trade-off:* no client→server mid-stream channel — not needed here.

**D13 — Vite dev proxy instead of backend CORS.** The backend ships no CORS
middleware; the frontend uses relative paths proxied to `:8000`. *Why:* keeps the
backend untouched and same-origin in production. *Trade-off:* a proxy config — a
frontend concern, not a backend change.

**D14 — `requirements.txt` (pinned) over Poetry.** *Why:* the most transparent,
Docker-cache-friendly, reproducible option for a containerized service — `pip
install -r` caches cleanly with no extra tooling in the image. Tooling config
(ruff/black/mypy) still lives in `pyproject.toml`. *Trade-off:* manual pinning —
which also surfaced and fixed a real `httpx`/`mcp` conflict.

**D15 — Reproducible synthetic data (seed = 42).** Both the factory seeder and the
ML dataset are seeded. *Why:* demos, tests and screenshots are stable and
comparable. *Trade-off:* synthetic ≠ real — acceptable and clearly labelled for a
portfolio system.

---

## 7. Why MCP?

**Model Context Protocol** is the boundary between the agent and the plant's
capabilities. It was chosen over ad-hoc function calling for reasons that matter at
enterprise scale:

- **A standard, discoverable tool contract.** Each tool declares a typed schema and
  an LLM-facing description. Enum-typed arguments (`ProductionLine`, `Severity`)
  constrain what the model can pass — *it cannot invent an invalid line or
  severity.* The client discovers tools at runtime; no hard-coding.
- **A real security and governance boundary.** Splitting reads (Machine-Data) from
  writes (Maintenance) into separate servers means action tools can be granted,
  audited, and rate-limited independently of observation tools — the least-privilege
  posture enterprises require before letting an agent *act* on production systems.
- **Process isolation and independent scaling.** MCP servers run as their own
  processes over stdio (or another transport). A read-heavy telemetry server and a
  transactional write server can be deployed, scaled, and secured separately.
- **Reusability across clients.** The same servers work with the LangGraph agent,
  the MCP Inspector, or any MCP-capable client — the tools are not welded to one
  application.
- **Clean layering falls out naturally.** MCP tools are thin protocol adapters over
  the service layer, which keeps business logic out of the agent entirely.

In short, MCP turns "the model can call some functions" into "the plant exposes a
governed, typed, independently-deployable capability surface." That is the
difference between a demo and an enterprise integration.

---

## 8. Why LangGraph?

The orchestration problem is: *given a question, decide which tools to call, in
what order, react to their results, chain writes when needed, recover from errors,
and stop.* LangGraph was chosen because it models this as an explicit, inspectable
**state graph** rather than hidden control flow:

- **Explicit `agent ↔ tools` loop with a conditional edge.** After the LLM speaks,
  a routing function sends execution to the `tools` node if there are tool calls,
  else to `END`. Multi-step plans (predict → look up manual → open work order)
  *emerge* from the loop without hard-coded flow.
- **Reducer-managed state.** The whole decision context is one message list with an
  `add_messages` reducer; nodes return only what they produced. This keeps the graph
  simple and makes it trivial to attach a **checkpointer** later for durable memory
  and human-in-the-loop approval before writes.
- **Centralized, robust error handling.** Every tool error is caught in the `tools`
  node and returned as an error `ToolMessage`, so a failure becomes *data the model
  reacts to*, never a crashed request. A `max_iterations` guard plus LangGraph's
  `recursion_limit` bound runaway loops.
- **Provider- and transport-agnostic.** The graph depends on a small `ChatModel`
  protocol (Claude in prod, a scripted model in tests) and on tools that can be
  in-process or MCP-backed. The same graph runs in all configurations.
- **Observability and streaming.** `astream(..., stream_mode="updates")` exposes
  each step, which is exactly what powers the UI's live tool timeline.

Alternatives considered: a bare ReAct prompt loop (no explicit state, harder to
guard/observe), or a hard-coded pipeline (not adaptive to the operator's question).
LangGraph gives adaptive planning *and* production controls.

---

## 9. How predictive maintenance integrates into the agent

The ML model is not a side feature — it is the **bridge from sensing to acting**,
and it plugs in through exactly the same MCP/tool contract as everything else.

1. **Exposed as a tool, not a special path.** `predict_failure_risk(machine_id)` is
   registered on the **Machine-Data** server (it is observational). To the agent it
   is just another tool with a typed schema and an LLM-facing description.
2. **Serving path (`PredictionService`).** Read the machine's persisted sensors from
   PostgreSQL → augment with the three non-persisted sensors from `LiveSensorGateway`
   (the PLC/historian integration seam) → run the RandomForest → map probability to a
   risk band (low/medium/high) → return a DTO with `top_factors`, a plain-language
   `recommendation`, and the model's held-out accuracy.
3. **Train/serve parity.** The *same* `features.py` (clean + engineer) runs at
   training and serving; the artifact stores its canonical feature order and the
   server re-aligns columns — eliminating train/serve skew.
4. **Closing the loop in the agent.** A typical chain: `get_all_running_machines` →
   `predict_failure_risk(id)` for the risky ones → `get_machine_metrics(id)` to see
   which sensors are extreme → `search_manuals(...)` for the matching fault
   procedure → `create_work_order(...)` + `assign_engineer(...)`. Because the tool
   returns `top_factors` and a recommendation in plain language, the LLM needs almost
   no glue to *explain why* it is opening a work order.
5. **Graceful when untrained.** The model loads lazily from its artifact on first
   call; if it is missing, the tool returns a clear "train it with `python -m
   app.ml.train`" error instead of failing startup.

So prediction is a **first-class, governed capability** the agent reasons over —
identical in shape to reading a sensor or opening a ticket — which is what lets it
move from *"this machine looks risky"* to *"I opened a high-severity work order and
here's the manual-grounded justification."*

---

## 10. Alignment with enterprise manufacturing software

PackAssist mirrors the building blocks of real manufacturing platforms (MES / CMMS /
EAM / historian ecosystems):

| Enterprise concern | PackAssist expression |
|--------------------|------------------------|
| **Asset & telemetry model** | Normalized machine/line schema with sensors, status, operating hours; indexed for the exact read patterns tools issue |
| **CMMS / work orders** | Transactional maintenance tickets with severity, status lifecycle, engineer assignment, invariants |
| **Historian / PLC integration** | `LiveSensorGateway` is an explicit seam for the sensors that live in the historian, not the operational DB |
| **Condition-based / predictive maintenance** | RandomForest failure-risk scoring with explainable top factors driving work-order creation |
| **Tribal-knowledge capture** | RAG over machine manuals returns cited fault procedures — the same value MES vendors chase with "knowledge assistants" |
| **Least-privilege automation** | Read vs write MCP servers = observation vs action can be governed separately, a hard requirement before agents touch production |
| **Auditability & safety** | Every write is one transaction; errors are data, not crashes; a loop guard bounds autonomy |
| **Operator-first UX** | A control-room console (status cards, telemetry, risk, tickets), not a consumer chat toy |
| **Deployability** | Containerized, config-driven (12-factor), health/readiness probes for orchestrators |

The result is a compact but faithful blueprint for how agentic AI attaches to an
industrial data stack: **observe** the plant, **understand** it with retrieval and
ML, and **act** on it through governed, transactional tools — with a human operator
in the loop the whole time.
