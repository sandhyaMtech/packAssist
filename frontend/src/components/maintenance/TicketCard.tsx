import { motion } from "framer-motion";
import { UserCog, Hash } from "lucide-react";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { cn, formatTime, humanize } from "@/lib/utils";
import type { Severity, TicketDTO, TicketStatus } from "@/types";

const SEVERITY: Record<Severity, BadgeProps["variant"]> = {
  low: "muted",
  medium: "secondary",
  high: "warning",
  critical: "destructive",
};

const STATUS: Record<TicketStatus, BadgeProps["variant"]> = {
  open: "warning",
  in_progress: "default",
  resolved: "success",
  closed: "muted",
};

const SEVERITY_BAR: Record<Severity, string> = {
  low: "bg-muted-foreground/40",
  medium: "bg-primary",
  high: "bg-warning",
  critical: "bg-destructive",
};

/** A single maintenance work order (from TicketDTO). */
export function TicketCard({ ticket }: { ticket: TicketDTO }) {
  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className="relative overflow-hidden rounded-lg border bg-card p-4"
    >
      <span
        className={cn("absolute inset-y-0 left-0 w-1", SEVERITY_BAR[ticket.severity])}
      />
      <div className="flex items-start justify-between gap-3 pl-2">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <Hash className="h-3 w-3" />
            Ticket {ticket.ticket_id} · Machine {ticket.machine_id}
          </div>
          <p className="mt-1 font-medium leading-snug">{ticket.issue}</p>
        </div>
        <div className="flex shrink-0 flex-col items-end gap-1.5">
          <Badge variant={SEVERITY[ticket.severity]}>{humanize(ticket.severity)}</Badge>
          <Badge variant={STATUS[ticket.status]}>{humanize(ticket.status)}</Badge>
        </div>
      </div>
      <div className="mt-3 flex items-center justify-between pl-2 text-xs text-muted-foreground">
        <span className="flex items-center gap-1.5">
          <UserCog className="h-3.5 w-3.5" />
          {ticket.assigned_engineer ?? "Unassigned"}
        </span>
        <span>Updated {formatTime(ticket.updated_at)}</span>
      </div>
    </motion.div>
  );
}
