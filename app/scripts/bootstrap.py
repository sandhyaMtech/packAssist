"""Self-contained deploy bootstrap: create the schema and seed demo data.

Used by the single-container deployment (SQLite + embedded Qdrant). It creates
the tables via ``Base.metadata.create_all`` (works on SQLite, unlike the
Postgres-specific Alembic migrations) and seeds the deterministic demo dataset
if the database is empty. Idempotent — safe to run on every container start.

    python -m app.scripts.bootstrap
"""

from __future__ import annotations

import asyncio

from sqlalchemy import func, select

from app.core.logging import configure_logging, get_logger
from app.database.seed_data import build_dataset
from app.database.session import get_database
from app.models import Base, Machine

logger = get_logger(__name__)


async def _bootstrap() -> None:
    database = get_database()
    database.connect()
    try:
        async with database.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with database.session_factory() as session:
            count = (
                await session.execute(select(func.count()).select_from(Machine))
            ).scalar_one()
            if count and count > 0:
                logger.info("bootstrap.skipped", machines=count)
                print(f"bootstrap: {count} machines already present; skipping seed.")
                return

            data = build_dataset(seed=42)
            for key in ("machines", "operators", "jobs", "tickets", "downtime"):
                session.add_all(data[key])
            await session.commit()
            logger.info("bootstrap.seeded")
            print("bootstrap: schema created and demo dataset seeded.")
    finally:
        await database.disconnect()


def main() -> None:
    configure_logging()
    asyncio.run(_bootstrap())


if __name__ == "__main__":
    main()
