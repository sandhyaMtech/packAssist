/** Poll the open work orders assigned to a given engineer. */
import { useQuery } from "@tanstack/react-query";
import { getOpenTickets } from "@/services/maintenanceService";
import type { TicketDTO } from "@/types";

export function useEngineerTickets(engineer: string, pollMs = 20000) {
  return useQuery<TicketDTO[]>({
    queryKey: ["maintenance", "tickets", "engineer", engineer],
    queryFn: ({ signal }) => getOpenTickets({ engineer }, signal),
    enabled: Boolean(engineer),
    refetchInterval: pollMs,
    refetchOnWindowFocus: true,
    retry: false,
  });
}
