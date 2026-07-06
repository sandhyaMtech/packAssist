"""Machine data-access repository."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Machine, MachineStatus


class MachineRepository:
    """Read access to the ``machines`` table."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, machine_id: int) -> Machine | None:
        """Return a single machine by primary key, or None if absent."""
        return await self._session.get(Machine, machine_id)

    async def list_by_status(self, status: MachineStatus) -> list[Machine]:
        """Return all machines in the given operational status, ordered by id."""
        stmt = (
            select(Machine)
            .where(Machine.status == status)
            .order_by(Machine.machine_id)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_all(self) -> list[Machine]:
        """Return every machine, ordered by id (used by the fleet-wide sweep)."""
        stmt = select(Machine).order_by(Machine.machine_id)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
