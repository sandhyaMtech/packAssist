"""Synthetic dataset generation for predictive maintenance.

Real failure-labelled data is scarce, so we generate a physics-informed synthetic
dataset. Each of the seven sensors is drawn from a plausible operating
distribution, then a latent "stress" score combines them (hot, high-vibration,
high-current, long-running, off-nominal-pressure machines are more stressed). The
binary ``failure`` label is sampled from a sigmoid of that stress score plus
noise, so the signal is learnable but not trivially separable — exactly what a
tree ensemble should handle well.

The generator is seeded for reproducibility and returns a pandas DataFrame with
the seven raw feature columns plus the target.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.ml.config import RAW_FEATURES, TARGET_COLUMN


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def generate_dataset(n: int, random_state: int) -> pd.DataFrame:
    """Generate ``n`` labelled sensor rows as a DataFrame."""
    rng = np.random.default_rng(random_state)

    # ---- raw sensor distributions (realistic units) ----
    temperature = rng.normal(70, 12, n).clip(20, 130)        # Celsius
    vibration = rng.gamma(2.0, 1.5, n).clip(0.1, 15)         # mm/s RMS
    rpm = rng.normal(1500, 500, n).clip(0, 3200)            # revolutions/min
    operating_hours = rng.uniform(0, 25000, n)              # cumulative hours
    motor_current = rng.normal(30, 8, n).clip(5, 70)        # amps
    pressure = rng.normal(6.0, 1.0, n).clip(2.0, 10.0)      # bar
    humidity = rng.uniform(20, 90, n)                       # percent RH

    # ---- latent stress score: standardized, weighted contributions ----
    def z(a: np.ndarray, mean: float, std: float) -> np.ndarray:
        return (a - mean) / std

    stress = (
        1.4 * z(temperature, 70, 12)
        + 1.6 * z(vibration, 3.0, 2.0)
        + 0.5 * z(rpm, 1500, 500)
        + 1.1 * z(operating_hours, 12500, 7200)
        + 1.2 * z(motor_current, 30, 8)
        + 0.9 * np.abs(z(pressure, 6.0, 1.0))   # deviation from nominal is bad
        + 0.4 * z(humidity, 55, 20)
    )
    # Center so the base failure rate is a realistic minority class (~20-30%).
    prob = _sigmoid(0.9 * stress - 1.2)
    failure = (rng.uniform(0, 1, n) < prob).astype(int)

    frame = pd.DataFrame(
        {
            "temperature": temperature,
            "vibration": vibration,
            "rpm": rpm,
            "operating_hours": operating_hours,
            "motor_current": motor_current,
            "pressure": pressure,
            "humidity": humidity,
            TARGET_COLUMN: failure,
        }
    )
    # Guarantee column order matches RAW_FEATURES + target.
    return frame[list(RAW_FEATURES) + [TARGET_COLUMN]]
