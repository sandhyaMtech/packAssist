"""Async database and vector-store connection management.

The `Database` class owns the lifecycle of external stateful clients:
- an async SQLAlchemy engine + session factory (PostgreSQL)
- an async Qdrant client (vector database)

Why a class instead of module-level globals?
- Deterministic startup/shutdown: `connect()` / `disconnect()` are driven by the
  FastAPI lifespan, so connections open exactly once and close cleanly.
- Testability: a fresh `Database` can be constructed with test settings without
  import-time side effects.
- Health checks: `ping_postgres()` / `ping_qdrant()` give the readiness endpoint
  a cheap liveness probe without leaking client details into the API layer.

A single shared instance is exposed via `get_database()` and consumed through
FastAPI dependencies. Concrete repositories in later modules will request a
session through `get_db_session()`.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from qdrant_client import AsyncQdrantClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config.settings import Settings, get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class Database:
    """Owns async PostgreSQL and Qdrant clients and their lifecycle."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None
        self._qdrant: AsyncQdrantClient | None = None

    # ---- lifecycle ------------------------------------------------------
    def connect(self) -> None:
        """Create the engine, session factory and Qdrant client.

        Cheap and non-blocking: no network I/O happens until first use. This is
        safe to call during application startup.
        """
        if self._settings.is_sqlite:
            # SQLite (self-contained deploy): no server-style connection pool.
            self._engine = create_async_engine(self._settings.postgres_dsn, echo=False)
        else:
            self._engine = create_async_engine(
                self._settings.postgres_dsn,
                echo=False,
                pool_pre_ping=True,  # transparently recycle stale connections
                pool_size=10,
                max_overflow=20,
            )
        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
        if self._settings.qdrant_path:
            # Embedded on-disk Qdrant is used directly by the RAG layer; there is
            # no server client to hold here.
            self._qdrant = None
        else:
            self._qdrant = AsyncQdrantClient(
                host=self._settings.qdrant_host,
                port=self._settings.qdrant_port,
                api_key=self._settings.qdrant_api_key or None,
            )
        logger.info(
            "database.connected",
            postgres_host=self._settings.postgres_host,
            qdrant_host=self._settings.qdrant_host,
        )

    async def disconnect(self) -> None:
        """Dispose the engine and close the Qdrant client."""
        if self._engine is not None:
            await self._engine.dispose()
            self._engine = None
        if self._qdrant is not None:
            await self._qdrant.close()
            self._qdrant = None
        logger.info("database.disconnected")

    # ---- accessors ------------------------------------------------------
    @property
    def engine(self) -> AsyncEngine:
        if self._engine is None:
            raise RuntimeError("Database.connect() must be called before use.")
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        if self._session_factory is None:
            raise RuntimeError("Database.connect() must be called before use.")
        return self._session_factory

    @property
    def qdrant(self) -> AsyncQdrantClient:
        if self._qdrant is None:
            raise RuntimeError("Database.connect() must be called before use.")
        return self._qdrant

    # ---- health probes --------------------------------------------------
    async def ping_postgres(self) -> bool:
        """Return True if a trivial `SELECT 1` succeeds."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("SELECT 1"))
            return True
        except Exception as exc:  # noqa: BLE001 - health probe must not raise
            logger.warning("healthcheck.postgres_failed", error=str(exc))
            return False

    async def ping_qdrant(self) -> bool:
        """Return True if Qdrant responds to a collections listing."""
        if self._settings.qdrant_path:
            # Embedded on-disk Qdrant — no server to probe; assume available.
            return True
        try:
            await self.qdrant.get_collections()
            return True
        except Exception as exc:  # noqa: BLE001 - health probe must not raise
            logger.warning("healthcheck.qdrant_failed", error=str(exc))
            return False


# Process-wide singleton, wired up during application startup (lifespan).
_database: Database | None = None


def get_database() -> Database:
    """Return the shared Database instance, creating it lazily if needed."""
    global _database
    if _database is None:
        _database = Database(get_settings())
    return _database


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a transactional async session.

    Usage in later modules:
        async def handler(session: AsyncSession = Depends(get_db_session)): ...
    """
    session_factory = get_database().session_factory
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
