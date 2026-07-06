import { Topbar } from "@/components/layout/Topbar";
import { RaiseTicketForm } from "@/components/maintenance/RaiseTicketForm";
import { AssetLookup } from "@/components/machines/AssetLookup";

/**
 * Operator home — focused on the operator's job: raise a maintenance request and
 * look up a machine's live state. No fleet-wide oversight or approvals.
 */
export function OperatorHomePage() {
  return (
    <>
      <Topbar title="Operator Console" subtitle="Check a machine or raise a maintenance request" />
      <div className="flex-1 overflow-y-auto">
        <div className="mx-auto max-w-6xl space-y-6 p-4 md:p-6">
          <RaiseTicketForm />
          <AssetLookup />
        </div>
      </div>
    </>
  );
}
