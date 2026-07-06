/**
 * Chat transport: request/response (`POST /chat`) and streaming (`POST
 * /chat/stream`, Server-Sent Events).
 *
 * The stream endpoint is POST, so we cannot use the browser `EventSource` (which
 * is GET-only). Instead we read the response body as a stream and parse the SSE
 * `data:` frames ourselves, yielding typed `StreamEvent`s. This mirrors exactly
 * what `app/api/v1/endpoints/chat.py::chat_stream` emits.
 */
import { apiUrl, postJson } from "./apiClient";
import type { ChatRequest, ChatResponse, StreamEvent } from "@/types";

export function sendChat(
  request: ChatRequest,
  signal?: AbortSignal,
): Promise<ChatResponse> {
  return postJson<ChatResponse>("/chat", request, { signal });
}

/**
 * Stream one turn as an async iterable of parsed events. Terminates on the
 * backend's `[DONE]` sentinel or when the response body ends.
 */
export async function* streamChat(
  request: ChatRequest,
  signal?: AbortSignal,
): AsyncGenerator<StreamEvent, void, unknown> {
  const response = await fetch(apiUrl("/chat/stream"), {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
    body: JSON.stringify(request),
    signal,
  });

  if (!response.ok || !response.body) {
    // Surface non-stream failures (e.g. 500 when the LLM key is missing) as a
    // synthetic error event so the UI can render it in the transcript.
    let detail = `Stream failed (HTTP ${response.status}).`;
    try {
      const body = await response.json();
      if (body?.detail) detail = body.detail as string;
    } catch {
      /* ignore */
    }
    yield { type: "error", error: `HTTP_${response.status}`, detail };
    return;
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      // SSE frames are separated by a blank line.
      const frames = buffer.split("\n\n");
      buffer = frames.pop() ?? "";

      for (const frame of frames) {
        const line = frame.split("\n").find((l) => l.startsWith("data:"));
        if (!line) continue;
        const data = line.slice(5).trim();
        if (data === "[DONE]") return;
        try {
          yield JSON.parse(data) as StreamEvent;
        } catch {
          /* skip malformed frame */
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}
