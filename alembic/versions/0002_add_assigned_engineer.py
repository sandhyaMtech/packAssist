"""add assigned_engineer to maintenance_tickets

Module 4 (Maintenance MCP server) introduces work-order assignment. This adds a
nullable ``assigned_engineer`` column plus a supporting index for
"tickets assigned to engineer X" queries.

The column is nullable with no server default, so the migration is safe to apply
to a populated table (existing tickets become unassigned = NULL) without a table
rewrite or downtime.

Revision ID: 0002_add_assigned_engineer
Revises: 0001_initial_factory_schema
Create Date: 2026-07-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_add_assigned_engineer"
down_revision: str | None = "0001_initial_factory_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "maintenance_tickets",
        sa.Column("assigned_engineer", sa.String(length=120), nullable=True),
    )
    op.create_index(
        "ix_tickets_assigned_engineer",
        "maintenance_tickets",
        ["assigned_engineer"],
    )


def downgrade() -> None:
    op.drop_index("ix_tickets_assigned_engineer", table_name="maintenance_tickets")
    op.drop_column("maintenance_tickets", "assigned_engineer")
