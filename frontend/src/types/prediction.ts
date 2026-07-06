/**
 * Predictive-maintenance response model — mirrors `app/schemas/prediction.py`.
 */

export type RiskLevel = "low" | "medium" | "high";

/** app.schemas.prediction.FailureRiskDTO */
export interface FailureRiskDTO {
  machine_id: number;
  machine_name: string;
  failure_probability: number;
  risk_level: RiskLevel;
  top_factors: string[];
  recommendation: string;
  model_accuracy: number;
}
