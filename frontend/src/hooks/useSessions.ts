/**
 * Manage the client-side conversation history (localStorage-backed).
 */
import { useCallback, useEffect, useState } from "react";
import {
  deleteConversation,
  listConversations,
  loadConversation,
} from "@/services/sessionStore";
import type { ChatMessage, ConversationSummary } from "@/types";

export function useSessions() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);

  const refresh = useCallback(() => setConversations(listConversations()), []);

  useEffect(() => {
    refresh();
    // Keep the list fresh if another tab writes history.
    const onStorage = () => refresh();
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, [refresh]);

  const load = useCallback(
    (sessionId: string): ChatMessage[] => loadConversation(sessionId),
    [],
  );

  const remove = useCallback(
    (sessionId: string) => {
      deleteConversation(sessionId);
      refresh();
    },
    [refresh],
  );

  return { conversations, refresh, load, remove };
}
