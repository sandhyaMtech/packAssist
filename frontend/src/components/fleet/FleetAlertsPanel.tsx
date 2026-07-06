import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, ShieldCheck, RefreshCw, ChevronRight } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { RiskBadge } from "@/components/prediction/RiskBadge";
import { StatusBadge } from "@/components/machines/StatusBadge";
import { useFleetHealth } from "@/hooks/useFleetHealth";
import { cn, toPercent } from "@/lib/utils";
import type { FleetMachineRisk } from "@/types";

interface FleetAlertsPanelProps {
  /** Called when the operator clicks a machine to inspect it on the console. */
  onSelect?: (machineId: number) => void;
}

/**
 * Proactive fleet-wide alerts. Continuously polls the ML sweep (no LLM) and
 * surfaces the machines most likely to fail — the "it tells you before you ask"
 * counterpart to the on-demand asset lookup.
 */
export function FleetAlertsPanel({ onSelect }: FleetAlertsPanelProps) {
  const { data, isLoading, isError, error, isFetching } = useFleetHealth();

  const atRisk = (data?.machines ?? []).filter(
    (m) => m.risk_level === "high" || m.risk_level === "medium",
  );

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle className="flex items-center gap-2 text-sm">
          <AlertTriangle className="h-4 w-4 text-warning" />
          Fleet health alerts
          {isFetching && <RefreshCw className="h-3.5 w-3.5 animate-spin text-muted-foreground" />}
        </CardTitle>
        {data && (
          <div className="flex gap-1.5">
            <Badge variant="destructive">{data.high} high</Badge>
            <Badge variant="warning">{data.medium} medium</Badge>
            <Badge variant="success">{data.low} low</Badge>
          </div>
        )}
      </CardHeader>
      <CardContent>
        {isLoading && (
          <div className="space-y-2">
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        )}

        {isError && (
          <div className="flex items-start gap-2 rounded-md bg-destructive/10 p-3 text-xs text-destructive">
            <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <div>
              <p className="font-medium">Fleet sweep unavailable</p>
              <p className="text-muted-foreground">
                {(error as Error)?.message ??
                  "Ensure the backend is running and the model is trained (python -m app.ml.train)."}
              </p>
            </div>
          </div>
        )}

        {data && atRisk.length === 0 && (
          <div className="flex items-center gap-2 rounded-md bg-success/10 p-3 text-sm text-success">
            <ShieldCheck className="h-4 w-4" />
            All {data.total} machines within nominal risk. No action needed.
          </div>
        )}

        {data && atRisk.length > 0 && (
          <div className="space-y-2">
            <AnimatePresence initial={false}>
              {atRisk.map((m) => (
                <AlertRow key={m.machine_id} m={m} onSelect={onSelect} />
              ))}
            </AnimatePresence>
          </div>
        )}

        {data && (
          <p className="mt-3 text-[11px] text-muted-foreground">
            Auto-refreshes every 30s · last swept{" "}
            {new Date(data.generated_at).toLocaleTimeString()}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

function AlertRow({
  m,
  onSelect,
}: {
  m: FleetMachineRisk;
  onSelect?: (machineId: number) => void;
}) {
  const pct = Math.max(0, Math.min(1, m.failure_probability));
  return (
    <motion.button
      type="button"
      layout
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      onClick={() => onSelect?.(m.machine_id)}
      className={cn(
        "flex w-full items-center gap-3 rounded-lg border p-2.5 text-left transition-colors hover:border-primary/40 hover:bg-accent/40",
        m.risk_level === "high" && "border-destructive/40 bg-destructive/5",
      )}
    >
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className="truncate text-sm font-medium">
            #{m.machine_id} {m.machine_name}
          </span>
          <StatusBadge status={m.status} />
        </div>
        <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-muted">
          <div
            className={cn(
              "h-full rounded-full",
              m.risk_level === "high" ? "bg-destructive" : "bg-warning",
            )}
            style={{ width: `${pct * 100}%` }}
          />
        </div>
      </div>
      <div className="flex shrink-0 flex-col items-end gap-1">
        <RiskBadge level={m.risk_level} />
        <span className="font-mono text-xs text-muted-foreground">{toPercent(pct, 0)}</span>
      </div>
      <ChevronRight className="h-4 w-4 shrink-0 text-muted-foreground" />
    </motion.button>
  );
}
