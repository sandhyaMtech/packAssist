/** Fleet-health sweep (GET /fleet/health) — proactive predicted-risk overview. */
import { getJson } from "./apiClient";
import type { FleetHealth } from "@/types";

export function getFleetHealth(signal?: AbortSignal): Promise<FleetHealth> {
  return getJson<FleetHealth>("/fleet/health", { signal });
}
