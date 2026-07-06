import { AnimatePresence } from "framer-motion";
import { ClipboardList } from "lucide-react";
import { EmptyState } from "@/components/common/EmptyState";
import { TicketCard } from "./TicketCard";
import type { TicketDTO } from "@/types";

interface TicketListProps {
  tickets: TicketDTO[];
  emptyHint?: string;
}

/** Vertical list of maintenance tickets with graceful empty state. */
export function TicketList({ tickets, emptyHint }: TicketListProps) {
  if (tickets.length === 0) {
    return (
      <EmptyState
        icon={<ClipboardList className="h-5 w-5" />}
        title="No open work orders"
        description={emptyHint ?? "Open maintenance tickets will appear here."}
      />
    );
  }

  return (
    <div className="space-y-2.5">
      <AnimatePresence initial={false}>
        {tickets.map((ticket) => (
          <TicketCard key={ticket.ticket_id} ticket={ticket} />
        ))}
      </AnimatePresence>
    </div>
  );
}
