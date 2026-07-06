"""Repository layer: the ONLY place that issues SQL against the ORM models.

Repositories encapsulate persistence concerns so the service layer depends on
intention-revealing methods (``get_by_id``, ``queue_for_line``) rather than raw
queries. Each repository is constructed with an ``AsyncSession`` and never opens
or commits transactions itself -- that lifecycle belongs to the service layer.
"""

from app.repositories.downtime_repository import DowntimeRepository
from app.repositories.job_repository import JobRepository
from app.repositories.machine_repository import MachineRepository
from app.repositories.maintenance_repository import MaintenanceRepository

__all__ = [
    "MachineRepository",
    "JobRepository",
    "DowntimeRepository",
    "MaintenanceRepository",
]
