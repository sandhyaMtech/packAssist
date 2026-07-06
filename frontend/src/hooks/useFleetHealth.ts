/**
 * Poll the fleet-health sweep on an interval (React Query). Because the sweep is
 * pure DB + ML (no LLM), it's cheap to refresh, so the alerts panel stays live.
 */
import { useQuery } from "@tanstack/react-query";
import { getFleetHealth } from "@/services/fleetService";
import type { FleetHealth } from "@/types";

export function useFleetHealth(pollMs = 30000) {
  return useQuery<FleetHealth>({
    queryKey: ["fleet", "health"],
    queryFn: ({ signal }) => getFleetHealth(signal),
    refetchInterval: pollMs,
    refetchOnWindowFocus: true,
    staleTime: pollMs,
    retry: false,
  });
}
