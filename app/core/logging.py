"""Structured logging configuration.

We use `structlog` layered on top of the stdlib logging module so that:
- In development (`LOG_JSON=false`) logs are colourized, human-readable console
  lines.
- In production (`LOG_JSON=true`) logs are single-line JSON, ready to be ingested
  by log aggregators (ELK, Loki, CloudWatch, etc.).

`configure_logging()` is idempotent and must be called once at startup before any
logger is used. Elsewhere, obtain a logger with `get_logger(__name__)`.
"""

from __future__ import annotations

import logging
import sys

import structlog

from app.config.settings import LogLevel


def configure_logging(*, level: LogLevel = "INFO", json_logs: bool = False) -> None:
    """Configure stdlib logging and structlog processors.

    Args:
        level: Minimum log level to emit.
        json_logs: If True emit JSON (production); otherwise pretty console output.
    """
    log_level = getattr(logging, level, logging.INFO)

    # Route the stdlib root logger to stdout so uvicorn/SQLAlchemy logs share the
    # same sink and formatting pipeline.
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=log_level,
        force=True,
    )

    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    renderer: structlog.types.Processor = (
        structlog.processors.JSONRenderer()
        if json_logs
        else structlog.dev.ConsoleRenderer(colors=True)
    )

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(log_level),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str | None = None) -> structlog.stdlib.BoundLogger:
    """Return a bound structlog logger."""
    return structlog.get_logger(name)
