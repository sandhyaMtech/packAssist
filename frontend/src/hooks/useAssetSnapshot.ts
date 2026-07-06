/**
 * Build a live snapshot of one machine for the Operations Console.
 *
 * There is no REST endpoint for machine/ticket/prediction data (the backend
 * exposes only /chat + /health), so — without modifying the backend — we ask the
 * agent to run the exact read tools for a given machine and parse the typed
 * tool results out of the stream. This is real backend data (via the agent's
 * tools), never hardcoded. See toolResultParser for the 500-char caveat.
 */
import { useCallback, useRef, useState } from "react";
import { streamChat } from "@/services/chatService";
import {
  createExecutionPairer,
  extractData,
  type ExtractedData,
} from "@/services/toolResultParser";
import type { ToolExecution } from "@/types";

interface SnapshotState {
  data: ExtractedData;
  executions: ToolExecution[];
  answer: string;
  isLoading: boolean;
  error: string | null;
  loadedMachineId: number | null;
}

const EMPTY: SnapshotState = {
  data: { tickets: [] },
  executions: [],
  answer: "",
  isLoading: false,
  error: null,
  loadedMachineId: null,
};

/** Deterministic instruction that pins the agent to the read tools we parse. */
function snapshotPrompt(machineId: number): string {
  return (
    `For machine ${machineId}, do all of the following using tools and then give a ` +
    `single concise operational summary line:\n` +
    `1. call get_machine_status for machine ${machineId}\n` +
    `2. call get_machine_metrics for machine ${machineId}\n` +
    `3. call predict_failure_risk for machine ${machineId}\n` +
    `4. call get_open_tickets with machine_id ${machineId}\n` +
    `Do not create, modify, or close anything.`
  );
}

export function useAssetSnapshot() {
  const [state, setState] = useState<SnapshotState>(EMPTY);
  const abortRef = useRef<AbortController | null>(null);

  const load = useCallback(async (machineId: number) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setState({ ...EMPTY, isLoading: true, loadedMachineId: machineId });

    const pairer = createExecutionPairer();
    let answer = "";
    let error: string | null = null;

    try {
      for await (const event of streamChat(
        { message: snapshotPrompt(machineId) },
        controller.signal,
      )) {
        if (event.type === "tool_call") pairer.onCall(event.name, event.args);
        else if (event.type === "tool_result") pairer.onResult(event.status, event.content);
        else if (event.type === "answer") answer = event.content;
        else if (event.type === "done" && event.answer) answer = event.answer;
        else if (event.type === "error") error = event.detail;

        // Progressive render as executions resolve.
        setState((s) => ({
          ...s,
          executions: [...pairer.executions],
          data: extractData(pairer.executions),
          answer,
          error,
        }));
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        error = err instanceof Error ? err.message : "Snapshot failed.";
      }
    } finally {
      if (!controller.signal.aborted) {
        setState((s) => ({
          ...s,
          isLoading: false,
          executions: [...pairer.executions],
          data: extractData(pairer.executions),
          answer,
          error,
        }));
      }
      abortRef.current = null;
    }
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    setState(EMPTY);
  }, []);

  return { ...state, load, reset };
}
