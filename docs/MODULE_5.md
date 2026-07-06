# Module 5 — Predictive Maintenance ML Module

A supervised model that predicts a machine's near-term failure risk from its
sensor telemetry, exposed to the agent as the `predict_failure_risk` MCP tool.

## Folder structure

```
app/ml/
├── config.py        # MlSettings: 7 raw features, artifact path, thresholds, hyperparams
├── dataset.py       # synthetic, physics-informed labelled dataset
├── features.py      # cleaning + feature engineering (shared by train AND serve)
├── train.py         # generate -> clean -> FE -> split -> RandomForest -> evaluate -> export
├── model.py         # FailureModel: load artifact + predict_proba
├── gateway.py       # LiveSensorGateway: the 3 non-persisted sensors (integration seam)
└── artifacts/       # exported failure_model.joblib (git-ignored; regenerate)

app/services/prediction_service.py   # predict_failure_risk(machine_id)
app/schemas/prediction.py            # FailureRiskDTO, RiskLevel
app/mcp_server/tools/predictive_tools.py  # the MCP tool (on the Machine Data server)
tests/test_ml.py, tests/test_prediction_service.py
```

## Data pipeline

Synthetic dataset (`dataset.py`): real failure-labelled data is scarce, so seven
sensors — **temperature, vibration, rpm, operating_hours, motor_current,
pressure, humidity** — are drawn from realistic distributions. A latent "stress"
score combines them (hot / high-vibration / high-current / long-running /
off-nominal-pressure machines are more stressed), and the binary `failure` label
is sampled from a sigmoid of that score plus noise — learnable but not trivially
separable.

Cleaning (`features.py::clean`): coerce to numeric, median-impute nulls, floor
impossible negatives — so one bad sensor reading can't poison training or a
prediction.

Feature engineering (`features.py`): five domain features are added on top of the
seven raw ones, and **the same function runs at training and at serving time** to
eliminate train/serve skew:

| Engineered feature | Formula | Encodes |
|--------------------|---------|---------|
| `thermal_load` | temperature × rpm | heat generated under load |
| `vibration_wear` | vibration × operating_hours | accumulated mechanical wear |
| `current_per_rpm` | motor_current / rpm | high current at low speed = strain |
| `pressure_deviation` | \|pressure − 6 bar\| | off-nominal pressure either way |
| `env_stress` | humidity × temperature | corrosion / environmental stress |

Train/test split: **stratified** 80/20 so both sets keep the class balance.

## Why RandomForest was selected

- **Non-linear, interaction-heavy signal.** Failure depends on feature
  interactions (high current only matters at low rpm; vibration matters more as
  hours accumulate). A forest of decision trees models these interactions natively
  without manual polynomial terms.
- **No feature scaling needed.** The sensors have wildly different units/ranges
  (rpm in thousands, pressure in single digits). Trees split on thresholds, so
  they're scale-invariant — unlike logistic regression or SVMs.
- **Robust and low-variance.** Bagging many trees resists overfitting on a modest
  dataset and handles outliers/noisy sensors gracefully.
- **Interpretable.** It yields per-feature importances that operators and the
  agent can act on, and calibrated-enough `predict_proba` for risk banding.
- **Handles class imbalance** via `class_weight="balanced"`.

It's the pragmatic default for tabular sensor data — strong accuracy with minimal
preprocessing and built-in explainability. (Gradient boosting could squeeze out a
bit more accuracy but adds tuning burden and less stability on small data.)

## Evaluation (held-out test set, 5000-row dataset, seed 42)

```
accuracy   = 0.793
precision  = 0.767
recall     = 0.721
roc_auc    = 0.873
confusion matrix  [[TN, FP],   [[493,  91],
                   [FN, TP]] =  [116, 300]]
```

Reading the matrix: of 416 truly-failing machines the model caught 300
(**recall** 0.721) and missed 116 (false negatives); of 391 machines it flagged
as failing, 300 really were (**precision** 0.767), with 91 false alarms.
**Accuracy** 0.793 is overall correctness, but for maintenance the recall/precision
trade-off matters more — a false negative (a missed failure) is costlier than a
false alarm, so the medium-risk threshold can be lowered to raise recall.

### Feature importance (top of the fitted forest)

```
vibration_wear   0.165     <- accumulated wear dominates
temperature      0.128
vibration        0.126
motor_current    0.120
thermal_load     0.085
...
```

Wear, heat and vibration lead — consistent with the physics encoded in the data
generator, which is a good sanity check that the model learned real structure
rather than noise.

## The `predict_failure_risk(machine_id)` tool

Flow: read the machine's persisted sensors from PostgreSQL → augment with the
three non-persisted sensors from `LiveSensorGateway` (motor current, pressure,
humidity — which in a real plant come from the PLC/historian; here derived
deterministically per machine for reproducibility) → run the model → map the
probability to a risk level and recommendation.

Real output (seeded DB + trained model):

```json
{
  "machine_id": 5, "machine_name": "Capper-05",
  "failure_probability": 0.9557, "risk_level": "high",
  "top_factors": ["vibration_wear", "temperature", "vibration"],
  "recommendation": "High risk: create a maintenance work order now and inspect the top contributing factors before the next shift.",
  "model_accuracy": 0.793
}
```
```json
{
  "machine_id": 1, "machine_name": "Cartoner-01",
  "failure_probability": 0.0048, "risk_level": "low",
  "top_factors": ["vibration_wear", "temperature", "vibration"],
  "recommendation": "Low risk: no action needed; continue routine monitoring.",
  "model_accuracy": 0.793
}
```

The hot, high-vibration Capper-05 scores high risk; the cool Cartoner-01 scores
low — the model discriminates as expected. The model is loaded lazily from its
artifact on first call, so the MCP server starts even before training has run;
calling the tool without a model returns a clear "train it with `python -m
app.ml.train`" error.

## How this integrates with the agent later (Module 6+)

`predict_failure_risk` is registered on the **Machine Data** MCP server (it is
observational, not a state change). In the LangGraph agent it becomes the bridge
between sensing and acting:

1. Agent (or a scheduled sweep) calls `get_all_running_machines()` then
   `predict_failure_risk(id)` for each.
2. For a **high**-risk machine it calls `get_machine_metrics(id)` to see which
   sensors are extreme and `search_manuals(...)` (Module 3) for the relevant
   fault/maintenance procedure.
3. It then calls `create_work_order(...)` and `assign_engineer(...)` on the
   **Maintenance** server (Module 4) — closing the loop from *prediction* to
   *action*, with a manual-grounded justification.

Because the tool returns `top_factors` and a `recommendation` in plain language,
the LLM needs almost no glue to explain *why* it is opening a work order.

## Testing

```bash
pip install -r requirements.txt          # adds scikit-learn, pandas, numpy, joblib
python -m app.ml.train                    # trains + exports the artifact, prints metrics
pytest -v tests/test_ml.py tests/test_prediction_service.py
```

- `test_ml.py`: dataset shape/label balance, feature-engineering train/serve
  parity, null cleaning, training metrics (accuracy > 0.65, importances sum to 1),
  artifact save/load round-trip, missing-artifact error.
- `test_prediction_service.py`: end-to-end prediction over a seeded aiosqlite DB
  with a trained model, risk-level banding matches probability, unknown-machine
  and untrained-model errors.

Interactive:

```bash
docker compose up -d postgres qdrant && alembic upgrade head && python -m app.database.seed
python -m app.ml.train
mcp dev app/mcp_server/server.py          # call predict_failure_risk(machine_id=5)
```

## Git commit message

```
feat: Module 5 — predictive-maintenance RandomForest + predict_failure_risk tool

Add a synthetic, physics-informed failure dataset (7 sensors), shared
clean+feature-engineering (train/serve parity), a training pipeline that fits a
RandomForestClassifier and exports a joblib artifact with metrics + feature
importances, and a FailureModel wrapper. Add PredictionService and a
LiveSensorGateway, plus the predict_failure_risk MCP tool on the Machine Data
server. Held-out accuracy 0.79 / ROC-AUC 0.87. Include ML and integration tests.
```
