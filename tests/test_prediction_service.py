"""Tests for the PredictionService (ML + DB integration)."""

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
from app.services import PredictionService
from app.services.exceptions import MachineNotFoundError, ModelNotTrainedError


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
def service(session_factory, trained_model, tmp_path) -> PredictionService:
    # Inject the preloaded model so no artifact file is needed.
    return PredictionService(
        session_factory,
        model_path=tmp_path / "unused.joblib",
        model=trained_model,
    )


async def test_predict_returns_valid_dto(service: PredictionService) -> None:
    dto = await service.predict_failure_risk(1)
    assert dto.machine_id == 1
    assert dto.machine_name
    assert 0.0 <= dto.failure_probability <= 1.0
    assert dto.risk_level in set(RiskLevel)
    assert 1 <= len(dto.top_factors) <= 3
    assert dto.recommendation
    assert 0.0 <= dto.model_accuracy <= 1.0


async def test_risk_level_matches_probability(service: PredictionService) -> None:
    dto = await service.predict_failure_risk(2)
    p = dto.failure_probability
    expected = (
        RiskLevel.HIGH if p >= 0.67 else RiskLevel.MEDIUM if p >= 0.34 else RiskLevel.LOW
    )
    assert dto.risk_level is expected


async def test_unknown_machine_raises(service: PredictionService) -> None:
    with pytest.raises(MachineNotFoundError):
        await service.predict_failure_risk(9999)


async def test_missing_model_raises(session_factory, tmp_path) -> None:
    svc = PredictionService(session_factory, model_path=tmp_path / "nope.joblib")
    with pytest.raises(ModelNotTrainedError):
        await svc.predict_failure_risk(1)
