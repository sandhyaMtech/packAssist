import { useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, PlusCircle, Send } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { raiseTicket } from "@/services/maintenanceService";
import type { Severity } from "@/types";

const SEVERITIES: Severity[] = ["low", "medium", "high", "critical"];

/**
 * Operator's "raise a maintenance request" form. Creates an OPEN, unassigned
 * ticket that lands in the supervisor's approval inbox. This is the operator's
 * primary action — the start of the request -> approve -> assign -> fix flow.
 */
export function RaiseTicketForm({ defaultMachineId }: { defaultMachineId?: number }) {
  const queryClient = useQueryClient();
  const [machineId, setMachineId] = useState(String(defaultMachineId ?? 1));
  const [issue, setIssue] = useState("");
  const [severity, setSeverity] = useState<Severity>("medium");

  const mutation = useMutation({
    mutationFn: () =>
      raiseTicket({ machine_id: Number(machineId) || 1, issue: issue.trim(), severity }),
    onSuccess: () => {
      setIssue("");
      queryClient.invalidateQueries({ queryKey: ["maintenance"] });
    },
  });

  const canSubmit = issue.trim().length > 0 && !mutation.isPending;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-sm">
          <PlusCircle className="h-4 w-4 text-primary" />
          Raise a maintenance request
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex gap-2">
          <div className="w-28">
            <label className="mb-1 block text-xs text-muted-foreground">Machine #</label>
            <Input
              type="text"
              inputMode="numeric"
              value={machineId}
              onChange={(e) => setMachineId(e.target.value.replace(/[^0-9]/g, ""))}
            />
          </div>
          <div className="flex-1">
            <label className="mb-1 block text-xs text-muted-foreground">Severity</label>
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value as Severity)}
              className="h-9 w-full rounded-md border border-input bg-background px-3 text-sm capitalize shadow-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              {SEVERITIES.map((s) => (
                <option key={s} value={s} className="capitalize">
                  {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label className="mb-1 block text-xs text-muted-foreground">What's wrong?</label>
          <textarea
            value={issue}
            onChange={(e) => setIssue(e.target.value)}
            rows={2}
            placeholder="e.g. Unusual grinding noise from the main drive; output dropping."
            className="w-full resize-none rounded-md border border-input bg-background px-3 py-2 text-sm shadow-sm outline-none placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-ring"
          />
        </div>

        <div className="flex items-center justify-between">
          {mutation.isSuccess ? (
            <span className="flex items-center gap-1.5 text-xs text-success">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Request #{mutation.data?.ticket.ticket_id} sent for approval.
            </span>
          ) : mutation.isError ? (
            <span className="text-xs text-destructive">
              {(mutation.error as Error)?.message ?? "Could not submit request."}
            </span>
          ) : (
            <span className="text-xs text-muted-foreground">
              Goes to the supervisor for approval.
            </span>
          )}
          <Button onClick={() => mutation.mutate()} disabled={!canSubmit}>
            <Send className="h-4 w-4" />
            {mutation.isPending ? "Sending…" : "Submit request"}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
