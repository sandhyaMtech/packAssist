# PackAssist — Interview Talking Points

Prep for discussing this project: a crisp pitch, the decisions worth defending, and
answers to the questions an interviewer is likely to ask. Pair with
[ARCHITECTURE.md](ARCHITECTURE.md) for depth.

---

## 30-second pitch

> PackAssist is an agentic-AI copilot for a packaging factory. A LangGraph agent
> takes an operator's plain-language question and plans a sequence of tool calls
> over two MCP servers — to read live machine telemetry, retrieve manual
> procedures with RAG, predict failure risk with an ML model, and open maintenance
> work orders transactionally — then streams back a grounded, cited answer. It's
> built on clean architecture: one reusable service core behind four transports,
> with a FastAPI streaming backend and a React operator console.

## 2-minute walkthrough

1. **Problem.** Shop-floor operators need to *observe* plant state, *understand* it
   against documentation and predictive signals, and *act* on maintenance — fast,
   and safely.
2. **Data layer.** A normalized PostgreSQL schema (machines, jobs, tickets,
   downtime, operators) with DB-backed enums and read-pattern indexes.
3. **Capability layer (MCP).** Two MCP servers expose that world as typed tools —
   reads/telemetry on one, transactional writes on the other — a least-privilege
   split.
4. **Knowledge + prediction.** RAG over machine manuals (Qdrant + MiniLM) for cited
   procedures; a RandomForest failure model exposed as an explainable tool.
5. **Orchestration (LangGraph).** An `agent ↔ tools` loop plans multi-step work,
   recovers from tool errors, and is bounded by a loop guard.
6. **Delivery.** FastAPI with SSE streaming; a React 19 operator console; Docker,
   Alembic, 65 hermetic tests.

---

## Decisions I can defend

**Why two MCP servers instead of one?** Least privilege. Observation and action
have different blast radii; splitting reads from writes lets the write tools be
granted, audited, and rate-limited independently — the boundary an enterprise needs
before an agent touches production.

**Why MCP at all vs. plain function-calling?** MCP gives a standard, typed,
discoverable tool contract and a real process/security boundary. Enum-typed args
mean the model *cannot* pass an invalid line or severity. The same servers work
with the agent or the MCP Inspector — the tools aren't welded to one app.

**Why LangGraph vs. a bare ReAct loop or a hard-coded pipeline?** I wanted adaptive
planning *and* production controls. LangGraph models the flow as an explicit state
graph: a conditional edge implements tool selection, tool errors become data the
model reacts to (never a crash), and a checkpointer can later add durable memory and
human-in-the-loop approval — without touching the graph.

**Why clean/hexagonal architecture?** So the business logic is transport-agnostic.
The exact same `MachineService`/`MaintenanceService` back the MCP servers, the
in-process agent tools, and the HTTP API. That's why the whole suite runs with no
DB, model, or API key — heavy dependencies sit behind `Embedder`/`ChatModel`
protocols and get faked in tests.

**Why synthetic data and a RandomForest?** Real failure-labelled data is scarce, so
I generated a physics-informed dataset and picked a forest: it handles non-linear
sensor interactions with no scaling, resists overfitting on modest data, and yields
the feature importances that make the prediction *explainable* to an operator.

---

## How predictive maintenance fits the agent

It's not a special path — it's a tool. `predict_failure_risk` lives on the
Machine-Data server and returns a probability, a risk band, the top contributing
sensor factors, and a plain-language recommendation. That lets the agent chain
*predict → inspect metrics → search the manual → open a work order* and explain
*why*, with train/serve feature parity guaranteeing the model sees the same features
it was trained on.

---

## Likely questions & answers

**Q: How does streaming work?**
`/chat/stream` emits SSE frames; the client reads them via `fetch` + a
`ReadableStream` (EventSource is GET-only). Events are `session · tool_call ·
tool_result · answer · done`, which drives the live tool timeline in the UI.

**Q: How do you keep the model from doing something dangerous?**
Writes are isolated on a separate MCP server; every write is a single validated
transaction with rollback; a `max_iterations` guard + `recursion_limit` bound
autonomy; and the roadmap adds auth, rate limiting, and human-in-the-loop approval
before writes via a LangGraph checkpointer.

**Q: How is it tested without an LLM or GPU?**
Protocols. The graph depends on a `ChatModel` interface (a scripted model in tests)
and the retriever on an `Embedder` interface (a hashed fake). DB tests run on
aiosqlite; RAG on an in-memory Qdrant. 65 tests, fully hermetic.

**Q: What was the hardest part / a real bug you found?**
During an independent audit I caught a dependency conflict (`httpx==0.27.0` vs
`mcp`'s `>=0.27.1`) that broke a clean `pip install` and the Docker build, plus a
synchronous RAG call running on the async event loop. I fixed the pin and offloaded
the blocking call to a worker thread — both verified against the suite.

**Q: What would you do next / what are the limits?**
The console currently derives dashboard data by asking the agent to run read tools
(there are no read REST endpoints, and `tool_result` is truncated to 500 chars). I'd
add thin read-only REST endpoints over the same services, a shared session store,
auth/RBAC, and CI — see the roadmap.

**Q: How does this relate to real manufacturing software (MES/CMMS)?**
It mirrors the building blocks: an asset/telemetry model, a CMMS work-order
lifecycle, a historian integration seam (`LiveSensorGateway`), condition-based
predictive maintenance, and tribal-knowledge capture via RAG — with least-privilege
automation on top.

---

## Numbers worth remembering

- **2** MCP servers · **12** agent tools (mirroring 11 MCP tools + RAG search)
- **65** passing tests, no live services required
- Model: **ROC-AUC ≈ 0.87**, accuracy ≈ **0.79**; **7** raw + **5** engineered features
- Dataset: **20** machines, **100** jobs, **30** tickets, **50** downtime events (seed 42)
- **4** transports over **1** service core; **~6,200** lines of backend Python
