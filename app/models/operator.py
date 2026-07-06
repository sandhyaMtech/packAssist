"""Operator ORM model.

A shop-floor operator assigned to a production line and a shift. `assigned_line`
reuses the shared `ProductionLine` vocabulary so operators and machines can be
joined on line membership (e.g. "who is on Line-A during the night shift"). This
is a soft association by controlled value rather than a hard FK, because an
operator is assigned to a *line*, not to a specific machine row.
"""

from __future__ import annotations

from sqlalchemy import Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin
from app.models.enums import ProductionLine, Shift
from app.models.types import enum_column


class Operator(Base, TimestampMixin):
    """A factory operator."""

    __tablename__ = "operators"

    operator_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    shift: Mapped[Shift] = mapped_column(
        enum_column(Shift, "operator_shift"),
        nullable=False,
    )
    assigned_line: Mapped[ProductionLine] = mapped_column(
        enum_column(ProductionLine, "production_line"),
        nullable=False,
    )

    __table_args__ = (
        # Staffing lookups: "operators on line X for shift Y".
        Index("ix_operators_line_shift", "assigned_line", "shift"),
    )

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<Operator {self.operator_id} {self.name} [{self.shift}]>"
