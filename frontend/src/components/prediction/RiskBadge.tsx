import { Badge, type BadgeProps } from "@/components/ui/badge";
import type { RiskLevel } from "@/types";
import { humanize } from "@/lib/utils";

const VARIANT: Record<RiskLevel, BadgeProps["variant"]> = {
  low: "success",
  medium: "warning",
  high: "destructive",
};

export function RiskBadge({ level }: { level: RiskLevel }) {
  return <Badge variant={VARIANT[level]}>{humanize(level)} risk</Badge>;
}
