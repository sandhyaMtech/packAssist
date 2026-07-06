# syntax=docker/dockerfile:1
# ============================================================================
# Multi-stage build for PackAssist.
# Stage 1 (builder): install dependencies into a virtualenv.
# Stage 2 (runtime): copy the venv + app into a slim image, run as non-root.
# ============================================================================

# ---- Stage 1: builder ------------------------------------------------------
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Build tools needed to compile wheels (e.g. asyncpg) that lack prebuilt wheels.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# ---- Stage 2: runtime ------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Non-root user for a smaller security surface.
RUN groupadd --system app && useradd --system --gid app --create-home app

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
# Machine manuals — the corpus the RAG ingestion (app.rag.ingest) reads.
COPY docs/manuals ./docs/manuals

# The runtime user must be able to write the trained model artifact
# (app.ml.train exports failure_model.joblib into this directory).
RUN chown -R app:app /app/app/ml/artifacts

USER app

EXPOSE 8000

# Container-level liveness check hitting the /health endpoint.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; \
sys.exit(0) if urllib.request.urlopen('http://localhost:8000/health').status==200 else sys.exit(1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
