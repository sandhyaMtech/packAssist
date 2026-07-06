import { Server, CheckCircle2, XCircle, Loader2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScrollArea } from "@/components/ui/scroll-area";
import { EmptyState } from "@/components/common/EmptyState";
import { toolLabel, toolServer } from "@/services/toolResultParser";
import type { ChatMessage, ToolExecution } from "@/types";

function flatten(messages: ChatMessage[]): ToolExecution[] {
  return messages.flatMap((m) => m.tools ?? []);
}

/**
 * Aggregated MCP tool-call history for the whole conversation, tagged by the
 * server that would own each tool (machine-data vs maintenance). This surfaces
 * exactly which MCP tools the agent exercised across turns.
 */
export function McpCallHistory({ messages }: { messages: ChatMessage[] }) {
  const calls = flatten(messages);
  const machineData = calls.filter((c) => toolServer(c.name) === "machine-data").length;
  const maintenance = calls.length - machineData;

  return (
    <Card className="flex h-full flex-col">
      <CardHeader className="space-y-3">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Server className="h-4 w-4 text-primary" />
          MCP tool calls
        </CardTitle>
        <div className="flex gap-2">
          <Badge variant="secondary">machine-data · {machineData}</Badge>
          <Badge variant="warning">maintenance · {maintenance}</Badge>
        </div>
      </CardHeader>
      <CardContent className="flex-1 overflow-hidden p-0">
        {calls.length === 0 ? (
          <div className="p-4">
            <EmptyState
              icon={<Server className="h-5 w-5" />}
              title="No tool calls yet"
              description="Tools the agent invokes will be listed here as the conversation unfolds."
            />
          </div>
        ) : (
          <ScrollArea className="h-full px-4 pb-4">
            <ol className="space-y-1.5">
              {calls.map((c, i) => (
                <li
                  key={c.id}
                  className="flex items-center gap-2 rounded-md border bg-background/50 px-2.5 py-1.5 text-xs"
                >
                  <span className="text-[11px] text-muted-foreground">
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  {c.status === "pending" ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin text-primary" />
                  ) : c.status === "error" ? (
                    <XCircle className="h-3.5 w-3.5 text-destructive" />
                  ) : (
                    <CheckCircle2 className="h-3.5 w-3.5 text-success" />
                  )}
                  <span className="truncate font-medium">{toolLabel(c.name)}</span>
                  <Badge
                    variant={toolServer(c.name) === "maintenance" ? "warning" : "secondary"}
                    className="ml-auto shrink-0"
                  >
                    {toolServer(c.name)}
                  </Badge>
                </li>
              ))}
            </ol>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  );
}
