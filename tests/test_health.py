"""Tests for the health & readiness endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_returns_healthy(client: TestClient) -> None:
    """GET /health returns 200 with the exact liveness contract."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_readiness_reports_dependencies(client: TestClient) -> None:
    """GET /health/ready returns the readiness schema and probes dependencies.

    With no live Postgres/Qdrant (the default unit-test environment) the probe
    reports the dependencies as down and returns HTTP 503. This proves the
    readiness gate works; run it with `docker compose up` to see a 200.
    """
    response = client.get("/health/ready")

    body = response.json()
    assert set(body.keys()) == {"status", "postgres", "qdrant"}

    if response.status_code == 200:
        assert body == {"status": "healthy", "postgres": "up", "qdrant": "up"}
    else:
        assert response.status_code == 503
        assert body["status"] == "unhealthy"
