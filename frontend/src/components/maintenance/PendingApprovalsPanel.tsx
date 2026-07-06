import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { Inbox, Check, X, RefreshCw, Hash } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, type BadgeProps } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { EmptyState } from "@/components/common/EmptyState";
import { Skeleton } from "@/components/ui/skeleton";
import { getPendingApprovals, assignTicket, rejectTicket } from "@/services/maintenanceService";
import { humanize } from "@/lib/utils";
import type { Severity, TicketDTO } from "@/types";

const SEVERITY: Record<Severity, BadgeProps["variant"]> = {
  low: "muted",
  medium: "secondary",
  high: "warning",
  critical: "destructive",
};

/**
 * Supervisor's approval inbox: OPEN, unassigned requests raised by operators.
 * Approve by assigning an engineer (moves the ticket to that engineer's queue),
 * or reject (closes it). Auto-refreshes.
 */
export function PendingApprovalsPanel() {
  const { data, isLoading, isError, error, isFetching } = useQuery<TicketDTO[]>({
    queryKey: ["maintenance", "pending"],
    queryFn: ({ signal }) => getPendingApprovals(signal),
    refetchInterval: 20000,
    retry: false,
  });

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Inbox className="h-4 w-4 text-primary" />
          Pending approvals
          {isFetching && <RefreshCw className="h-3.5 w-3.5 animate-spin text-muted-foreground" />}
        </CardTitle>
        {data && <Badge variant={data.length ? "warning" : "success"}>{data.length} waiting</Badge>}
      </CardHeader>
      <CardContent>
        {isLoading && (
          <div className="space-y-2">
            {[0, 1].map((i) => (
              <Skeleton key={i} className="h-16 w-full" />
            ))}
          </div>
        )}
        {isError && (
          <p className="rounded-md bg-destructive/10 p-3 text-xs text-destructive">
            {(error as Error)?.message ?? "Could not load pending requests."}
          </p>
        )}
        {data && data.length === 0 && (
          <EmptyState icon={<Inbox className="h-5 w-5" />} title="No requests waiting" description="Operator requests awaiting approval will appear here." />
        )}
        {data && data.length > 0 && (
          <div className="space-y-2.5">
            <AnimatePresence initial={false}>
              {data.map((t) => (
                <PendingRow key={t.ticket_id} ticket={t} />
              ))}
            </AnimatePresence>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function PendingRow({ ticket }: { ticket: TicketDTO }) {
  const queryClient = useQueryClient();
  const [engineer, setEngineer] = useState("");

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["maintenance"] });

  const assign = useMutation({
    mutationFn: () => assignTicket(ticket.ticket_id, engineer.trim()),
    onSuccess: invalidate,
  });
  const reject = useMutation({
    mutationFn: () => rejectTicket(ticket.ticket_id),
    onSuccess: invalidate,
  });

  const busy = assign.isPending || reject.isPending;

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      className="rounded-lg border p-3"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <Hash className="h-3 w-3" />
            Ticket {ticket.ticket_id} · Machine {ticket.machine_id}
          </div>
          <p className="mt-0.5 text-sm font-medium leading-snug">{ticket.issue}</p>
        </div>
        <Badge variant={SEVERITY[ticket.severity]}>{humanize(ticket.severity)}</Badge>
      </div>
      <div className="mt-2.5 flex items-center gap-2">
        <Input
          value={engineer}
          onChange={(e) => setEngineer(e.target.value)}
          placeholder="Assign to engineer (name)…"
          className="h-8 flex-1"
          onKeyDown={(e) => e.key === "Enter" && engineer.trim() && assign.mutate()}
        />
        <Button
          size="sm"
          onClick={() => assign.mutate()}
          disabled={!engineer.trim() || busy}
        >
          <Check className="h-4 w-4" />
          Approve
        </Button>
        <Button size="sm" variant="ghost" onClick={() => reject.mutate()} disabled={busy}>
          <X className="h-4 w-4" />
        </Button>
      </div>
      {assign.isError && (
        <p className="mt-1.5 text-xs text-destructive">
          {(assign.error as Error)?.message ?? "Assignment failed."}
        </p>
      )}
    </motion.div>
  );
}
