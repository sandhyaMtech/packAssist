/**
 * Drive one streaming conversation with the agent.
 *
 * Responsibilities:
 *  - keep the rendered transcript (`messages`) in React state,
 *  - stream `POST /chat/stream`, translating events into live UI updates,
 *  - pair tool_call/tool_result events into `ToolExecution`s on the active
 *    assistant message (feeds the tool timeline + reasoning views),
 *  - track the backend `session_id` for multi-turn continuity,
 *  - persist the transcript client-side (History view).
 *
 * The backend threads server-side history by `session_id`; we send only the new
 * message + that id, and keep our own transcript purely for display.
 */
import { useCallback, useRef, useState } from "react";
import { streamChat } from "@/services/chatService";
import { saveConversation } from "@/services/sessionStore";
import type { ChatMessage, ToolExecution } from "@/types";

function newId(): string {
  return crypto.randomUUID();
}

export interface UseChatStream {
  messages: ChatMessage[];
  isStreaming: boolean;
  sessionId: string | null;
  send: (text: string) => Promise<void>;
  stop: () => void;
  startNew: () => void;
  hydrate: (sessionId: string, messages: ChatMessage[]) => void;
}

export function useChatStream(): UseChatStream {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const sessionRef = useRef<string | null>(null);

  const stop = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setIsStreaming(false);
  }, []);

  const startNew = useCallback(() => {
    stop();
    setMessages([]);
    setSessionId(null);
    sessionRef.current = null;
  }, [stop]);

  const hydrate = useCallback(
    (id: string, msgs: ChatMessage[]) => {
      stop();
      setMessages(msgs);
      setSessionId(id);
      sessionRef.current = id;
    },
    [stop],
  );

  const send = useCallback(async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;

    const controller = new AbortController();
    abortRef.current = controller;
    setIsStreaming(true);

    const userMsg: ChatMessage = {
      id: newId(),
      role: "user",
      content: trimmed,
      createdAt: Date.now(),
    };
    const assistantId = newId();
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: "assistant",
      content: "",
      createdAt: Date.now(),
      tools: [],
      streaming: true,
    };

    setMessages((prev) => [...prev, userMsg, assistantMsg]);

    // Immutably patch the streaming assistant message on every event.
    const patch = (mutate: (m: ChatMessage) => ChatMessage) =>
      setMessages((prev) =>
        prev.map((m) => (m.id === assistantId ? mutate(m) : m)),
      );

    // FIFO pairing of tool calls to their results.
    const pending: ToolExecution[] = [];

    try {
      for await (const event of streamChat(
        { message: trimmed, session_id: sessionRef.current },
        controller.signal,
      )) {
        switch (event.type) {
          case "session": {
            sessionRef.current = event.session_id;
            setSessionId(event.session_id);
            break;
          }
          case "tool_call": {
            const exec: ToolExecution = {
              id: newId(),
              name: event.name,
              args: event.args,
              status: "pending",
              startedAt: Date.now(),
            };
            pending.push(exec);
            patch((m) => ({ ...m, tools: [...(m.tools ?? []), exec] }));
            break;
          }
          case "tool_result": {
            const target = pending.shift();
            if (!target) break;
            patch((m) => ({
              ...m,
              tools: (m.tools ?? []).map((t) =>
                t.id === target.id
                  ? {
                      ...t,
                      status: event.status === "error" ? "error" : "success",
                      rawResult: event.content,
                      finishedAt: Date.now(),
                    }
                  : t,
              ),
            }));
            break;
          }
          case "answer": {
            patch((m) => ({ ...m, content: event.content }));
            break;
          }
          case "error": {
            patch((m) => ({
              ...m,
              error: event.detail,
              content: m.content || `Error: ${event.detail}`,
            }));
            break;
          }
          case "done": {
            sessionRef.current = event.session_id;
            setSessionId(event.session_id);
            if (event.answer) patch((m) => ({ ...m, content: event.answer }));
            break;
          }
        }
      }
    } catch (err) {
      if (!controller.signal.aborted) {
        const detail = err instanceof Error ? err.message : "Streaming failed.";
        patch((m) => ({ ...m, error: detail, content: m.content || `Error: ${detail}` }));
      }
    } finally {
      patch((m) => ({ ...m, streaming: false }));
      setIsStreaming(false);
      abortRef.current = null;

      // Persist the finalized transcript for the History view.
      if (sessionRef.current) {
        setMessages((prev) => {
          saveConversation(sessionRef.current!, prev);
          return prev;
        });
      }
    }
  }, []);

  return { messages, isStreaming, sessionId, send, stop, startNew, hydrate };
}
