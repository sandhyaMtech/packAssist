# PackAssist — Portfolio, Résumé & GitHub

Copy-ready descriptions for a portfolio site, résumé, and the GitHub repo.

---

## Portfolio description

### Short (elevator, ~50 words)

**PackAssist — Shop-Floor Operator Copilot.** An enterprise agentic-AI system for
packaging manufacturers. A LangGraph agent plans tool calls over two MCP servers to
read live machine telemetry, retrieve manual procedures (RAG), predict failure risk
(ML), and open maintenance work orders — served through a FastAPI backend and a
React operator console.

### Medium (~120 words)

PackAssist is a production-shaped reference implementation of agentic AI for
manufacturing. It models a packaging factory in PostgreSQL, exposes it through two
**Model Context Protocol** servers (a read/telemetry server and a transactional
write/maintenance server), and orchestrates them with a **LangGraph** agent that
plans multi-step tool calls, recovers from errors, and streams its reasoning.
Operators ask questions in natural language; the agent combines **live data**, a
**RAG** knowledge base over machine manuals (Qdrant + Sentence-Transformers), and a
**scikit-learn** failure-prediction model to give grounded, cited answers and take
action. Built with clean, hexagonal layering (a single service core behind four
transports), it ships with a FastAPI streaming API, a React 19 operator console,
Docker, Alembic migrations, and 65 hermetic tests.

### Long (~200 words)

PackAssist demonstrates how agentic AI attaches to a real industrial data stack —
**observe, understand, act** — with a human operator in the loop.

A normalized PostgreSQL schema models machines, production jobs, maintenance
tickets and downtime. Two MCP servers expose that world as typed, discoverable
tools: a **Machine-Data** server (status, sensor metrics, running-machine overview,
job queues, failure-risk prediction) and a **Maintenance** server (create / update /
assign / close work orders, each in a single database transaction). Splitting reads
from writes gives a least-privilege boundary the agent operates behind.

A **LangGraph** state-graph agent binds those tools to a Claude LLM and runs an
`agent ↔ tools` loop with conditional routing, centralized error handling, and a
loop guard, so multi-step plans (predict → look up the manual → open a work order)
emerge without hard-coded flow. A **RAG** pipeline (Qdrant + `all-MiniLM-L6-v2`)
grounds answers in machine manuals with citations, and a **RandomForest** model
turns sensor telemetry into an explainable failure-risk score that drives
work-order creation.

The system is delivered through a FastAPI backend with streaming (SSE) and a React
19 operator console, all containerized, migration-managed, and covered by a fast,
hermetic test suite. Architecture: clean/hexagonal — one reusable service core
behind four transports.

---

## Résumé descriptions

### One-line

> Built **PackAssist**, an enterprise agentic-AI copilot for manufacturing —
> LangGraph agent over two MCP servers with RAG, an ML failure-prediction model, a
> FastAPI streaming backend, and a React 19 operator console.

### Bullet points (impact-oriented)

- Designed and built an **agentic-AI system** for a simulated packaging plant using
  **LangGraph**, orchestrating multi-step tool calls with conditional routing,
  centralized error recovery, and a loop guard.
- Exposed plant capabilities through **two Model Context Protocol (MCP) servers**,
  separating read/telemetry from transactional write/maintenance tools for a
  least-privilege, independently-governable automation boundary.
- Implemented a **RAG** knowledge base over machine manuals (**Qdrant** +
  **Sentence-Transformers**, section-aware chunking) returning cited fault
  procedures.
- Trained and served a **scikit-learn RandomForest** failure-prediction model with
  train/serve feature parity, exposed to the agent as an explainable
  `predict_failure_risk` tool (ROC-AUC ≈ 0.87).
- Engineered a **FastAPI** backend (async **SQLAlchemy 2**, **PostgreSQL**,
  **Alembic**) with request/response and **SSE streaming** chat endpoints and
  structured domain-error handling.
- Applied **clean/hexagonal architecture** — one reusable service+repository core
  behind four transports (two MCP servers, in-process agent tools, HTTP) — with
  **65 hermetic tests** (aiosqlite, in-memory Qdrant, scripted LLM, fake embedder).
- Built a **React 19 + TypeScript** operator console (Vite, TailwindCSS, shadcn/ui,
  TanStack Query, Framer Motion) with streaming chat, a tool-execution timeline, and
  an operations dashboard; **Dockerized** the full stack.

### Skills demonstrated

Agentic AI · LLM tool orchestration (LangGraph) · Model Context Protocol · RAG /
vector search · applied ML (classification, feature engineering) · FastAPI / async
Python · PostgreSQL / SQLAlchemy 2 / Alembic · React / TypeScript · Docker · clean
architecture · testing.

---

## GitHub repository setup

### Description (repo "About")

> Enterprise agentic-AI copilot for manufacturing shop floors — LangGraph agent
> over MCP servers with RAG, ML failure prediction, a FastAPI streaming backend,
> and a React operator console.

### Topics

```
agentic-ai · langgraph · model-context-protocol · mcp · llm · rag ·
vector-database · qdrant · retrieval-augmented-generation · fastapi · python ·
sqlalchemy · postgresql · machine-learning · scikit-learn ·
predictive-maintenance · react · typescript · tailwindcss · docker ·
clean-architecture · manufacturing · anthropic · claude · portfolio
```

### Suggested repo polish

- Pin this repo on your profile; use the README hero + screenshots.
- Add a short **demo GIF/video** of the Copilot streaming a multi-tool answer.
- Enable **Discussions** off, **Issues** on; add the roadmap items as issues.
- Consider a **CI badge** once GitHub Actions runs `pytest` + `npm run build`.
