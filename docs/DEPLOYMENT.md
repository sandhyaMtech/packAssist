# PackAssist — Deployment & Environment Guide

Everything needed to run PackAssist locally, in Docker, and toward production:
prerequisites, environment configuration, the **bootstrap ordering** (which
matters), Docker instructions, the frontend, verification, and production
hardening notes.

- [1. Prerequisites](#1-prerequisites)
- [2. Environment configuration](#2-environment-configuration)
- [3. Bootstrap ordering (important)](#3-bootstrap-ordering-important)
- [4. Local deployment (no Docker)](#4-local-deployment-no-docker)
- [5. Docker deployment](#5-docker-deployment)
- [6. Frontend deployment](#6-frontend-deployment)
- [7. Verification & smoke tests](#7-verification--smoke-tests)
- [8. Production hardening checklist](#8-production-hardening-checklist)
- [9. Troubleshooting](#9-troubleshooting)

---

## 1. Prerequisites

| Path | Requirements |
|------|--------------|
| **Docker (recommended)** | Docker Engine + Docker Compose v2 |
| **Local backend** | Python **3.12**, PostgreSQL 16, Qdrant 1.10 |
| **Frontend** | Node.js ≥ 18, npm |
| **Agent (runtime)** | A **free** `GROQ_API_KEY` (get one at https://console.groq.com/keys) — required for `/chat`; **not** required for tests or `/health` |

The agent uses **Groq** by default (`AGENT_PROVIDER=groq`,
`AGENT_MODEL_NAME=llama-3.3-70b-versatile`) because Groq's API has a free tier and
supports tool calling — so the entire stack runs at no cost (PostgreSQL, Qdrant,
the embedding model and the ML model all run locally). Set
`AGENT_PROVIDER=anthropic` (with `ANTHROPIC_API_KEY`) to use Claude instead, or
point `AGENT_MODEL_NAME` at any current Groq tool-use model.

---

## 2. Environment configuration

All backend configuration is environment-driven and validated by
`app/config/settings.py` (plus per-domain settings for RAG, ML, and the agent).
Copy the template and edit:

```bash
cp .env.example .env
```

### Backend variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `APP_NAME` | `PackAssist` | Service name |
| `APP_ENV` | `local` | `local` \| `staging` \| `production` (disables `/docs` in prod) |
| `DEBUG` | `true` | Debug flag |
| `LOG_LEVEL` | `INFO` | `DEBUG`\|`INFO`\|`WARNING`\|`ERROR` |
| `LOG_JSON` | `false` | `true` = JSON logs for aggregators (prod) |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | HTTP bind |
| `POSTGRES_HOST` | `postgres` | DB host (`localhost` when running the app outside Docker) |
| `POSTGRES_PORT` | `5432` | DB port |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` | `packassist` / `packassist` | DB credentials |
| `POSTGRES_DB` | `packassist` | Database name |
| `QDRANT_HOST` | `qdrant` | Vector DB host (`localhost` outside Docker) |
| `QDRANT_PORT` | `6333` | Vector DB port |
| `QDRANT_API_KEY` | *(empty)* | Set for Qdrant Cloud |

### Feature-domain variables (all optional; sensible defaults)

| Prefix | Examples | Purpose |
|--------|----------|---------|
| `RAG_` | `RAG_EMBEDDING_MODEL`, `RAG_CHUNK_SIZE=800`, `RAG_TOP_K=4`, `RAG_COLLECTION_NAME` | Retrieval pipeline tuning |
| `ML_` | `ML_MODEL_PATH`, `ML_DATASET_SIZE=5000`, `ML_MEDIUM_RISK_THRESHOLD=0.34`, `ML_HIGH_RISK_THRESHOLD=0.67` | Model + risk banding |
| `AGENT_` | `AGENT_PROVIDER=groq`, `AGENT_MODEL_NAME=llama-3.3-70b-versatile`, `AGENT_TEMPERATURE=0.0`, `AGENT_MAX_ITERATIONS=8` | Provider, model + guards |
| *(runtime)* | `GROQ_API_KEY` (default) or `ANTHROPIC_API_KEY` | LLM credential — free from console.groq.com (never commit) |

### Frontend variables (`frontend/.env`)

| Variable | Default | Purpose |
|----------|---------|---------|
| `VITE_API_BASE_URL` | *(empty)* | Absolute backend URL; empty = relative (dev proxy) |
| `VITE_PROXY_TARGET` | `http://localhost:8000` | Dev proxy target |
| `VITE_MACHINE_COUNT` | `20` | Upper bound of the asset selector (matches the seed) |

> `.env` is git-ignored and must never be committed. `GROQ_API_KEY` (or
> `ANTHROPIC_API_KEY`) should be injected via your orchestrator's secret store in
> production, not a file.

---

## 3. Bootstrap ordering (important)

The model artifact and the Qdrant collection are **not** in the repo (they are
generated). Run these once, in order, after the databases are up:

```
1. alembic upgrade head          # create the schema
2. python -m app.database.seed   # seed 20 machines / 100 jobs / 30 tickets / ...
3. python -m app.rag.ingest      # build the Qdrant "machine_manuals" collection
4. python -m app.ml.train        # train + export app/ml/artifacts/failure_model.joblib
```

Until steps 3–4 run, `search_manuals` and `predict_failure_risk` return clear
"not available" errors rather than crashing — the service starts regardless.

---

## 4. Local deployment (no Docker)

```bash
# 1) create env + install
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
#   edit .env: set POSTGRES_HOST=localhost and QDRANT_HOST=localhost

# 2) start infra (any way you like), e.g. via compose:
docker compose up -d postgres qdrant

# 3) bootstrap (see section 3)
alembic upgrade head
python -m app.database.seed
python -m app.rag.ingest
python -m app.ml.train

# 4) run the API
export GROQ_API_KEY=...              # free key: https://console.groq.com/keys
uvicorn app.main:app --reload       # http://localhost:8000  ·  /docs
```

---

## 5. Docker deployment

`docker-compose.yml` defines three services: **api** (:8000), **postgres**
(:5432), **qdrant** (:6333). The API waits for Postgres to be healthy before
starting; the image is multi-stage and runs as a non-root user.

```bash
cp .env.example .env
docker compose up --build
```

Compose overrides `POSTGRES_HOST=postgres` and `QDRANT_HOST=qdrant` (the in-network
service names), so your `.env` host values are used only for host-side tooling.

### Bootstrap inside the container

```bash
docker compose exec api alembic upgrade head
docker compose exec api python -m app.database.seed
docker compose exec api python -m app.rag.ingest      # downloads the embedding model once
docker compose exec api python -m app.ml.train
```

### Provide the LLM key

Add `GROQ_API_KEY` to `.env` (compose passes it via `env_file`) — get a free key
at https://console.groq.com/keys. Without it, `/health` works but `/chat` returns a
clear error at request time. (To use Claude instead, set `AGENT_PROVIDER=anthropic`
and `ANTHROPIC_API_KEY`.)

### Image details

- **Multi-stage build:** dependencies compiled in a builder stage, copied into a
  slim runtime; smaller image, clean dependency contract.
- **Non-root runtime user** (`app`) for a reduced attack surface.
- **Container `HEALTHCHECK`** hits `/health` every 30 s.
- **Volumes** `postgres_data` and `qdrant_data` persist state across restarts.

### Running the MCP servers standalone (optional)

The agent uses in-process tools by default. To run the servers as independent
processes (e.g. with the MCP Inspector or the stdio transport):

```bash
python -m app.mcp_server.server                 # machine-data server
python -m app.mcp_server.maintenance_server     # maintenance server
# or, with the Inspector:
mcp dev app/mcp_server/server.py
```

---

## 6. Frontend deployment

**Development**

```bash
cd frontend
cp .env.example .env
npm install
npm run dev            # http://localhost:5173 (proxies /chat + /health to :8000)
```

**Production build**

```bash
cd frontend
npm run build         # tsc --noEmit + vite build -> dist/
npm run preview       # serve the build locally to verify
```

Deploy the static `dist/` behind any web server/CDN. Because the backend has no
CORS middleware, either **serve the frontend on the same origin** as the API
(recommended — reverse-proxy `/chat` and `/health` to the backend) or set
`VITE_API_BASE_URL` to an absolute URL and add CORS at your edge/proxy (not a
backend code change).

---

## 7. Verification & smoke tests

```bash
# liveness (no dependencies, no key)
curl http://localhost:8000/health           # {"status":"healthy"}

# readiness (checks Postgres + Qdrant; 200 healthy / 503 degraded)
curl -i http://localhost:8000/health/ready

# chat (requires GROQ_API_KEY + bootstrap complete)
curl -sX POST localhost:8000/chat -H 'content-type: application/json' \
     -d '{"message":"Which running machines are at risk of failing?"}'

# streaming
curl -N -X POST localhost:8000/chat/stream -H 'content-type: application/json' \
     -d '{"message":"Is machine 5 going to fail?"}'
```

Automated: `pytest -v` (65 tests, hermetic). Frontend: `npm run typecheck && npm run build`.

---

## 8. Production hardening checklist

These are **recommendations** for a real deployment; the reference build is
intentionally minimal. (Backend changes below are *not* part of this module — see
[ROADMAP](ROADMAP.md).)

- [ ] **Secrets** via a managed secret store (not `.env`); rotate `GROQ_API_KEY`.
- [ ] **Set `APP_ENV=production`** (disables `/docs`, `/redoc`) and `LOG_JSON=true`.
- [ ] **Authentication & RBAC** in front of `/chat` (the reference API is unauthenticated).
- [ ] **Rate limiting** — especially on the write-capable maintenance tools.
- [ ] **Shared session store** (Redis or a LangGraph checkpointer) instead of the
      in-memory `SessionStore`, for horizontal scaling and durable history.
- [ ] **Human-in-the-loop approval** before write tools (LangGraph checkpointer/interrupt).
- [ ] **TLS termination** and a reverse proxy (same-origin frontend + API).
- [ ] **DB migrations in the release pipeline** (`alembic upgrade head` as a job).
- [ ] **Model lifecycle** — version `failure_model.joblib`, monitor drift, schedule retrains.
- [ ] **Observability** — ship structlog JSON to your aggregator; add metrics/tracing.
- [ ] **Backups** for `postgres_data` and `qdrant_data`.
- [ ] **Resource limits** and autoscaling for the API and (if standalone) MCP servers.

---

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `/chat` returns 500/`RuntimeError` | `GROQ_API_KEY` unset (or wrong `AGENT_PROVIDER`) | Set `GROQ_API_KEY`; `langchain-groq` is already in requirements |
| `/chat` errors with model not found | Groq deprecated the default model | Set `AGENT_MODEL_NAME` to a current Groq tool-use model (console.groq.com) |
| `predict_failure_risk` errors | Model not trained | `python -m app.ml.train` |
| `search_manuals` empty/errors | Collection not ingested | `python -m app.rag.ingest` |
| `/health/ready` → 503 | Postgres or Qdrant unreachable | Check services + host/port env |
| `pip install` resolution error | Stale lockstep | Ensure `httpx==0.27.2` (compatible with `mcp` and Starlette) |
| Frontend can't reach API | Proxy/base URL | Check `VITE_PROXY_TARGET` (dev) or `VITE_API_BASE_URL` (prod) |
| Partial `frontend/node_modules` | Interrupted install | `rm -rf frontend/node_modules && npm install` |
