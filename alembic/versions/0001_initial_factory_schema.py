"""initial factory schema: machines, operators, jobs, tickets, downtime

Creates the full Module 1 packaging-factory schema: seven PostgreSQL enum types
and five tables with their indexes and constraints.

The enum types are created explicitly ONCE up front (via ``.create()``), and the
columns reference them with ``create_type=False``. This is required because the
``production_line`` enum is shared by both ``machines`` and ``operators`` — letting
each table auto-create the type would raise "type already exists".

Revision ID: 0001_initial_factory_schema
Revises:
Create Date: 2026-07-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_initial_factory_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# ---- enum type definitions (values match app.models.enums) -----------------
production_line = postgresql.ENUM(
    "Line-A", "Line-B", "Line-C", "Line-D", "Line-E",
    name="production_line",
)
machine_status = postgresql.ENUM(
    "running", "idle", "maintenance", "down",
    name="machine_status",
)
job_priority = postgresql.ENUM(
    "low", "medium", "high", "critical",
    name="job_priority",
)
job_status = postgresql.ENUM(
    "pending", "in_progress", "completed", "cancelled",
    name="job_status",
)
ticket_severity = postgresql.ENUM(
    "low", "medium", "high", "critical",
    name="ticket_severity",
)
ticket_status = postgresql.ENUM(
    "open", "in_progress", "resolved", "closed",
    name="ticket_status",
)
operator_shift = postgresql.ENUM(
    "morning", "afternoon", "night",
    name="operator_shift",
)

_ALL_ENUMS = (
    production_line,
    machine_status,
    job_priority,
    job_status,
    ticket_severity,
    ticket_status,
    operator_shift,
)


def upgrade() -> None:
    bind = op.get_bind()

    # Create enum types once; columns below reference them with create_type=False.
    for enum in _ALL_ENUMS:
        enum.create(bind, checkfirst=True)

    # ---- machines ----------------------------------------------------------
    op.create_table(
        "machines",
        sa.Column("machine_id", sa.Integer(), primary_key=True),
        sa.Column("machine_name", sa.String(length=100), nullable=False),
        sa.Column(
            "production_line",
            postgresql.ENUM(name="production_line", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="machine_status", create_type=False),
            nullable=False,
        ),
        sa.Column("operating_hours", sa.Float(), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("vibration", sa.Float(), nullable=False),
        sa.Column("rpm", sa.Integer(), nullable=False),
        sa.Column("last_service_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("operating_hours >= 0", name="ck_machines_operating_hours_non_negative"),
        sa.CheckConstraint("rpm >= 0", name="ck_machines_rpm_non_negative"),
        sa.CheckConstraint("temperature >= -50 AND temperature <= 300", name="ck_machines_temperature_realistic_range"),
        sa.CheckConstraint("vibration >= 0", name="ck_machines_vibration_non_negative"),
    )
    op.create_index("ix_machines_line_status", "machines", ["production_line", "status"])

    # ---- operators ---------------------------------------------------------
    op.create_table(
        "operators",
        sa.Column("operator_id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "shift",
            postgresql.ENUM(name="operator_shift", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "assigned_line",
            postgresql.ENUM(name="production_line", create_type=False),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_operators_line_shift", "operators", ["assigned_line", "shift"])

    # ---- production_jobs ---------------------------------------------------
    op.create_table(
        "production_jobs",
        sa.Column("job_id", sa.Integer(), primary_key=True),
        sa.Column("product", sa.String(length=120), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column(
            "priority",
            postgresql.ENUM(name="job_priority", create_type=False),
            nullable=False,
        ),
        sa.Column("assigned_machine", sa.Integer(), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column(
            "status",
            postgresql.ENUM(name="job_status", create_type=False),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["assigned_machine"], ["machines.machine_id"],
            name="fk_production_jobs_assigned_machine_machines",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("quantity > 0", name="ck_production_jobs_quantity_positive"),
    )
    op.create_index("ix_production_jobs_assigned_machine", "production_jobs", ["assigned_machine"])
    op.create_index("ix_jobs_status_due", "production_jobs", ["status", "due_date"])
    op.create_index("ix_jobs_priority", "production_jobs", ["priority"])

    # ---- maintenance_tickets ----------------------------------------------
    op.create_table(
        "maintenance_tickets",
        sa.Column("ticket_id", sa.Integer(), primary_key=True),
        sa.Column("machine_id", sa.Integer(), nullable=False),
        sa.Column("issue", sa.String(length=255), nullable=False),
        sa.Column(
            "severity",
            postgresql.ENUM(name="ticket_severity", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "status",
            postgresql.ENUM(name="ticket_status", create_type=False),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["machine_id"], ["machines.machine_id"],
            name="fk_maintenance_tickets_machine_id_machines",
            ondelete="CASCADE",
        ),
    )
    op.create_index("ix_maintenance_tickets_machine_id", "maintenance_tickets", ["machine_id"])
    op.create_index("ix_tickets_status_severity", "maintenance_tickets", ["status", "severity"])

    # ---- downtime_events ---------------------------------------------------
    op.create_table(
        "downtime_events",
        sa.Column("event_id", sa.Integer(), primary_key=True),
        sa.Column("machine_id", sa.Integer(), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["machine_id"], ["machines.machine_id"],
            name="fk_downtime_events_machine_id_machines",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "end_time IS NULL OR end_time >= start_time",
            name="ck_downtime_events_downtime_end_after_start",
        ),
    )
    op.create_index("ix_downtime_events_machine_id", "downtime_events", ["machine_id"])
    op.create_index("ix_downtime_machine_start", "downtime_events", ["machine_id", "start_time"])


def downgrade() -> None:
    op.drop_table("downtime_events")
    op.drop_table("maintenance_tickets")
    op.drop_table("production_jobs")
    op.drop_table("operators")
    op.drop_table("machines")

    bind = op.get_bind()
    for enum in reversed(_ALL_ENUMS):
        enum.drop(bind, checkfirst=True)
