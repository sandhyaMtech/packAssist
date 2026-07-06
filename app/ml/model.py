"""Trained-model artifact wrapper.

Encapsulates load/predict for the exported RandomForest so callers never touch
joblib or feature ordering directly. The artifact is a dict bundling the fitted
estimator, the canonical feature-column order, and the evaluation metrics, so a
prediction always uses the exact feature layout the model was trained on.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

from app.ml.features import features_from_readings


@dataclass(slots=True)
class ModelArtifact:
    """In-memory representation of a trained model bundle."""

    estimator: Any
    feature_names: list[str]
    metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "estimator": self.estimator,
            "feature_names": self.feature_names,
            "metrics": self.metrics,
        }


def save_artifact(artifact: ModelArtifact, path: Path) -> None:
    """Persist a model bundle to disk with joblib."""
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact.to_dict(), path)


class FailureModel:
    """Loads a trained artifact and predicts failure probability."""

    def __init__(self, artifact: ModelArtifact) -> None:
        self._artifact = artifact

    @classmethod
    def load(cls, path: Path) -> FailureModel:
        """Load a FailureModel from a joblib artifact on disk."""
        if not path.exists():
            raise FileNotFoundError(
                f"Model artifact not found at {path}. Train it with "
                f"`python -m app.ml.train`."
            )
        bundle = joblib.load(path)
        return cls(
            ModelArtifact(
                estimator=bundle["estimator"],
                feature_names=list(bundle["feature_names"]),
                metrics=dict(bundle["metrics"]),
            )
        )

    @property
    def metrics(self) -> dict[str, Any]:
        return self._artifact.metrics

    @property
    def feature_importances(self) -> dict[str, float]:
        """Map feature name -> importance from the fitted forest."""
        return dict(
            zip(
                self._artifact.feature_names,
                (float(x) for x in self._artifact.estimator.feature_importances_),
                strict=True,
            )
        )

    def predict_proba_from_readings(self, readings: dict[str, float]) -> float:
        """Return P(failure) in [0, 1] for one raw sensor reading dict."""
        matrix = features_from_readings(readings)
        matrix = self._align(matrix)
        proba = self._artifact.estimator.predict_proba(matrix)[0]
        # predict_proba columns follow estimator.classes_; index of class "1".
        classes = list(self._artifact.estimator.classes_)
        positive_index = classes.index(1) if 1 in classes else len(classes) - 1
        return float(proba[positive_index])

    def _align(self, matrix: pd.DataFrame) -> pd.DataFrame:
        """Reorder columns to the artifact's trained feature order."""
        return matrix[self._artifact.feature_names]
