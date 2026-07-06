import { useMutation, useQueryClient } from "@tanstack/react-query";
import { RefreshCw, Wrench, CheckCircle2 } from "lucide-react";
import { Topbar } from "@/components/layout/Topbar";
import { SectionHeader } from "@/components/common/SectionHeader";
import { EmptyState } from "@/components/common/EmptyState";
import { TicketCard } from "@/components/maintenance/TicketCard";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Card, CardContent } from "@/components/ui/card";
import { useAuth } from "@/hooks/useAuth";
import { useEngineerTickets } from "@/hooks/useEngineerTickets";
import { completeTicket } from "@/services/maintenanceService";
import type { TicketDTO } from "@/types";

/**
 * Engineer's "My Work Orders" queue — open tickets assigned to the signed-in
 * engineer, each with a "Mark complete" action that closes the ticket.
 */
export function WorkOrdersPage() {
  const { user } = useAuth();
  const engineer = user?.name ?? "";
  const { data, isLoading, isError, error, isFetching } = useEngineerTickets(engineer);

  return (
    <>
      <Topbar title="My Work Orders" subtitle={`Open tickets assigned to ${engineer}`} />
      <div className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-3xl space-y-5 p-4 md:p-6">
          <SectionHeader
            title="Assigned to me"
            description="Maintenance work orders you need to action."
            icon={<Wrench className="h-5 w-5" />}
            action={
              isFetching ? (
                <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" /> refreshing
                </span>
              ) : (
                <span className="text-xs text-muted-foreground">{data?.length ?? 0} open</span>
              )
            }
          />

          {isLoading && (
            <div className="space-y-2.5">
              {[0, 1, 2].map((i) => (
                <Skeleton key={i} className="h-24 w-full" />
              ))}
            </div>
          )}

          {isError && (
            <Card className="border-destructive/40 bg-destructive/5">
              <CardContent className="p-4 text-sm text-destructive">
                Could not load work orders: {(error as Error)?.message ?? "backend unavailable"}
              </CardContent>
            </Card>
          )}

          {data && data.length === 0 && (
            <EmptyState
              icon={<Wrench className="h-5 w-5" />}
              title="Nothing to fix right now"
              description={`No open work orders assigned to ${engineer}. New assignments appear here automatically.`}
            />
          )}

          {data &&
            data.map((ticket) => <WorkOrderItem key={ticket.ticket_id} ticket={ticket} />)}
        </div>
      </div>
    </>
  );
}

function WorkOrderItem({ ticket }: { ticket: TicketDTO }) {
  const queryClient = useQueryClient();
  const complete = useMutation({
    mutationFn: () => completeTicket(ticket.ticket_id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["maintenance"] }),
  });

  return (
    <div className="space-y-2">
      <TicketCard ticket={ticket} />
      <div className="flex justify-end">
        <Button
          size="sm"
          onClick={() => complete.mutate()}
          disabled={complete.isPending}
        >
          <CheckCircle2 className="h-4 w-4" />
          {complete.isPending ? "Closing…" : "Mark complete"}
        </Button>
      </div>
    </div>
  );
}
