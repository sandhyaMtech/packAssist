/** Maintenance work-order queries + the approval-workflow actions. */
import { getJson, postJson } from "./apiClient";
import type { Severity, TicketActionDTO, TicketDTO } from "@/types";

/** Open work orders, optionally filtered by engineer and/or machine. */
export function getOpenTickets(
  params: { engineer?: string; machineId?: number } = {},
  signal?: AbortSignal,
): Promise<TicketDTO[]> {
  const q = new URLSearchParams();
  if (params.engineer) q.set("engineer", params.engineer);
  if (params.machineId != null) q.set("machine_id", String(params.machineId));
  const qs = q.toString();
  return getJson<TicketDTO[]>(`/maintenance/tickets${qs ? `?${qs}` : ""}`, { signal });
}

/** Supervisor approval inbox: OPEN, unassigned requests. */
export function getPendingApprovals(signal?: AbortSignal): Promise<TicketDTO[]> {
  return getJson<TicketDTO[]>("/maintenance/pending", { signal });
}

/** Operator raises a maintenance request (creates an OPEN, unassigned ticket). */
export function raiseTicket(body: {
  machine_id: number;
  issue: string;
  severity: Severity;
}): Promise<TicketActionDTO> {
  return postJson<TicketActionDTO>("/maintenance/tickets", body);
}

/** Supervisor approves + assigns a ticket to an engineer (OPEN -> IN_PROGRESS). */
export function assignTicket(ticketId: number, engineer: string): Promise<TicketActionDTO> {
  return postJson<TicketActionDTO>(`/maintenance/tickets/${ticketId}/assign`, { engineer });
}

/** Supervisor rejects a request (closes the ticket). */
export function rejectTicket(ticketId: number): Promise<TicketActionDTO> {
  return postJson<TicketActionDTO>(`/maintenance/tickets/${ticketId}/reject`, {});
}

/** Engineer marks their assigned work order complete (closes the ticket). */
export function completeTicket(ticketId: number): Promise<TicketActionDTO> {
  return postJson<TicketActionDTO>(`/maintenance/tickets/${ticketId}/complete`, {});
}
