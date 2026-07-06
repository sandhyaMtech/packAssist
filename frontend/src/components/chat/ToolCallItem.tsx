import { useState } from "react";
import { motion } from "framer-motion";
import {
  CheckCircle2,
  ChevronRight,
  Loader2,
  XCircle,
  ArrowUpRight,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import {
  isWriteTool,
  toolLabel,
  toolServer,
} from "@/services/toolResultParser";
import type { ToolExecution } from "@/types";

function StatusIcon({ status }: { status: ToolExecution["status"] }) {
  if (status === "pending")
    return <Loader2 className="h-4 w-4 animate-spin text-primary" />;
  if (status === "error") return <XCircle className="h-4 w-4 text-destructive" />;
  return <CheckCircle2 className="h-4 w-4 text-success" />;
}

/** One step in the agent's tool timeline; expands to show args + raw result. */
export function ToolCallItem({ exec, index }: { exec: ToolExecution; index: number }) {
  const [open, setOpen] = useState(false);
  const server = toolServer(exec.name);
  const write = isWriteTool(exec.name);
  const duration =
    exec.finishedAt && exec.startedAt
      ? `${((exec.finishedAt - exec.startedAt) / 1000).toFixed(1)}s`
      : null;

  return (
    <motion.div
      initial={{ opacity: 0, x: -6 }}
      animate={{ opacity: 1, x: 0 }}
      className="relative pl-6"
    >
      {/* timeline rail + node */}
      <span className="absolute left-[7px] top-6 h-[calc(100%-12px)] w-px bg-border last:hidden" />
      <span className="absolute left-0 top-1.5 flex h-4 w-4 items-center justify-center">
        <StatusIcon status={exec.status} />
      </span>

      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center gap-2 rounded-md py-1 text-left text-sm hover:text-foreground"
      >
        <span className="text-[11px] font-medium text-muted-foreground">
          {String(index + 1).padStart(2, "0")}
        </span>
        <span className="font-medium">{toolLabel(exec.name)}</span>
        <code className="rounded bg-muted px-1 py-0.5 font-mono text-[11px] text-muted-foreground">
          {exec.name}
        </code>
        <Badge variant={server === "maintenance" ? "warning" : "secondary"} className="ml-0.5">
          {server}
        </Badge>
        {write && <Badge variant="destructive">write</Badge>}
        {duration && (
          <span className="ml-auto text-[11px] text-muted-foreground">{duration}</span>
        )}
        <ChevronRight
          className={cn(
            "h-3.5 w-3.5 text-muted-foreground transition-transform",
            open && "rotate-90",
          )}
        />
      </button>

      {open && (
        <motion.div
          initial={{ opacity: 0, height: 0 }}
          animate={{ opacity: 1, height: "auto" }}
          className="mb-2 space-y-2 overflow-hidden pl-6 text-xs"
        >
          <div>
            <p className="mb-1 flex items-center gap-1 text-muted-foreground">
              <ArrowUpRight className="h-3 w-3" /> Arguments
            </p>
            <pre className="overflow-x-auto rounded-md bg-muted/60 p-2 font-mono text-[11px]">
              {JSON.stringify(exec.args, null, 2)}
            </pre>
          </div>
          {exec.rawResult !== undefined && (
            <div>
              <p className="mb-1 text-muted-foreground">
                Result{" "}
                {exec.status === "error" && (
                  <span className="text-destructive">(error)</span>
                )}
              </p>
              <pre className="max-h-40 overflow-auto rounded-md bg-muted/60 p-2 font-mono text-[11px]">
                {exec.rawResult}
              </pre>
            </div>
          )}
        </motion.div>
      )}
    </motion.div>
  );
}
