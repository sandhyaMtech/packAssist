"""Machine-learning configuration.

Single source of truth for the predictive-maintenance model: the raw sensor
feature list, the exported-artifact location, dataset size, and the probability
thresholds that map a raw failure probability to a coarse risk level. Overridable
via ``ML_`` environment variables.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[2]

# The seven raw sensors the model consumes (order is irrelevant here; the trained
# artifact stores its own canonical feature order to prevent train/serve skew).
RAW_FEATURES: tuple[str, ...] = (
    "temperature",
    "vibration",
    "rpm",
    "operating_hours",
    "motor_current",
    "pressure",
    "humidity",
)

TARGET_COLUMN = "failure"


class MlSettings(BaseSettings):
    """Validated ML configuration."""

    model_config = SettingsConfigDict(
        env_prefix="ML_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    model_path: Path = Field(default=_REPO_ROOT / "app" / "ml" / "artifacts" / "failure_model.joblib")

    # ---- synthetic dataset ----
    dataset_size: int = Field(default=5000, ge=200)
    random_state: int = Field(default=42)
    test_size: float = Field(default=0.2, gt=0.0, lt=1.0)

    # ---- RandomForest hyperparameters ----
    n_estimators: int = Field(default=300, ge=10)
    max_depth: int | None = Field(default=12)

    # ---- risk-level thresholds on failure probability ----
    medium_risk_threshold: float = Field(default=0.34, ge=0.0, le=1.0)
    high_risk_threshold: float = Field(default=0.67, ge=0.0, le=1.0)


def get_ml_settings() -> MlSettings:
    """Return ML settings (not cached so tests can override env/paths)."""
    return MlSettings()
