"""Downtime-event data-access repository."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DowntimeEvent


class DowntimeRepository:
    """Write access to the ``downtime_events`` table."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, event: DowntimeEvent) -> DowntimeEvent:
        """Persist a new downtime event and populate its generated fields.

        Uses ``flush`` (not ``commit``) so the surrounding service controls the
        transaction boundary; ``refresh`` loads the DB-assigned ``event_id`` and
        server defaults.
        """
        self._session.add(event)
        await self._session.flush()
        await self._session.refresh(event)
        return event
