"""Live sensor gateway.

The relational database persists a subset of each machine's telemetry
(temperature, vibration, rpm, operating hours). The predictive model additionally
needs motor current, pressure and humidity, which in a real plant come from the
PLC/historian rather than the operational DB. This gateway represents that
integration seam.

For a reproducible portfolio build the three extra readings are derived
deterministically from the persisted machine state (seeded by ``machine_id``), so
the same machine always yields the same snapshot. Swapping this class for a real
OPC-UA/historian client is the only change needed to use live data.
"""

from __future__ import annotations

import random

from app.ml.config import RAW_FEATURES
from app.models import Machine


class LiveSensorGateway:
    """Produce a full 7-sensor reading for a machine."""

    def readings_for(self, machine: Machine) -> dict[str, float]:
        """Return a dict keyed by the raw feature names for one machine."""
        rng = random.Random(machine.machine_id)

        # Motor current rises with speed and load; pressure drifts with vibration.
        motor_current = max(5.0, min(70.0, 8.0 + machine.rpm * 0.012 + rng.uniform(-3, 3)))
        pressure = max(2.0, min(10.0, 6.0 + (machine.vibration - 3.0) * 0.15 + rng.uniform(-0.4, 0.4)))
        humidity = max(20.0, min(90.0, 50.0 + rng.uniform(-12, 22)))

        readings = {
            "temperature": float(machine.temperature),
            "vibration": float(machine.vibration),
            "rpm": float(machine.rpm),
            "operating_hours": float(machine.operating_hours),
            "motor_current": round(motor_current, 2),
            "pressure": round(pressure, 2),
            "humidity": round(humidity, 1),
        }
        # Ensure every model feature is present.
        return {key: readings[key] for key in RAW_FEATURES}
