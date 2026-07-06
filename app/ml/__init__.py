"""Predictive-maintenance machine-learning package.

Pipeline: dataset (synthetic) -> features (shared by train + serve) -> train
(RandomForest, export joblib) -> FailureModel (load/predict) -> PredictionService
-> predict_failure_risk MCP tool. See docs/MODULE_5.md for the modelling writeup.
"""
