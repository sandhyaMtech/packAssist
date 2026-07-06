"""Shared pytest fixtures.

`client` builds the real app via the factory and drives it through FastAPI's
`TestClient`, which exercises the full lifespan (startup/shutdown). No live
Postgres/Qdrant is required for the liveness test because `connect()` opens
clients lazily and never performs I/O until a query is issued.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client
