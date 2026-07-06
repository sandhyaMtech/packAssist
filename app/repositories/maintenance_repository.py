"""Maintenance-ticket (work-order) data-access repository."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MaintenanceTicket, TicketStatus


class MaintenanceRepository:
    """Read/write access to the ``maintenance_tickets`` table."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, ticket_id: int) -> MaintenanceTicket | None:
        """Return a single ticket by primary key, or None."""
        return await self._session.get(MaintenanceTicket, ticket_id)

    async def add(self, ticket: MaintenanceTicket) -> MaintenanceTicket:
        """Stage a new ticket and populate its generated id/defaults via flush.

        The surrounding service owns the commit, so this only flushes.
        """
        self._session.add(ticket)
        await self._session.flush()
        await self._session.refresh(ticket)
        return ticket

    async def list_by_statuses(
        self,
        statuses: Sequence[TicketStatus],
        *,
        machine_id: int | None = None,
        engineer: str | None = None,
        unassigned: bool = False,
    ) -> list[MaintenanceTicket]:
        """Return tickets in the given statuses, optionally scoped to a machine,
        the engineer they are assigned to, or only those not yet assigned.

        Ordered by most-recent creation so the freshest open work surfaces first.
        """
        stmt = select(MaintenanceTicket).where(
            MaintenanceTicket.status.in_(list(statuses))
        )
        if machine_id is not None:
            stmt = stmt.where(MaintenanceTicket.machine_id == machine_id)
        if engineer is not None:
            stmt = stmt.where(MaintenanceTicket.assigned_engineer == engineer)
        if unassigned:
            stmt = stmt.where(MaintenanceTicket.assigned_engineer.is_(None))
        stmt = stmt.order_by(MaintenanceTicket.created_at.desc())
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
