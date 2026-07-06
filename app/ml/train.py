"""Training pipeline for the failure-prediction model.

Steps: generate synthetic data -> clean -> engineer features -> stratified
train/test split -> fit RandomForest -> evaluate -> export the artifact.

Run it:
    python -m app.ml.train

RandomForest is used because the failure signal here is non-linear and
feature-interactive (e.g. high current only matters at low rpm), the mix of
skewed sensor distributions needs no scaling, the ensemble resists overfitting on
a modest dataset, and it yields interpretable feature importances that operators
and later modules can act on.
"""

from __future__ import annotations

from typing import Any

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

from app.core.logging import configure_logging, get_logger
from app.ml.config import TARGET_COLUMN, MlSettings, get_ml_settings
from app.ml.dataset import generate_dataset
from app.ml.features import FEATURE_COLUMNS, build_feature_matrix
from app.ml.model import FailureModel, ModelArtifact, save_artifact

logger = get_logger(__name__)


def train_model(settings: MlSettings) -> tuple[FailureModel, dict[str, Any]]:
    """Run the full pipeline and return the fitted model plus its metrics."""
    # 1) Generate + clean + engineer.
    raw = generate_dataset(settings.dataset_size, settings.random_state)
    features = build_feature_matrix(raw)
    target = raw[TARGET_COLUMN]

    # 2) Stratified split (preserve class balance in both sets).
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=settings.test_size,
        random_state=settings.random_state,
        stratify=target,
    )

    # 3) Train RandomForest. class_weight balances the minority (failure) class.
    estimator = RandomForestClassifier(
        n_estimators=settings.n_estimators,
        max_depth=settings.max_depth,
        class_weight="balanced",
        random_state=settings.random_state,
        n_jobs=-1,
    )
    estimator.fit(x_train, y_train)

    # 4) Evaluate on the held-out test set.
    y_pred = estimator.predict(x_test)
    y_proba = estimator.predict_proba(x_test)[:, list(estimator.classes_).index(1)]
    metrics: dict[str, Any] = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_proba)), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "positive_rate": round(float(target.mean()), 4),
        "n_train": int(len(x_train)),
        "n_test": int(len(x_test)),
        "feature_importances": {
            name: round(float(imp), 4)
            for name, imp in sorted(
                zip(FEATURE_COLUMNS, estimator.feature_importances_, strict=True),
                key=lambda kv: kv[1],
                reverse=True,
            )
        },
    }

    artifact = ModelArtifact(
        estimator=estimator,
        feature_names=FEATURE_COLUMNS,
        metrics=metrics,
    )
    return FailureModel(artifact), metrics


def main() -> None:
    """Train and export the model artifact."""
    configure_logging()
    settings = get_ml_settings()
    model, metrics = train_model(settings)
    save_artifact(model._artifact, settings.model_path)  # noqa: SLF001 - CLI owns the artifact

    logger.info(
        "ml.trained",
        accuracy=metrics["accuracy"],
        precision=metrics["precision"],
        recall=metrics["recall"],
        roc_auc=metrics["roc_auc"],
    )
    print(f"Model exported to {settings.model_path}")
    print(
        "accuracy={accuracy}  precision={precision}  recall={recall}  roc_auc={roc_auc}".format(
            **metrics
        )
    )
    print("Confusion matrix [[TN, FP], [FN, TP]]:", metrics["confusion_matrix"])
    print("Top features:", list(metrics["feature_importances"].items())[:5])


if __name__ == "__main__":
    main()
