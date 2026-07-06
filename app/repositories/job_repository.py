"""Production-job data-access repository."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    JobPriority,
    JobStatus,
    Machine,
    ProductionJob,
    ProductionLine,
)

# Logical priority ordering (critical first). Enum values sort alphabetically in
# SQL, which is not the business order, so we rank explicitly.
_PRIORITY_RANK = case(
    (ProductionJob.priority == JobPriority.CRITICAL, 0),
    (ProductionJob.priority == JobPriority.HIGH, 1),
    (ProductionJob.priority == JobPriority.MEDIUM, 2),
    (ProductionJob.priority == JobPriority.LOW, 3),
    else_=4,
)


class JobRepository:
    """Read access to the ``production_jobs`` table."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def queue_for_line(
        self,
        line: ProductionLine,
        statuses: Sequence[JobStatus],
    ) -> list[ProductionJob]:
        """Return the job queue for a production line.

        Jobs are selected by joining to their assigned machine and filtering on
        that machine's line, then ordered by business priority and due date.
        """
        stmt = (
            select(ProductionJob)
            .join(Machine, ProductionJob.assigned_machine == Machine.machine_id)
            .where(
                Machine.production_line == line,
                ProductionJob.status.in_(list(statuses)),
            )
            .order_by(_PRIORITY_RANK, ProductionJob.due_date)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
