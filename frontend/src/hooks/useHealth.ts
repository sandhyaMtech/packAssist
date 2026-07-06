/**
 * Poll the backend readiness endpoint on an interval via React Query, so the
 * top bar always reflects live Postgres/Qdrant availability.
 */
import { useQuery } from "@tanstack/react-query";
import { getReadiness } from "@/services/healthService";
import type { ReadinessResponse } from "@/types";

export function useHealth(pollMs = 15000) {
  return useQuery<ReadinessResponse>({
    queryKey: ["health", "ready"],
    queryFn: ({ signal }) => getReadiness(signal),
    refetchInterval: pollMs,
    refetchOnWindowFocus: true,
    retry: false,
    staleTime: pollMs,
  });
}
