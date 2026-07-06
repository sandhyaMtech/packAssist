import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Boxes, Gauge, MessageSquareQuote, AlertCircle } from "lucide-react";
import { Topbar } from "@/components/layout/Topbar";
import { SectionHeader } from "@/components/common/SectionHeader";
import { EmptyState } from "@/components/common/EmptyState";
import { AssetSelector } from "@/components/common/AssetSelector";
import { FleetAlertsPanel } from "@/components/fleet/FleetAlertsPanel";
import { PendingApprovalsPanel } from "@/components/maintenance/PendingApprovalsPanel";
import { RaiseTicketForm } from "@/components/maintenance/RaiseTicketForm";
import { MachineStatusCard } from "@/components/machines/MachineStatusCard";
import { SensorMetricsCard } from "@/components/machines/SensorMetricsCard";
import { RiskPanel } from "@/components/prediction/RiskPanel";
import { TicketList } from "@/components/maintenance/TicketList";
import { ToolTimeline } from "@/components/chat/ToolTimeline";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAssetSnapshot } from "@/hooks/useAssetSnapshot";
import { useAuth } from "@/hooks/useAuth";

const MACHINE_COUNT = Number(import.meta.env.VITE_MACHINE_COUNT ?? "20") || 20;

/**
 * Operations Console — shared asset view with role-specific panels on top:
 *  - supervisor: fleet-wide risk alerts + the pending-approvals inbox
 *  - operator: a "raise a maintenance request" form
 * Any role can look up a single machine's live snapshot below.
 */
export function OperationsConsolePage() {
  const { user } = useAuth();
  const { data, executions, answer, isLoading, error, loadedMachineId, load } =
    useAssetSnapshot();
  const [hasLoaded, setHasLoaded] = useState(false);

  const handleLoad = (id: number) => {
    setHasLoaded(true);
    load(id);
  };

  const isSupervisor = user?.role === "supervisor";
  const isOperator = user?.role === "operator";

  return (
    <>
      <Topbar
        title="Operations Console"
        subtitle="Live asset status, telemetry, risk & maintenance"
      />
      <div className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-6xl space-y-6 p-4 md:p-6">
          {isSupervisor && (
            <div className="grid gap-4 lg:grid-cols-2">
              <FleetAlertsPanel onSelect={handleLoad} />
              <PendingApprovalsPanel />
            </div>
          )}

          {isOperator && <RaiseTicketForm defaultMachineId={loadedMachineId ?? undefined} />}

          <SectionHeader
            title="Asset overview"
            description="Select a machine to load its live operational snapshot."
            icon={<Boxes className="h-5 w-5" />}
            action={
              <AssetSelector max={MACHINE_COUNT} loading={isLoading} onLoad={handleLoad} />
            }
          />

          {error && (
            <Card className="border-destructive/40 bg-destructive/5">
              <CardContent className="flex items-start gap-3 p-4 text-sm">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
                <div>
                  <p className="font-medium text-destructive">Could not load asset data</p>
                  <p className="text-muted-foreground">{error}</p>
                </div>
              </CardContent>
            </Card>
          )}

          {!hasLoaded && !isLoading && (
            <EmptyState
              icon={<Gauge className="h-6 w-6" />}
              title="No asset loaded"
              description="Use the selector to load a machine's live status, sensors, failure-risk prediction and open work orders."
            />
          )}

          {isLoading && <ConsoleSkeleton />}

          <AnimatePresence>
            {(data.status || data.metrics || data.risk) && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="grid gap-4 lg:grid-cols-2"
              >
                {data.status && <MachineStatusCard data={data.status} />}
                {data.metrics && <SensorMetricsCard data={data.metrics} />}
                {data.risk && (
                  <div className="lg:col-span-2">
                    <RiskPanel data={data.risk} />
                  </div>
                )}
              </motion.div>
            )}
          </AnimatePresence>

          {answer && (
            <Card className="bg-primary/5">
              <CardContent className="flex items-start gap-3 p-4 text-sm">
                <MessageSquareQuote className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                <p>{answer}</p>
              </CardContent>
            </Card>
          )}

          {loadedMachineId !== null && !isLoading && (
            <div className="grid gap-6 lg:grid-cols-2">
              <div className="space-y-3">
                <SectionHeader title="Open work orders" description={`Machine #${loadedMachineId}`} />
                <TicketList
                  tickets={data.tickets}
                  emptyHint={`No open tickets for machine ${loadedMachineId}.`}
                />
              </div>
              <div className="space-y-3">
                <SectionHeader
                  title="Data lineage"
                  description="Backend tools the agent executed for this snapshot"
                />
                {executions.length > 0 ? (
                  <ToolTimeline executions={executions} />
                ) : (
                  <EmptyState title="No tool activity recorded" />
                )}
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}

function ConsoleSkeleton() {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {[0, 1, 2, 3].map((i) => (
        <Skeleton key={i} className="h-40 w-full" />
      ))}
    </div>
  );
}
