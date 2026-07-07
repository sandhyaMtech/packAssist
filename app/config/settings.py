"""Application settings.

Single source of truth for configuration. Values are loaded from environment
variables (and a local `.env` file for development) and validated by Pydantic v2.

Design decisions (relevant to future modules):
- Settings are grouped by concern (app / server / postgres / qdrant) but kept in
  one flat class so they map 1:1 to environment variables. This keeps the
  12-factor contract simple and makes container configuration transparent.
- `get_settings()` is `lru_cache`d so the object is parsed once per process and
  shared everywhere via dependency injection. Future modules (DB session, MCP
  tools, RAG pipeline) will depend on this single instance rather than reading
  env vars ad hoc.
- Computed DSNs (`postgres_dsn`, `qdrant_url`) live here so no other module has
  to know how to assemble a connection string.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["local", "staging", "production"]
LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR"]


class Settings(BaseSettings):
    """Validated application configuration sourced from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- Application ----
    app_name: str = Field(default="PackAssist")
    app_env: Environment = Field(default="local")
    debug: bool = Field(default=False)
    api_v1_prefix: str = Field(default="/api/v1")
    log_level: LogLevel = Field(default="INFO")
    log_json: bool = Field(default=False)

    # ---- HTTP server ----
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000, ge=1, le=65535)

    # ---- PostgreSQL ----
    postgres_host: str = Field(default="localhost")
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_user: str = Field(default="packassist")
    postgres_password: str = Field(default="packassist")
    postgres_db: str = Field(default="packassist")

    # ---- Qdrant ----
    qdrant_host: str = Field(default="localhost")
    qdrant_port: int = Field(default=6333, ge=1, le=65535)
    qdrant_api_key: str | None = Field(default=None)
    # Deploy override: when set, RAG uses an EMBEDDED, on-disk Qdrant at this path
    # instead of a server (self-contained single-container deployment).
    qdrant_path: str | None = Field(default=None)

    # ---- Deployment overrides ----
    # Full async SQLAlchemy URL. When set (e.g. sqlite+aiosqlite:///./packassist.db)
    # it takes precedence over the POSTGRES_* fields, so the app can run entirely
    # self-contained with no external database.
    database_url: str | None = Field(default=None)
    # Directory of built frontend assets to serve from the API (same-origin). When
    # present, the SPA is served at "/".
    frontend_dist: str | None = Field(default=None)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_production(self) -> bool:
        """True in staging/production; used to tighten defaults (e.g. docs, logs)."""
        return self.app_env in ("staging", "production")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_sqlite(self) -> bool:
        """True when running on SQLite (self-contained deploy mode)."""
        return (self.database_url or "").startswith("sqlite")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def postgres_dsn(self) -> str:
        """Async SQLAlchemy DSN. Uses ``database_url`` when provided, else Postgres."""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def postgres_dsn_sync(self) -> str:
        """Sync DSN (psycopg/asyncpg-free) for Alembic migrations."""
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def qdrant_url(self) -> str:
        """HTTP URL for the Qdrant instance."""
        return f"http://{self.qdrant_host}:{self.qdrant_port}"


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide cached Settings instance.

    Cached so the environment is parsed exactly once. Inject this via FastAPI
    `Depends(get_settings)` or call directly in startup code.
    """
    return Settings()
