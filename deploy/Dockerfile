# ============================================================================
# PackAssist — single-container deployment for Hugging Face Spaces (free tier).
#
# One container runs everything: the FastAPI backend + the built React frontend
# (same origin, no CORS), a built-in SQLite database, an embedded on-disk Qdrant,
# and the trained ML model (baked at build). The only external dependency is the
# free Groq LLM API (set GROQ_API_KEY as a Space secret).
#
# HOW TO USE: create a Hugging Face "Docker" Space, add this file as `Dockerfile`
# and the accompanying `README.md`, replace YOUR_USERNAME below with your GitHub
# username, and set the GROQ_API_KEY secret. See docs/DEPLOY.md for full steps.
# ============================================================================

# ---- Stage 1: build the React frontend ------------------------------------
FROM node:20-slim AS frontend
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /fe
# 🔧 EDIT: replace YOUR_USERNAME with your GitHub username.
RUN git clone --depth 1 https://github.com/YOUR_USERNAME/packassist.git repo
WORKDIR /fe/repo/frontend
# Empty VITE_API_BASE_URL => the app calls the API on its own origin.
RUN npm install && npm run build

# ---- Stage 2: backend runtime ---------------------------------------------
FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/tmp/hf \
    SENTENCE_TRANSFORMERS_HOME=/tmp/hf

RUN apt-get update && apt-get install -y --no-install-recommends git build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
# 🔧 EDIT: replace YOUR_USERNAME with your GitHub username.
RUN git clone --depth 1 https://github.com/YOUR_USERNAME/packassist.git .

RUN pip install --upgrade pip && pip install -r requirements.txt

# Built frontend from stage 1, served by FastAPI.
COPY --from=frontend /fe/repo/frontend/dist ./frontend_dist

# Train the failure-prediction model at build (uses synthetic data — no DB).
RUN python -m app.ml.train

# Self-contained runtime config: SQLite + embedded Qdrant + same-origin frontend.
ENV DATABASE_URL="sqlite+aiosqlite:////tmp/packassist.db" \
    QDRANT_PATH="/tmp/qdrant_data" \
    FRONTEND_DIST="/app/frontend_dist" \
    APP_ENV="production" \
    LOG_JSON="true" \
    AGENT_PROVIDER="groq" \
    AGENT_MODEL_NAME="llama-3.3-70b-versatile"

# Hugging Face Spaces expect the app on port 7860.
EXPOSE 7860

# Bootstrap the DB (required) → ingest manuals into embedded Qdrant (best effort)
# → serve. GROQ_API_KEY is injected as a Space secret at runtime.
CMD sh -c "python -m app.scripts.bootstrap && (python -m app.rag.ingest || echo 'ingest skipped') && uvicorn app.main:app --host 0.0.0.0 --port 7860"
