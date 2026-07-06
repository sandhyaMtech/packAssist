/**
 * Health/readiness response models — mirror `app/schemas/health.py`.
 */

export type Status = "healthy" | "unhealthy";
export type DependencyStatus = "up" | "down";

/** GET /health */
export interface HealthResponse {
  status: Status;
}

/** GET /health/ready (200 when healthy, 503 otherwise) */
export interface ReadinessResponse {
  status: Status;
  postgres: DependencyStatus;
  qdrant: DependencyStatus;
}
