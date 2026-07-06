"""Data cleaning and feature engineering.

CRITICAL: this module is the single implementation used by BOTH training and
serving, which prevents train/serve skew (the classic bug where the model is
trained on differently-computed features than it sees in production). The trained
artifact also stores the exact feature-column order.

Engineered features encode domain knowledge that raw sensors alone don't express:
- ``thermal_load``      temperature x rpm  -> heat generated under load
- ``vibration_wear``    vibration x operating_hours -> accumulated mechanical wear
- ``current_per_rpm``   motor_current / rpm -> drawing high current at low speed = strain
- ``pressure_deviation``|pressure - nominal| -> off-nominal pressure in either direction
- ``env_stress``        humidity x temperature -> corrosion/environmental stress
"""

from __future__ import annotations

import pandas as pd

from app.ml.config import RAW_FEATURES

NOMINAL_PRESSURE_BAR = 6.0

ENGINEERED_FEATURES: tuple[str, ...] = (
    "thermal_load",
    "vibration_wear",
    "current_per_rpm",
    "pressure_deviation",
    "env_stress",
)

# Full, ordered feature set the model is trained and served on.
FEATURE_COLUMNS: list[str] = list(RAW_FEATURES) + list(ENGINEERED_FEATURES)


def clean(frame: pd.DataFrame) -> pd.DataFrame:
    """Coerce to numeric, impute missing values, and clip impossible readings.

    Sensors occasionally emit nulls or negative glitches; we median-impute nulls
    and floor physically-impossible negatives at zero so a bad reading cannot
    poison training or a prediction.
    """
    df = frame.copy()
    for column in RAW_FEATURES:
        df[column] = pd.to_numeric(df[column], errors="coerce")
        df[column] = df[column].fillna(df[column].median())
    # Non-negative physical quantities.
    for column in ("temperature", "vibration", "rpm", "operating_hours", "motor_current", "pressure", "humidity"):
        df[column] = df[column].clip(lower=0)
    return df


def add_engineered_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of ``frame`` with the engineered feature columns added."""
    df = frame.copy()
    df["thermal_load"] = df["temperature"] * df["rpm"] / 1000.0
    df["vibration_wear"] = df["vibration"] * df["operating_hours"] / 1000.0
    df["current_per_rpm"] = df["motor_current"] / (df["rpm"] + 1.0)
    df["pressure_deviation"] = (df["pressure"] - NOMINAL_PRESSURE_BAR).abs()
    df["env_stress"] = df["humidity"] * df["temperature"] / 100.0
    return df


def build_feature_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    """Clean + engineer + select the ordered feature columns (no target)."""
    engineered = add_engineered_features(clean(frame))
    return engineered[FEATURE_COLUMNS]


def features_from_readings(readings: dict[str, float]) -> pd.DataFrame:
    """Build a single-row feature matrix from a raw sensor reading dict (serving)."""
    frame = pd.DataFrame([{key: readings[key] for key in RAW_FEATURES}])
    return build_feature_matrix(frame)
