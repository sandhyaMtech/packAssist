"""Async database seeder.

Populates the factory schema with the reproducible dataset from `seed_data`.

Run it (after migrations) with:
    python -m app.database.seed          # seed if empty
    python -m app.database.seed --force  # wipe factory tables, then reseed

Idempotency: by default the seeder refuses to run if machines already exist, so
re-running it in a dev loop won't create duplicates. `--force` truncates the five
factory tables first (respecting FK order via CASCADE) for a clean reseed.
"""

from __future__ import annotations

import argparse
import asyncio

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import configure_logging, get_logger
from app.database.seed_data import build_dataset
from app.database.session import get_database
from app.models import Machine

logger = get_logger(__name__)

# Order matters for truncation only as documentation; CASCADE handles children.
_FACTORY_TABLES = (
    "downtime_events",
    "maintenance_tickets",
    "production_jobs",
    "operators",
    "machines",
)


async def _machine_count(session: AsyncSession) -> int:
    result = await session.execute(select(func.count()).select_from(Machine))
    return int(result.scalar_one())


async def _truncate(session: AsyncSession) -> None:
    """Remove all rows from the factory tables (dev-only convenience)."""
    tables = ", ".join(_FACTORY_TABLES)
    await session.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))
    logger.info("seed.truncated", tables=_FACTORY_TABLES)


async def seed(*, force: bool = False, seed_value: int = 42) -> dict[str, int]:
    """Seed the database. Returns a dict of inserted row counts per entity."""
    database = get_database()
    database.connect()
    try:
        async with database.session_factory() as session:
            if force:
                await _truncate(session)
            elif await _machine_count(session) > 0:
                logger.warning("seed.skipped", reason="machines already present")
                return {}

            dataset = build_dataset(seed=seed_value)
            # Adding machines cascades to their jobs/tickets/downtime; operators
            # are independent. Add all roots explicitly to be unambiguous.
            session.add_all(dataset["machines"])
            session.add_all(dataset["operators"])
            session.add_all(dataset["jobs"])
            session.add_all(dataset["tickets"])
            session.add_all(dataset["downtime"])
            await session.commit()

            counts = {key: len(value) for key, value in dataset.items()}
            logger.info("seed.completed", **counts)
            return counts
    finally:
        await database.disconnect()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the PackAssist factory database.")
    parser.add_argument("--force", action="store_true", help="truncate then reseed")
    parser.add_argument("--seed", type=int, default=42, help="RNG seed for reproducibility")
    args = parser.parse_args()

    configure_logging()
    counts = asyncio.run(seed(force=args.force, seed_value=args.seed))
    if counts:
        print("Seeded:", counts)
    else:
        print("Nothing seeded (database already populated; use --force to reseed).")


if __name__ == "__main__":
    main()
