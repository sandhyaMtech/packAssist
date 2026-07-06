import { Activity, Database, CircleDot } from "lucide-react";
import { useHealth } from "@/hooks/useHealth";
import { cn } from "@/lib/utils";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

function Dot({ up }: { up: boolean }) {
  return (
    <span
      className={cn(
        "inline-block h-2 w-2 rounded-full",
        up ? "bg-success" : "bg-destructive",
      )}
    />
  );
}

/** Live backend readiness pill (polls /health/ready). */
export function HealthIndicator() {
  const { data, isError, isLoading } = useHealth();

  const healthy = data?.status === "healthy" && !isError;
  const label = isLoading
    ? "Checking…"
    : isError
      ? "Backend offline"
      : healthy
        ? "Systems nominal"
        : "Degraded";

  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button
          type="button"
          className="flex items-center gap-2 rounded-full border bg-card px-3 py-1.5 text-xs font-medium"
        >
          <CircleDot
            className={cn(
              "h-3.5 w-3.5",
              isError
                ? "text-destructive"
                : healthy
                  ? "text-success"
                  : "text-warning",
            )}
          />
          <span className="hidden sm:inline">{label}</span>
        </button>
      </TooltipTrigger>
      <TooltipContent side="bottom" className="w-48">
        <div className="space-y-1.5">
          <div className="flex items-center justify-between gap-6">
            <span className="flex items-center gap-1.5 text-muted-foreground">
              <Activity className="h-3.5 w-3.5" /> API
            </span>
            <span className="flex items-center gap-1.5">
              <Dot up={!isError} /> {isError ? "down" : "up"}
            </span>
          </div>
          <div className="flex items-center justify-between gap-6">
            <span className="flex items-center gap-1.5 text-muted-foreground">
              <Database className="h-3.5 w-3.5" /> PostgreSQL
            </span>
            <span className="flex items-center gap-1.5">
              <Dot up={data?.postgres === "up"} /> {data?.postgres ?? "—"}
            </span>
          </div>
          <div className="flex items-center justify-between gap-6">
            <span className="flex items-center gap-1.5 text-muted-foreground">
              <Database className="h-3.5 w-3.5" /> Qdrant
            </span>
            <span className="flex items-center gap-1.5">
              <Dot up={data?.qdrant === "up"} /> {data?.qdrant ?? "—"}
            </span>
          </div>
        </div>
      </TooltipContent>
    </Tooltip>
  );
}
