/** Health/readiness probes against the backend (Module 0 endpoints). */
import { getJson } from "./apiClient";
import type { HealthResponse, ReadinessResponse } from "@/types";

export function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  return getJson<HealthResponse>("/health", { signal });
}

/** Readiness returns 200 (healthy) or 503 (a dependency is down); both parse. */
export function getReadiness(signal?: AbortSignal): Promise<ReadinessResponse> {
  return getJson<ReadinessResponse>("/health/ready", {
    signal,
    allowStatuses: [503],
  });
}
