import { Workflow } from "lucide-react";
import { ToolCallItem } from "./ToolCallItem";
import type { ToolExecution } from "@/types";

/**
 * The agent's reasoning made visible: the ordered sequence of tool calls it
 * chose (LangGraph agent↔tools loop) with live status and results. Rendered
 * inside an assistant message.
 */
export function ToolTimeline({ executions }: { executions: ToolExecution[] }) {
  if (executions.length === 0) return null;

  return (
    <div className="mt-1 rounded-lg border bg-background/60 p-3">
      <p className="mb-2 flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
        <Workflow className="h-3.5 w-3.5" />
        Agent reasoning · {executions.length} tool{executions.length > 1 ? "s" : ""}
      </p>
      <div className="space-y-0.5">
        {executions.map((exec, i) => (
          <ToolCallItem key={exec.id} exec={exec} index={i} />
        ))}
      </div>
    </div>
  );
}
