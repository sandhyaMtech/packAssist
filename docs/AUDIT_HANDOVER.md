# PackAssist — Codebase Audit & Handover Report

**Prepared for:** incoming senior engineer taking over the project
**Scope:** read-only audit of Modules 0–7. No code was modified, refactored, or improved. Module 8 was not started.
**Verification performed:** full byte-compile of `app`, `tests`, `alembic`; full test suite executed.
**Headline result:** the code is logically sound and **all 65 tests pass** — but `pip install -r requirements.txt` is currently **broken** by a version pin conflict (details in *Bugs & Risks #1*), which also breaks the Docker build.

---

## 1. Project structure

```
PackAssist/
├── app/
│   ├── main.py                 # App factory + ASGI entrypoint (create_app / app)
│   ├── config/settings.py      # Pydantic settings (single source of truth) + DSNs
│   ├── core/
│   │   ├── logging.py          # structlog config (console/JSON)
│   │   └── lifespan.py         # FastAPI startup/shutdown (opens Database)
│   ├── database/
│   │   ├── session.py          # Database class: async SQLAlchemy engine + AsyncQdrantClient
│   │   ├── seed_data.py        # deterministic data generators (no DB)
│   │   └── seed.py             # async seeder CLI (python -m app.database.seed)
│   ├── models/                 # ORM: base, enums, types, machine, operator,
│   │                           #      production_job, maintenance_ticket, downtime_event
│   ├── repositories/           # data-access layer (the ONLY place issuing SQL)
│   │   ├── machine_repository.py  job_repository.py
│   │   ├── downtime_repository.py maintenance_repository.py
│   ├── services/               # application/domain logic (owns transactions)
│   │   ├── health_service.py    machine_service.py     maintenance_service.py
│   │   ├── knowledge_service.py prediction_service.py  chat_service.py
│   │   └── exceptions.py        # DomainError hierarchy
│   ├── schemas/                # Pydantic DTOs (transport contracts)
│   │   ├── health.py machine.py maintenance.py prediction.py rag.py chat.py
│   ├── mcp_server/             # TWO FastMCP servers
│   │   ├── server.py           # "packassist-machine-data" (M2 reads + M5 predict)
│   │   ├── maintenance_server.py # "packassist-maintenance" (M4 writes)
│   │   ├── context.py          # typed lifespan contexts
│   │   └── tools/              # machine_tools, maintenance_tools, predictive_tools
│   ├── rag/                    # M3 retrieval pipeline
│   │   ├── config.py loader.py splitter.py embeddings.py
│   │   ├── vector_store.py retriever.py pipeline.py ingest.py
│   ├── ml/                     # M5 predictive maintenance
│   │   ├── config.py dataset.py features.py model.py train.py gateway.py
│   │   └── artifacts/          # failure_model.joblib (git-ignored — NOT present)
│   ├── agent/                  # M6 LangGraph agent
│   │   ├── config.py state.py llm.py tools.py graph.py mcp_client.py run.py
│   └── api/                    # M7 HTTP layer
│       ├── router.py dependencies.py errors.py session_store.py
│       └── v1/endpoints/       # health.py chat.py
├── alembic/                    # env.py + versions/0001…, 0002…
├── docs/                       # MODULE_1..7.md, erd.mermaid, agent_graph.mermaid, manuals/
├── tests/                      # 13 test modules (65 tests)
├── Dockerfile  docker-compose.yml  requirements*.txt  pyproject.toml  .env.example
```

~6,200 lines of Python. Clean, consistent, heavily documented (every module has a docstring explaining *why*).

---

## 2. Architecture explanation

The project follows **Clean / Hexagonal architecture** with strict inward-pointing dependencies and a single reused core (services + repositories) exposed through **four different transports**:

```
                 ┌─────────────── TRANSPORTS (adapters) ───────────────┐
                 │                                                       │
  HTTP client ─► FastAPI (api/) ─► ChatService ─► LangGraph agent (agent/)
                                                        │  in-process tools
  MCP client  ─► FastMCP servers (mcp_server/) ─────────┤        (agent/tools.py)
                                                        ▼
                              ┌──────────  SERVICES  (services/)  ──────────┐
                              │ Machine · Maintenance · Knowledge · Predict │
                              │ (own transactions, business rules, DTOs)    │
                              └──────────────────┬──────────────────────────┘
                                                 ▼
                              REPOSITORIES (repositories/)  ← only SQL lives here
                                                 ▼
                    ORM models (models/) ─► PostgreSQL (async SQLAlchemy 2 / asyncpg)
                    RAG (rag/)            ─► Qdrant (vector store)
                    ML (ml/)             ─► joblib RandomForest artifact
```

Key principles actually upheld in the code:
- **Layer purity.** Tool/adapter layers contain no SQL; services contain no MCP/HTTP imports; repositories contain no business rules. Verified by reading every file — the separation holds.
- **Transport-agnostic services.** The same `MachineService`, `MaintenanceService`, `KnowledgeService`, `PredictionService` back both the MCP servers and the in-process agent tools.
- **Dependency inversion via protocols.** `Embedder` (RAG) and `ChatModel` (agent) are `Protocol`s, so production plugs in the heavy concrete impl (SentenceTransformers, ChatAnthropic) while tests inject fakes — no torch, no API key, no servers needed to test.
- **Config as single source of truth.** `config/settings.py` (+ per-domain `RagSettings`, `MlSettings`, `AgentSettings`) build all DSNs/paths; nothing reads env vars ad hoc.

---

## 3. Completed modules

| Module | Title | State | Evidence |
|---|---|---|---|
| **0** | Foundation (FastAPI, config, logging, health, Docker, Alembic wiring) | ✅ Complete | `main.py`, `core/`, `config/`, health endpoints, Dockerfile, compose |
| **1** | Factory DB & seed data (5 tables, 7 enums, migration 0001, seeder) | ✅ Complete | `models/`, `alembic/versions/0001`, `database/seed*`, tests green |
| **2** | Machine Data MCP server (5 read/1 write tools) | ✅ Complete | `mcp_server/server.py`, `tools/machine_tools.py`, `machine_service.py` |
| **3** | RAG knowledge base (Qdrant + SentenceTransformers + LangChain) | ✅ Complete | `rag/*`, `knowledge_service.py`, 3 manuals, tests green |
| **4** | Maintenance MCP server (5 transactional work-order tools) | ✅ Complete | `maintenance_server.py`, `tools/maintenance_tools.py`, migration 0002 |
| **5** | Predictive-maintenance ML (RandomForest + `predict_failure_risk`) | ✅ Complete (code) | `ml/*`, `predictive_tools.py`, `prediction_service.py` — **artifact must be trained** |
| **6** | LangGraph agent (agent↔tools loop, conditional routing) | ✅ Complete | `agent/graph.py`, `tools.py`, `llm.py`, `state.py` |
| **7** | Chat API (`POST /chat`, `POST /chat/stream` SSE) | ✅ Complete | `api/`, `chat_service.py`, `session_store.py`, tests green |

Test verification (run during this audit, Python 3.10, all deps installed):

```
65 passed in 13.38s
```

The suite covers seed determinism, SQLite schema build, machine/maintenance services (incl. transaction rollback), MCP tool registration, RAG end-to-end (in-memory Qdrant + fake embedder), ML dataset/training/artifact round-trip, prediction service, agent (scripted LLM: prediction, RAG, multi-tool writes, error recovery, loop guard), and the chat API (sessions, history, streaming, validation, structured errors).

---

## 4. Pending / missing modules

- **Module 8+** — not defined in any doc; this is the next module to design (per your instruction, do **not** build it yet).
- **React frontend — entirely absent.** React is named in the project goals/tech stack, but the repo is backend-only. No `frontend/`, `package.json`, or UI exists. This is the single biggest gap versus the stated scope.
- **Bootstrap artifacts not in the repo** (by design, git-ignored):
  - `app/ml/artifacts/failure_model.joblib` — must be produced via `python -m app.ml.train`.
  - The Qdrant `machine_manuals` collection — must be built via `python -m app.rag.ingest`.
- **Operational gaps versus the docs' aspirations:** no authentication/authorization, no rate-limiting, no request auditing on the API or MCP servers (the M4 doc justifies the read/write server split by "granted, audited, rate-limited independently" — that governance is *architected for* but **not implemented**). No CI pipeline, no metrics/tracing beyond structlog.

---

## 5. Data flow (a chat request end-to-end)

```
HTTP POST /chat {message, session_id?}
  → chat.py endpoint  (Depends get_chat_service — lru_cache singleton)
  → ChatService.chat()
       ├─ resolve/generate session_id (uuid4 hex)
       ├─ SessionStore.get(session_id) → prior BaseMessage history
       ├─ agent.ainvoke({messages: history + [HumanMessage]}, recursion_limit=25)
       │     └─ LangGraph loop (see §7)
       ├─ SessionStore.set(session_id, full messages)   # persists history
       └─ extract final AIMessage answer + tool-call trace → ChatResponse JSON
```

DTOs (`schemas/`) are the crossing contract at every boundary; ORM rows never leave the service layer. Enums serialize to their string *values* (`"running"`, `"Line-A"`) end-to-end, which is what the LLM and JSON consumers see.

---

## 6. API flow

| Method | Path | Handler | Notes |
|---|---|---|---|
| GET | `/health` | `health_service.liveness()` | always 200 `{"status":"healthy"}` |
| GET | `/health/ready` | `health_service.readiness()` | pings Postgres + Qdrant; 200 or **503** if any down |
| POST | `/chat` | `ChatService.chat` | structured `ChatResponse` (answer + tool_calls + session) |
| POST | `/chat/stream` | `ChatService.stream_chat` | SSE: `session → tool_call → tool_result → answer → done → [DONE]` |
| GET | `/docs`, `/redoc` | FastAPI | disabled when `APP_ENV` is staging/production |

Error handling: domain errors are caught by a single registered handler (`api/errors.py`) → `{error, detail}` with **404** for `MachineNotFoundError`/`TicketNotFoundError`, **400** for other `DomainError`s, **422** for empty message (Pydantic). Tool failures *inside* the agent never fail the request — they become error `ToolMessage`s the model reasons over.

> Note: `settings.api_v1_prefix` (`/api/v1`) is defined and documented but **not applied** anywhere — health and chat both mount at root. Dead config today (see Tech Debt).

---

## 7. LangGraph workflow

```
START → agent ──(route)──► tools ──► agent ──► … ──► END
                    │
                    └─(no tool_calls, or max_iterations reached)─► END
```

- **State:** `AgentState = {messages: Annotated[list[BaseMessage], add_messages]}` — one reducer-managed conversation list; nodes return only new messages.
- **`agent` node:** prepends `SYSTEM_PROMPT`, calls the tool-bound `ChatModel.ainvoke`. Reply either carries `tool_calls` or is the final answer.
- **`tools` node:** executes every tool call; **all exceptions are caught** and returned as `ToolMessage(status="error")`, plus an "unknown tool" guard. A failure is data, never a crash.
- **`route` (conditional edge):** counts `AIMessage`s; if `>= max_iterations` (default **8**) → `END`; else if last message has `tool_calls` → `tools`; else `END`. LangGraph's `recursion_limit` (25) is a second backstop.
- **Tool selection is LLM-driven**, steered by tool docstrings, typed enum args (`ProductionLine`, `Severity`), and the system prompt's routing rules.

---

## 8. MCP workflow

Two independent FastMCP servers over **stdio**, each with a lifespan that opens the shared `Database` and yields a typed context holding pre-built services:

- **`packassist-machine-data`** (`server.py`) — registers **6** tools: `get_machine_status`, `get_machine_metrics`, `get_all_running_machines`, `get_job_queue`, `log_downtime` (M2) + `predict_failure_risk` (M5). Yields `ServerContext{machine_service, prediction_service}`.
- **`packassist-maintenance`** (`maintenance_server.py`) — registers **5** write tools: `create_work_order`, `update_ticket`, `get_open_tickets`, `close_ticket`, `assign_engineer` (M4). Yields `MaintenanceContext{maintenance_service}`.

Total MCP surface = **11 tools**. Each tool resolves its service from `ctx.request_context.lifespan_context`, delegates to the service, and maps `DomainError → ToolError`. The injected `Context` param is hidden from the LLM-facing schema. Split rationale: least-privilege boundary between observation (reads) and action (writes).

The agent can consume these servers as separate processes via `agent/mcp_client.load_mcp_tools()` (`MultiServerMCPClient`, `langchain-mcp-adapters`) — **but the running app does not use this path** (see Risk #5).

---

## 9. Database workflow

- **Engine:** async SQLAlchemy 2 + asyncpg, `pool_pre_ping`, pool 10/overflow 20, `expire_on_commit=False`. Opened once by the FastAPI/MCP lifespan; disposed on shutdown.
- **Schema (migration 0001):** 7 Postgres enum types created **once** up front (shared `production_line` reused by `machines` + `operators`, columns use `create_type=False`), then 5 tables with FKs (`ON DELETE CASCADE`), check constraints, and read-pattern indexes. Migration 0002 adds nullable `assigned_engineer` + index.
- **Enums persist values, not names** via `enum_column()` (`values_callable`), so SQL/JSON stay human-readable.
- **Transaction ownership:** only the **service layer** opens/commits. Repositories `flush`/`refresh` but never commit. Writes are single atomic commits with rollback on error (e.g. `create_work_order` for an unknown machine leaves row count unchanged — asserted by a test). `assign_engineer` flips OPEN→IN_PROGRESS together with setting the engineer.
- **Seed:** deterministic (seed=42): 20 machines, 15 operators, 100 jobs, 30 tickets, 50 downtime events.
- **Alembic:** `env.py` injects the sync DSN from `Settings`; `target_metadata = Base.metadata`; `compare_type=True`.

---

## 10. RAG workflow

```
docs/manuals/*.md
  → ManualLoader        → LangChain Documents (+source/machine_type/model parsed from headers)
  → ManualSplitter      → MarkdownHeaderTextSplitter (section-aware) then
                          RecursiveCharacterTextSplitter (800 chars / 120 overlap) + chunk_index
  → Embedder            → all-MiniLM-L6-v2, 384-dim, L2-normalized (lazy torch import)
  → QdrantVectorStore   → ensure_collection (COSINE) + upsert     [python -m app.rag.ingest]
Query
  → Embedder.embed_query → QdrantVectorStore.search(top_k=4, score_threshold, machine_type filter)
  → ManualRetriever      → RetrievedChunk[] (text + source + section + score)
  → KnowledgeService.search_manuals(query, top_k?, machine_type?)
```

Tests run the whole pipeline against `QdrantClient(":memory:")` with a deterministic hashed-bag-of-words fake embedder — no server, no torch, no downloads.

---

## 11. ML workflow

```
generate_dataset(5000, seed=42)   # 7 physics-informed sensors + sigmoid(stress) failure label
  → features.clean                # numeric coerce, median-impute, floor negatives
  → features.add_engineered       # thermal_load, vibration_wear, current_per_rpm,
                                  #   pressure_deviation, env_stress   (12 features total)
  → stratified 80/20 split
  → RandomForestClassifier(n_estimators=300, max_depth=12, class_weight="balanced")
  → evaluate (accuracy≈0.79, ROC-AUC≈0.87) → ModelArtifact{estimator, feature_names, metrics}
  → joblib.dump → app/ml/artifacts/failure_model.joblib   [python -m app.ml.train]

Serve: PredictionService.predict_failure_risk(machine_id)
  → MachineRepository.get_by_id → LiveSensorGateway.readings_for (adds motor_current/pressure/humidity,
      derived deterministically per machine_id) → FailureModel (lazy-loaded) → P(failure)
  → risk band (med 0.34 / high 0.67) + top-3 factors + recommendation → FailureRiskDTO
```

The **same** `features.py` runs at train and serve time (no train/serve skew — asserted by a test); the artifact stores its own canonical feature order and `_align` reorders serve-time columns to match.

---

## 12. Bugs & risks

Ordered by severity. Nothing here has been changed — this is the fix backlog for your approval.

### #1 — 🔴 Build-breaking: `httpx` pin conflicts with `mcp`
`requirements.txt` pins `httpx==0.27.0`, but `mcp==1.28.1` requires `httpx>=0.27.1,<1.0.0`. **`pip install -r requirements.txt` fails** with `ResolutionImpossible`, which also breaks the Dockerfile build (`pip install -r requirements.txt`).
- **Reproduced** during this audit: fresh resolve errors on `httpx==0.27.0 + mcp`.
- **Verified fix:** `httpx==0.27.2` satisfies both `mcp` (`>=0.27.1`) *and* Starlette's `TestClient` (which rejects httpx ≥0.28 with `install httpx2 instead`). With `httpx==0.27.2` the full suite is **65 passed**.
- **Recommendation:** change the pin to `httpx==0.27.2`.

### #2 — 🟠 Prediction path is dead until the model is trained
`predict_failure_risk` raises `ModelNotTrainedError` until `python -m app.ml.train` produces `failure_model.joblib` (absent from the repo — only `.gitkeep`). By design, but it means the agent's risk/chat flow is non-functional on a fresh checkout. Same for RAG until `python -m app.rag.ingest` builds the Qdrant collection. **These two bootstrap steps must be in the runbook / an entrypoint script.**

### #3 — 🟠 Blocking (sync) RAG call inside the async event loop
`KnowledgeService.search_manuals` is **synchronous** (sync `QdrantClient` + CPU-bound SentenceTransformers `encode`), yet it's awaited from the async agent tool `search_manuals`, i.e. it runs on the FastAPI/asyncio event loop. Under real embeddings + concurrency this **blocks the loop** (model inference + network round-trip). Tests don't catch it (fake embedder is instant). Recommend `anyio.to_thread.run_sync(...)` or an async Qdrant client.

### #4 — 🟡 Agent toolset ≠ MCP toolset (contracts are NOT actually identical)
In-process `agent/tools.py` builds **9** tools; the MCP servers expose **11**. The agent is missing `get_machine_status`, `update_ticket`, and `close_ticket`. Consequence: via the Chat API the agent **cannot close or re-triage a ticket**. The docs claim the two transports have "identical contracts", but they diverge — swapping `ChatService` to `mcp_client.load_mcp_tools()` would silently change the agent's capabilities (11 tools, different names/signatures). Decide on one canonical tool list.

### #5 — 🟡 MCP transport exists but is unused
`agent/mcp_client.py` is written and documented but never wired into `ChatService`/`dependencies.py`; the app always uses in-process tools. So the "independently scalable MCP processes" story is aspirational. Fine for now, but don't assume it's exercised — it has no test coverage.

### #6 — 🟡 Two Qdrant clients / mixed sync-async
`Database` holds an `AsyncQdrantClient` (used only by the readiness probe), while `rag/pipeline.build_qdrant_client()` creates a **separate sync** `QdrantClient`. Duplicated connection config, no shared lifecycle. Readiness pinging a different client than the one actually serving retrieval can mask problems.

### #7 — 🟡 `SessionStore` is unbounded in-memory
Acknowledged in code: process-local dict with no eviction/TTL → memory grows without bound and history is lost on restart / not shared across instances. Needs Redis or a LangGraph checkpointer before multi-instance production.

### #8 — 🟡 `get_chat_service` fails at first request if LLM deps/key missing
It's an `@lru_cache` singleton that constructs `ChatAnthropic` (needs `langchain-anthropic` + `ANTHROPIC_API_KEY`) lazily on the first `/chat` call, raising a `RuntimeError` → 500 at request time rather than a clear startup failure. Consider validating at startup or returning a structured 503.

### #9 — 🟢 Minor / cosmetic
- `settings.api_v1_prefix` is defined + documented but **never used** (nothing mounts under `/api/v1`). Dead config.
- `TicketStatus.RESOLVED` is a defined enum value that no tool sets except the generic `update_ticket`; `OPEN_TICKET_STATUSES` excludes it, so a "resolved" ticket is neither listed as open nor closed by `close_ticket`. Confirm intended lifecycle.
- `pyproject.toml`/`requires-python` say **3.12**, but the code compiled and the suite passed on **3.10** in this audit — no hard 3.12-only syntax is used. Not a bug; just make sure CI/Docker pin 3.12 as intended.
- Running `alembic revision --autogenerate` now could emit spurious diffs (`compare_type=True` + explicit `server_default`/enum) — treat migrations as hand-authored, as the team already does.

---

## 13. Technical debt summary

- **Dependency pinning is fragile** (#1): the one strict pin that matters is wrong, and several others are ranges (`sentence-transformers`, `langgraph`, `langchain-*`) that could drift. Consider a lockfile.
- **No production entrypoint orchestration:** migrate → seed → ingest → train are four manual steps with ordering constraints; there's no `entrypoint.sh`/Make target, and the Docker image doesn't run migrations.
- **No auth / rate-limiting / audit** despite the architecture being explicitly justified by those needs.
- **Sync-in-async seam (#3)** and **dual Qdrant clients (#6)** are the two architectural rough edges to consolidate.
- **In-memory state (#7)** blocks horizontal scaling.
- **Frontend absent** — a whole tier of the stated stack is unbuilt.
- **Optional paths untested:** real embeddings, live ChatAnthropic, and the MCP transport have no automated coverage.

---

## 14. Mental model (one paragraph)

PackAssist is a cleanly-layered async Python backend where a **single core of services + repositories** over PostgreSQL/Qdrant/joblib is exposed through **four transports** — two MCP servers (read telemetry+predict; write work orders), an in-process LangGraph agent that plans tool calls in an `agent↔tools` loop, and a FastAPI chat API that threads conversation history through that agent. Reads and writes are deliberately split; every write is a single atomic transaction; domain errors flow cleanly to both MCP `ToolError`s and HTTP `{error,detail}` bodies; and the heavy dependencies (torch embeddings, the RandomForest artifact, ChatAnthropic) sit behind protocols so the whole thing is testable with fakes — which is why 65 tests pass without a database, a model, or an API key. The work that remains is a frontend, the operational hardening the architecture already anticipates, one broken dependency pin, and a handful of consolidations (sync-in-async RAG, dual Qdrant clients, agent/MCP tool parity).

---

*End of audit. No files were modified. Awaiting your approval before making any changes.*
