import { Badge, type BadgeProps } from "@/components/ui/badge";
import type { MachineStatus } from "@/types";
import { humanize } from "@/lib/utils";

const VARIANT: Record<MachineStatus, BadgeProps["variant"]> = {
  running: "success",
  idle: "muted",
  maintenance: "warning",
  down: "destructive",
};

/** Colored pill for a machine's operational status. */
export function StatusBadge({ status }: { status: MachineStatus }) {
  return (
    <Badge variant={VARIANT[status]}>
      <span className="mr-0.5 inline-block h-1.5 w-1.5 rounded-full bg-current" />
      {humanize(status)}
    </Badge>
  );
}
