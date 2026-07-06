/**
 * Fleet-health response models — mirror `app/schemas/fleet.py`.
 * Powers the proactive alerts panel (GET /fleet/health).
 */
import type { MachineStatus, ProductionLine } from "./machine";
import type { RiskLevel } from "./prediction";

/** app.schemas.fleet.FleetMachineRiskDTO */
export interface FleetMachineRisk {
  machine_id: number;
  machine_name: string;
  production_line: ProductionLine;
  status: MachineStatus;
  failure_probability: number;
  risk_level: RiskLevel;
  top_factors: string[];
}

/** app.schemas.fleet.FleetHealthDTO */
export interface FleetHealth {
  generated_at: string;
  total: number;
  high: number;
  medium: number;
  low: number;
  machines: FleetMachineRisk[];
}
