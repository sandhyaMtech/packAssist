import { useRef } from "react";
import { Topbar } from "@/components/layout/Topbar";
import { FleetAlertsPanel } from "@/components/fleet/FleetAlertsPanel";
import { PendingApprovalsPanel } from "@/components/maintenance/PendingApprovalsPanel";
import { AssetLookup, type AssetLookupHandle } from "@/components/machines/AssetLookup";

/**
 * Supervisor home — the oversight dashboard: fleet-wide failure-risk alerts, the
 * approval inbox for operator requests, and machine lookup. Clicking a fleet
 * alert loads that machine in the lookup below.
 */
export function SupervisorHomePage() {
  const lookupRef = useRef<AssetLookupHandle>(null);

  return (
    <>
      <Topbar title="Supervisor Dashboard" subtitle="Fleet risk, approvals & asset lookup" />
      <div className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-6xl space-y-6 p-4 md:p-6">
          <div className="grid gap-4 lg:grid-cols-2">
            <FleetAlertsPanel onSelect={(id) => lookupRef.current?.load(id)} />
            <PendingApprovalsPanel />
          </div>
          <AssetLookup ref={lookupRef} />
        </div>
      </div>
    </>
  );
}
