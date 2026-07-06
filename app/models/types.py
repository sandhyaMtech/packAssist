"""Reusable column type helpers.

`enum_column` wraps SQLAlchemy's `Enum` so the database stores the enum member's
*value* (e.g. "running", "Line-A") rather than its *name* (e.g. "RUNNING",
"LINE_A"), which is SQLAlchemy's default. Storing values keeps the raw SQL and
MCP query results human-readable and matches what API/JSON consumers expect.

This is centralized here (DRY) so every enum column in the schema is defined
consistently — a single place to change enum behaviour for the whole model.
"""

from __future__ import annotations

from enum import Enum as PyEnum
from typing import TypeVar

from sqlalchemy import Enum as SAEnum

E = TypeVar("E", bound=PyEnum)


def enum_column(enum_cls: type[E], name: str) -> SAEnum:
    """Return a native DB enum column that persists member *values*.

    Args:
        enum_cls: The Python `Enum` subclass to bind.
        name: The database type name (must be unique per distinct enum, and
            shared when the same vocabulary is reused across tables).
    """
    return SAEnum(
        enum_cls,
        name=name,
        native_enum=True,
        values_callable=lambda obj: [member.value for member in obj],
        validate_strings=True,
    )
