"""Tests for the FleetService (fleet-wide predicted-risk sweep)."""

from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.database.seed_data import build_dataset
from app.ml.config import MlSettings
from app.ml.model import FailureModel
from app.ml.train import train_model
from app.models import Base
from app.schemas.prediction import RiskLevel
from app.services import FleetService, PredictionService
from app.services.exceptions import ModelNotTrainedError


@pytest_asyncio.fixture
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine("sqlite+aiosqlite://", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    data = build_dataset(seed=42)
    async with factory() as session:
        for key in ("machines", "operators", "jobs", "tickets", "downtime"):
            session.add_all(data[key])
        await session.commit()
    yield factory
    await engine.dispose()


@pytest.fixture(scope="module")
def trained_model() -> FailureModel:
    model, _ = train_model(MlSettings(dataset_size=1200, n_estimators=120))
    return model


@pytest.fixture
def fleet(session_factory, trained_model, tmp_path) -> FleetService:
    prediction = PredictionService(
        session_factory,
        model_path=tmp_path / "unused.joblib",
        model=trained_model,
    )
    return FleetService(session_factory, prediction_service=prediction)


async def test_fleet_health_covers_all_machines(fleet: FleetService) -> None:
    report = await fleet.fleet_health()
    # Seed dataset has 20 machines.
    assert report.total == 20
    assert len(report.machines) == 20
    # Band counts add up to the total.
    assert report.high + report.medium + report.low == report.total


async def test_fleet_health_is_ranked_desc(fleet: FleetService) -> None:
    report = await fleet.fleet_health()
    probs = [m.failure_probability for m in report.machines]
    assert probs == sorted(probs, reverse=True)
    # Every entry carries identity + a valid risk band.
    top = report.machines[0]
    assert top.machine_name
    assert top.risk_level in set(RiskLevel)
    assert 0.0 <= top.failure_probability <= 1.0


async def test_fleet_health_requires_model(session_factory, tmp_path) -> None:
    prediction = PredictionService(session_factory, model_path=tmp_path / "nope.joblib")
    svc = FleetService(session_factory, prediction_service=prediction)
    with pytest.raises(ModelNotTrainedError):
        await svc.fleet_health()
