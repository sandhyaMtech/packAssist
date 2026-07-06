<div align="center">

# 🏭 PackAssist — Shop-Floor Operator Copilot

**An enterprise-grade, agentic-AI assistant for packaging manufacturers.**

Live machine telemetry · RAG over machine manuals · ML failure prediction ·
transactional maintenance actions — orchestrated by a LangGraph agent over
Model Context Protocol (MCP) servers, and served through a FastAPI backend and a
React operator console.

![status](https://img.shields.io/badge/status-portfolio%20project-blue)
![python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![fastapi](https://img.shields.io/badge/FastAPI-0.139-009688?logo=fastapi&logoColor=white)
![react](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![langgraph](https://img.shields.io/badge/LangGraph-agent-FF6F00)
![mcp](https://img.shields.io/badge/MCP-2%20servers-6E56CF)
![tests](https://img.shields.io/badge/tests-65%20passing-brightgreen)
![license](https://img.shields.io/badge/license-MIT-informational)

</div>

---

## What is PackAssist?

PackAssist is a reference implementation of an **enterprise agentic-AI system**
for a packaging factory. A shop-floor operator asks a question in plain language
— *"Machine 5 is overheating, is it going to fail, what does the manual say, and
open a ticket if needed"* — and the agent plans and executes the right sequence
of tool calls to **observe** live plant state, **reason** over documentation and
a predictive model, and **act** on maintenance, then returns a grounded, cited
answer.

It exists to demonstrate, end to end, the patterns real manufacturing-AI
platforms are built from: **Agentic AI, MCP, LangGraph, RAG, FastAPI,
PostgreSQL, Qdrant, Machine Learning, Docker, and React.**

> **Screenshots** live in [`docs/screenshots/`](docs/screenshots/) and are
> embedded in the [UI section](#-user-interface) below.

---

## ✨ Key capabilities

| Domain | Capability | Powered by |
|--------|-----------|------------|
| **Observe** | Machine status, sensor telemetry, running-machine overview, per-line job queues | Machine-Data MCP server → PostgreSQL |
| **Understand** | Semantic search over packaging-machine manuals with citations | RAG: Qdrant + Sentence-Transformers |
| **Predict** | Near-term failure-risk scoring with top factors + recommendation | RandomForest (scikit-learn) |
| **Act** | Create / update / assign / close maintenance work orders (transactional) | Maintenance MCP server → PostgreSQL |
| **Orchestrate** | Multi-step tool planning, error recovery, loop guard | LangGraph agent |
| **Interface** | Streaming chat, tool-execution timeline, operations console | React 19 + FastAPI SSE |

---

## 🏗️ High-level architecture

```mermaid
flowchart TB
    subgraph Client["React Operator Console (Module 8)"]
        UI["Operations Console · Copilot · History"]
    end

    subgraph API["FastAPI Backend (Modules 0 & 7)"]
        REST["/health · /chat · /chat/stream (SSE)"]
        CHATSVC["ChatService · SessionStore"]
    end

    subgraph Agent["LangGraph Agent (Module 6)"]
        GRAPH["agent &lt;-&gt; tools loop<br/>conditional routing · max-iteration guard"]
        LLM["Claude (tool-calling LLM)"]
    end

    subgraph MCP["MCP Servers (Modules 2 & 4)"]
        MD["Machine-Data server<br/>(reads + predict — 6 tools)"]
        MT["Maintenance server<br/>(writes — 5 tools)"]
    end

    subgraph Services["Application Services (reused core)"]
        SVC["Machine · Maintenance · Knowledge · Prediction"]
        REPO["Repositories (only SQL lives here)"]
    end

    subgraph Data["Infrastructure"]
        PG[("PostgreSQL<br/>factory schema")]
        QD[("Qdrant<br/>manual embeddings")]
        ML["RandomForest<br/>failure_model.joblib"]
    end

    UI -->|HTTP / SSE| REST --> CHATSVC --> GRAPH
    GRAPH <--> LLM
    GRAPH -->|in-process tools OR stdio| MCP
    MD --> SVC
    MT --> SVC
    SVC --> REPO --> PG
    SVC -->|RAG| QD
    SVC -->|inference| ML
```

A single core of **services + repositories** is exposed through **four
transports** (two MCP servers, the in-process LangGraph agent, and the FastAPI
chat API). Dependencies point inward (Clean Architecture): adapters know about
services; services know about infrastructure abstractions; the domain knows about
none of them. Full detail and the **request sequence diagram** are in
**[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

---

## 🧱 Tech stack

**Backend** — Python 3.12 · FastAPI · SQLAlchemy 2 (async) · asyncpg ·
Alembic · Pydantic v2 · structlog
**Agent & AI** — LangGraph · Model Context Protocol (official `mcp` SDK) ·
LangChain · Groq (free tier, default) or Anthropic Claude
**RAG** — Qdrant · Sentence-Transformers (`all-MiniLM-L6-v2`) · LangChain splitters
**ML** — scikit-learn (RandomForest) · pandas · NumPy · joblib
**Frontend** — React 19 · TypeScript · Vite · TailwindCSS · shadcn/ui ·
TanStack Query · React Router · Framer Motion
**Infra** — Docker · Docker Compose · PostgreSQL 16 · Qdrant 1.10

---

## 🚀 Quick start

### Option A — Docker (backend stack)

```bash
cp .env.example .env
docker compose up --build          # api :8000 · postgres :5432 · qdrant :6333
```

Then bootstrap data and models (see the [Deployment Guide](docs/DEPLOYMENT.md)
for the full ordering):

```bash
docker compose exec api alembic upgrade head
docker compose exec api python -m app.database.seed
docker compose exec api python -m app.rag.ingest
docker compose exec api python -m app.ml.train
```

### Option B — Local (Python 3.12)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                # point POSTGRES_HOST/QDRANT_HOST at localhost
alembic upgrade head && python -m app.database.seed
python -m app.rag.ingest && python -m app.ml.train
export GROQ_API_KEY=...              # free key from https://console.groq.com/keys
uvicorn app.main:app --reload       # http://localhost:8000/docs
```

### Frontend

```bash
cd frontend
cp .env.example .env
npm install
npm run dev                         # http://localhost:5173 (proxies to :8000)
```

Health-only smoke test (no API key needed): `curl localhost:8000/health` →
`{"status":"healthy"}`.

---

## 🖼️ User interface

The React console (Module 8) is designed to feel like factory-operator software —
a control room, not a chatbot.

| Operations Console | Copilot (streaming) | History |
|---|---|---|
| ![Operations Console](docs/screenshots/operations-console.svg) | ![Copilot](docs/screenshots/copilot.svg) | ![History](docs/screenshots/history.svg) |

*Placeholder mockups — replace with real captures once the stack is running
locally (see [docs/screenshots/README.md](docs/screenshots/README.md)).*

---

## 📚 Documentation

| Document | Contents |
|----------|----------|
| **[Architecture](docs/ARCHITECTURE.md)** | High-level + sequence diagrams, every architectural decision, why MCP, why LangGraph, ML integration, enterprise alignment |
| **[Deployment Guide](docs/DEPLOYMENT.md)** | Local + Docker deployment, environment setup, bootstrap ordering, production hardening |
| **[API Reference](docs/API.md)** | HTTP endpoints, request/response schemas, SSE events, full MCP tool catalog |
| **[Roadmap](docs/ROADMAP.md)** | Prioritized future improvements |
| **[Portfolio & Résumé](docs/PORTFOLIO.md)** | Portfolio description, résumé bullets, GitHub topics |
| **[Interview Talking Points](docs/INTERVIEW_TALKING_POINTS.md)** | Deep-dive Q&A prep |
| **Module logs** | [M1](docs/MODULE_1.md) · [M2](docs/MODULE_2.md) · [M3](docs/MODULE_3.md) · [M4](docs/MODULE_4.md) · [M5](docs/MODULE_5.md) · [M6](docs/MODULE_6.md) · [M7](docs/MODULE_7.md) |
| **[Audit / Handover](docs/AUDIT_HANDOVER.md)** | Independent code audit of Modules 0–7 |

---

## 🗺️ How it was built (module map)

| Module | Deliverable |
|-------:|-------------|
| **0** | Production foundation: FastAPI factory, config, structlog, health probes, Docker, Alembic wiring |
| **1** | Normalized factory schema (5 tables, 7 enums), migration, deterministic seeder |
| **2** | Machine-Data MCP server — 5 read tools + `log_downtime` |
| **3** | RAG knowledge base over machine manuals (Qdrant + Sentence-Transformers) |
| **4** | Maintenance MCP server — 5 transactional work-order tools |
| **5** | Predictive-maintenance RandomForest + `predict_failure_risk` tool |
| **6** | LangGraph agent orchestrating all tools (agent ↔ tools loop) |
| **7** | Chat API — `POST /chat` and `POST /chat/stream` (SSE) |
| **8** | Enterprise React frontend (operator console) |
| **9** | Production & GitHub polish: docs, diagrams, deployment assets *(this module)* |

---

## 🗂️ Repository structure

```
PackAssist/
├── app/                    # Backend application
│   ├── api/                # FastAPI routers, endpoints, error handlers
│   ├── agent/              # LangGraph agent (graph, tools, llm, mcp_client)
│   ├── mcp_server/         # Two FastMCP servers + tool adapters
│   ├── services/           # Application/domain logic (owns transactions)
│   ├── repositories/       # Data access (only place with SQL)
│   ├── models/             # SQLAlchemy ORM + enums
│   ├── schemas/            # Pydantic DTOs (transport contracts)
│   ├── rag/                # Retrieval pipeline
│   ├── ml/                 # Predictive-maintenance model
│   ├── database/           # Async engine, seeders
│   ├── core/               # Logging, lifespan
│   └── config/             # Pydantic settings
├── frontend/               # React 19 + TypeScript operator console
├── alembic/                # Migrations
├── docs/                   # Architecture, deployment, API, diagrams, screenshots
├── tests/                  # 65 tests (services, MCP, RAG, ML, agent, API)
├── docker-compose.yml  Dockerfile  requirements*.txt  pyproject.toml
```

---

## ✅ Testing

```bash
pip install -r requirements-dev.txt
pytest -v                     # 65 tests, no live DB / model / API key required
```

The suite runs entirely on fakes and in-memory backends (aiosqlite, in-memory
Qdrant, a scripted LLM, a fake embedder), so it is fast and hermetic. Linting:
`ruff check app tests` · `black --check app tests` · `mypy app`.

Frontend: `cd frontend && npm run typecheck && npm run build`.

---

## 🔮 Roadmap

Read-only REST endpoints for the console, auth/RBAC, rate limiting, a LangGraph
checkpointer for durable memory + human-in-the-loop approvals, model registry &
monitoring, and CI/CD. See **[docs/ROADMAP.md](docs/ROADMAP.md)**.

---

## 📄 License

Released under the MIT License. See [`LICENSE`](LICENSE).

> PackAssist is an independent portfolio project and is not affiliated with any
> manufacturer. The factory dataset is synthetic and reproducible (seed = 42).
