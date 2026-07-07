"""Application factory and ASGI entrypoint.

`create_app()` builds a fully-wired FastAPI instance. Using a factory (rather than
a module-level `app = FastAPI()`) keeps construction explicit and lets tests build
isolated app instances. `app` is exposed at module level for uvicorn/Docker
(`uvicorn app.main:app`).
"""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.responses import FileResponse

from app import __version__
from app.api.errors import register_exception_handlers
from app.api.router import api_router
from app.config.settings import Settings, get_settings
from app.core.lifespan import lifespan
from app.core.logging import configure_logging


def _mount_frontend(app: FastAPI, dist: str) -> None:
    """Serve the built React SPA from the API origin (no CORS needed).

    API routes are already registered, so this catch-all only handles GETs the
    API didn't match: it returns the requested static file if it exists, else
    ``index.html`` (client-side routing fallback).
    """
    index = os.path.join(dist, "index.html")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str) -> FileResponse:
        candidate = os.path.join(dist, full_path)
        if full_path and os.path.isfile(candidate):
            return FileResponse(candidate)
        return FileResponse(index)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = settings or get_settings()

    configure_logging(level=settings.log_level, json_logs=settings.log_json)

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        # Hide interactive docs in production for a smaller attack surface.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        lifespan=lifespan,
    )

    app.include_router(api_router)
    register_exception_handlers(app)

    # In self-contained deploys, serve the built frontend from the same origin.
    if settings.frontend_dist and os.path.isdir(settings.frontend_dist):
        _mount_frontend(app, settings.frontend_dist)

    return app


app = create_app()


def run() -> None:
    """Run the app with uvicorn. Entrypoint for `python -m app.main`."""
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=not settings.is_production,
        log_config=None,  # defer to our structlog pipeline
    )


if __name__ == "__main__":
    run()
