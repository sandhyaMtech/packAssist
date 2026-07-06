/**
 * Chat API contract — mirrors `app/schemas/chat.py` and the SSE event stream
 * produced by `ChatService.stream_chat` / `POST /chat/stream`.
 */

/** POST /chat and /chat/stream request body. */
export interface ChatRequest {
  message: string;
  session_id?: string | null;
}

/** app.schemas.chat.ToolCallInfo */
export interface ToolCallInfo {
  name: string;
  args: Record<string, unknown>;
}

/** app.schemas.chat.ChatResponse (POST /chat). */
export interface ChatResponse {
  session_id: string;
  answer: string;
  tool_calls: ToolCallInfo[];
  message_count: number;
}

/** app.schemas.chat.ErrorResponse and the structured domain-error body. */
export interface ErrorResponse {
  error: string;
  detail: string;
}

// ---- Streaming events (POST /chat/stream) --------------------------------
// The backend emits one JSON object per `data:` line, terminated by `[DONE]`.
// NOTE: `tool_result.content` is truncated to 500 chars server-side.

export interface SessionEvent {
  type: "session";
  session_id: string;
}
export interface ToolCallEvent {
  type: "tool_call";
  name: string;
  args: Record<string, unknown>;
}
export interface ToolResultEvent {
  type: "tool_result";
  status: string; // "success" | "error"
  content: string;
}
export interface AnswerEvent {
  type: "answer";
  content: string;
}
export interface DoneEvent {
  type: "done";
  session_id: string;
  answer: string;
  message_count: number;
}
export interface StreamErrorEvent {
  type: "error";
  error: string;
  detail: string;
}

export type StreamEvent =
  | SessionEvent
  | ToolCallEvent
  | ToolResultEvent
  | AnswerEvent
  | DoneEvent
  | StreamErrorEvent;

// ---- Client-side view models --------------------------------------------

export type ChatRole = "user" | "assistant";

/** A single tool call paired with its result, reconstructed from the stream. */
export interface ToolExecution {
  id: string;
  name: string;
  args: Record<string, unknown>;
  status: "pending" | "success" | "error";
  /** Raw (possibly truncated) tool-result content from the backend. */
  rawResult?: string;
  startedAt: number;
  finishedAt?: number;
}

/** A rendered chat message plus any tool activity that produced it. */
export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
  createdAt: number;
  /** Tool executions the assistant performed on this turn (assistant only). */
  tools?: ToolExecution[];
  /** True while this assistant message is still streaming in. */
  streaming?: boolean;
  /** Set when the turn ended in a domain/stream error. */
  error?: string;
}

/** A persisted conversation (client-side history — the backend keeps its own). */
export interface ConversationSummary {
  sessionId: string;
  title: string;
  createdAt: number;
  updatedAt: number;
  messageCount: number;
}
