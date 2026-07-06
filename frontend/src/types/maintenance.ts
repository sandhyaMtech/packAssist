/**
 * Maintenance-domain response models — mirror `app/schemas/maintenance.py`.
 */

export type Severity = "low" | "medium" | "high" | "critical";
export type TicketStatus = "open" | "in_progress" | "resolved" | "closed";

/** app.schemas.maintenance.TicketDTO */
export interface TicketDTO {
  ticket_id: number;
  machine_id: number;
  issue: string;
  severity: Severity;
  status: TicketStatus;
  assigned_engineer: string | null;
  created_at: string;
  updated_at: string;
}

/** app.schemas.maintenance.TicketActionDTO */
export interface TicketActionDTO {
  ticket: TicketDTO;
  message: string;
}
