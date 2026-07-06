/**
 * Interpret streamed tool executions as typed domain data.
 *
 * The backend stream emits `tool_call` and `tool_result` events separately and
 * WITHOUT a shared id, but within a step the tools node runs calls in the same
 * order they were requested. So callers pair them FIFO (see `useChatStream`),
 * producing `ToolExecution`s. This module turns a completed `ToolExecution`'s
 * raw JSON payload into the correct DTO based on the tool name.
 *
 * Caveat (documented for Module 9): `tool_result.content` is truncated to 500
 * chars server-side, so large list payloads (e.g. `get_all_running_machines`)
 * may not parse. We parse best-effort and simply skip anything malformed — we
 * never fabricate data.
 */
import type {
  FailureRiskDTO,
  JobQueueDTO,
  MachineMetricsDTO,
  MachineStatusDTO,
  TicketActionDTO,
  TicketDTO,
  ToolExecution,
} from "@/types";

/** Tool names exposed by the agent (must match `app/agent/tools.py`). */
export type ToolName =
  | "get_machine_status"
  | "get_machine_metrics"
  | "get_all_running_machines"
  | "get_job_queue"
  | "log_downtime"
  | "predict_failure_risk"
  | "search_manuals"
  | "create_work_order"
  | "update_ticket"
  | "get_open_tickets"
  | "close_ticket"
  | "assign_engineer";

function safeParse<T>(raw?: string): T | null {
  if (!raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

/**
 * Pair `tool_call` and `tool_result` stream events FIFO into `ToolExecution`s.
 * The backend emits them in matching order but without a shared id, so we queue
 * pending calls and resolve them against results as they arrive.
 */
export function createExecutionPairer() {
  const executions: ToolExecution[] = [];
  const pending: ToolExecution[] = [];

  return {
    executions,
    onCall(name: string, args: Record<string, unknown>): ToolExecution {
      const exec: ToolExecution = {
        id: crypto.randomUUID(),
        name,
        args,
        status: "pending",
        startedAt: Date.now(),
      };
      executions.push(exec);
      pending.push(exec);
      return exec;
    },
    onResult(status: string, content: string): ToolExecution | undefined {
      const exec = pending.shift();
      if (!exec) return undefined;
      exec.status = status === "error" ? "error" : "success";
      exec.rawResult = content;
      exec.finishedAt = Date.now();
      return exec;
    },
  };
}

/** A structured snapshot built from a set of tool executions. */
export interface ExtractedData {
  status?: MachineStatusDTO;
  metrics?: MachineMetricsDTO;
  risk?: FailureRiskDTO;
  jobQueue?: JobQueueDTO;
  tickets: TicketDTO[];
}

/**
 * Reduce a list of completed tool executions into a typed snapshot. Later
 * executions of the same tool win (fresh data replaces stale).
 */
export function extractData(executions: ToolExecution[]): ExtractedData {
  const out: ExtractedData = { tickets: [] };

  for (const exec of executions) {
    if (exec.status !== "success") continue;

    switch (exec.name as ToolName) {
      case "get_machine_status": {
        const dto = safeParse<MachineStatusDTO>(exec.rawResult);
        if (dto) out.status = dto;
        break;
      }
      case "get_machine_metrics": {
        const dto = safeParse<MachineMetricsDTO>(exec.rawResult);
        if (dto) out.metrics = dto;
        break;
      }
      case "predict_failure_risk": {
        const dto = safeParse<FailureRiskDTO>(exec.rawResult);
        if (dto) out.risk = dto;
        break;
      }
      case "get_job_queue": {
        const dto = safeParse<JobQueueDTO>(exec.rawResult);
        if (dto) out.jobQueue = dto;
        break;
      }
      case "get_open_tickets": {
        const list = safeParse<TicketDTO[]>(exec.rawResult);
        if (Array.isArray(list)) out.tickets = list;
        break;
      }
      case "create_work_order":
      case "update_ticket":
      case "close_ticket":
      case "assign_engineer": {
        const action = safeParse<TicketActionDTO>(exec.rawResult);
        if (action?.ticket) {
          // Merge/replace the ticket by id so the panel reflects the action.
          out.tickets = [
            action.ticket,
            ...out.tickets.filter((t) => t.ticket_id !== action.ticket.ticket_id),
          ];
        }
        break;
      }
      default:
        break;
    }
  }

  return out;
}

/** Human-readable label for a tool name (for the timeline / history views). */
export function toolLabel(name: string): string {
  const labels: Record<string, string> = {
    get_machine_status: "Read machine status",
    get_machine_metrics: "Read sensor metrics",
    get_all_running_machines: "List running machines",
    get_job_queue: "Read job queue",
    log_downtime: "Log downtime",
    predict_failure_risk: "Predict failure risk",
    search_manuals: "Search manuals (RAG)",
    create_work_order: "Create work order",
    update_ticket: "Update ticket",
    get_open_tickets: "List open tickets",
    close_ticket: "Close ticket",
    assign_engineer: "Assign engineer",
  };
  return labels[name] ?? name;
}

/** Which MCP server a tool belongs to — used for the MCP call-history view. */
export function toolServer(name: string): "machine-data" | "maintenance" {
  const maintenance = new Set([
    "create_work_order",
    "update_ticket",
    "get_open_tickets",
    "close_ticket",
    "assign_engineer",
  ]);
  return maintenance.has(name) ? "maintenance" : "machine-data";
}

/** True for tools that mutate backend state (write operations). */
export function isWriteTool(name: string): boolean {
  return new Set([
    "log_downtime",
    "create_work_order",
    "update_ticket",
    "close_ticket",
    "assign_engineer",
  ]).has(name);
}
