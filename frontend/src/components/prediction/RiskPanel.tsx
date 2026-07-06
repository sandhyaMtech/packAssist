import { motion } from "framer-motion";
import { Brain, ListChecks, Lightbulb } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { RiskBadge } from "./RiskBadge";
import { cn, humanize, toPercent } from "@/lib/utils";
import type { FailureRiskDTO, RiskLevel } from "@/types";

const BAR: Record<RiskLevel, string> = {
  low: "bg-success",
  medium: "bg-warning",
  high: "bg-destructive",
};

/** Predictive-maintenance result: probability, risk band, factors, action. */
export function RiskPanel({ data }: { data: FailureRiskDTO }) {
  const pct = Math.max(0, Math.min(1, data.failure_probability));

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay: 0.1 }}
    >
      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <CardTitle className="flex items-center gap-2 text-sm">
            <Brain className="h-4 w-4 text-primary" />
            Predictive maintenance
          </CardTitle>
          <RiskBadge level={data.risk_level} />
        </CardHeader>
        <CardContent className="space-y-5">
          <div>
            <div className="mb-1.5 flex items-baseline justify-between">
              <span className="text-xs text-muted-foreground">Failure probability</span>
              <span className="font-mono text-2xl font-semibold">
                {toPercent(pct, 1)}
              </span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-muted">
              <motion.div
                className={cn("h-full rounded-full", BAR[data.risk_level])}
                initial={{ width: 0 }}
                animate={{ width: `${pct * 100}%` }}
                transition={{ duration: 0.6, ease: "easeOut" }}
              />
            </div>
          </div>

          <div>
            <p className="mb-2 flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
              <ListChecks className="h-3.5 w-3.5" />
              Top contributing factors
            </p>
            <div className="flex flex-wrap gap-1.5">
              {data.top_factors.map((factor) => (
                <span
                  key={factor}
                  className="rounded-md bg-secondary px-2 py-1 font-mono text-xs text-secondary-foreground"
                >
                  {humanize(factor)}
                </span>
              ))}
            </div>
          </div>

          <div className="flex items-start gap-2 rounded-md bg-primary/5 p-3">
            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
            <p className="text-sm">{data.recommendation}</p>
          </div>

          <p className="text-[11px] text-muted-foreground">
            Model held-out accuracy: {toPercent(data.model_accuracy, 1)}
          </p>
        </CardContent>
      </Card>
    </motion.div>
  );
}
