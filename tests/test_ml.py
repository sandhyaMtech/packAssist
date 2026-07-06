"""Tests for the predictive-maintenance ML pipeline (dataset, features, model)."""

from __future__ import annotations

import pandas as pd
import pytest

from app.ml.config import RAW_FEATURES, TARGET_COLUMN, MlSettings
from app.ml.dataset import generate_dataset
from app.ml.features import (
    ENGINEERED_FEATURES,
    FEATURE_COLUMNS,
    build_feature_matrix,
    features_from_readings,
)
from app.ml.model import FailureModel, save_artifact
from app.ml.train import train_model


@pytest.fixture(scope="module")
def small_settings() -> MlSettings:
    # Small dataset keeps training fast in CI.
    return MlSettings(dataset_size=1200, n_estimators=120, random_state=42)


def test_dataset_shape_and_label() -> None:
    df = generate_dataset(500, random_state=1)
    assert list(df.columns) == list(RAW_FEATURES) + [TARGET_COLUMN]
    assert set(df[TARGET_COLUMN].unique()) <= {0, 1}
    assert 0.05 < df[TARGET_COLUMN].mean() < 0.95  # both classes present


def test_feature_engineering_parity() -> None:
    df = generate_dataset(50, random_state=2)
    matrix = build_feature_matrix(df)
    assert list(matrix.columns) == FEATURE_COLUMNS
    assert not matrix.isna().any().any()
    for col in ENGINEERED_FEATURES:
        assert col in matrix.columns

    # Serving path produces the same columns/order as training.
    readings = {f: float(df.iloc[0][f]) for f in RAW_FEATURES}
    one = features_from_readings(readings)
    assert list(one.columns) == FEATURE_COLUMNS
    assert len(one) == 1


def test_cleaning_handles_nulls() -> None:
    df = generate_dataset(20, random_state=3)
    df.loc[0, "temperature"] = None
    matrix = build_feature_matrix(df)
    assert not matrix.isna().any().any()


def test_train_produces_reasonable_metrics(small_settings: MlSettings) -> None:
    model, metrics = train_model(small_settings)
    assert metrics["accuracy"] > 0.65
    assert 0.0 <= metrics["precision"] <= 1.0
    assert 0.0 <= metrics["recall"] <= 1.0
    cm = metrics["confusion_matrix"]
    assert len(cm) == 2 and len(cm[0]) == 2
    # Feature importances cover every feature and sum to ~1.
    importances = model.feature_importances
    assert set(importances) == set(FEATURE_COLUMNS)
    assert abs(sum(importances.values()) - 1.0) < 1e-6


def test_model_roundtrip(tmp_path, small_settings: MlSettings) -> None:
    model, _ = train_model(small_settings)
    path = tmp_path / "m.joblib"
    save_artifact(model._artifact, path)  # noqa: SLF001 - test owns the artifact
    loaded = FailureModel.load(path)

    readings = {
        "temperature": 95.0, "vibration": 8.0, "rpm": 2600.0,
        "operating_hours": 20000.0, "motor_current": 55.0,
        "pressure": 9.0, "humidity": 80.0,
    }
    prob = loaded.predict_proba_from_readings(readings)
    assert 0.0 <= prob <= 1.0


def test_load_missing_model_raises(tmp_path) -> None:
    with pytest.raises(FileNotFoundError):
        FailureModel.load(tmp_path / "does_not_exist.joblib")
