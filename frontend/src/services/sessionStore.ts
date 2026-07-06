/**
 * Client-side conversation persistence.
 *
 * The backend `SessionStore` keeps message history server-side keyed by
 * `session_id`, but exposes no endpoint to list sessions or replay a transcript.
 * So to power the History view we persist a lightweight copy of each
 * conversation in `localStorage`. This never invents data — it only mirrors what
 * the user actually exchanged with the backend.
 */
import type { ChatMessage, ConversationSummary } from "@/types";

const INDEX_KEY = "packassist.sessions.index";
const CONV_PREFIX = "packassist.session.";
const MAX_SESSIONS = 50;

function readJson<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

export function listConversations(): ConversationSummary[] {
  return readJson<ConversationSummary[]>(INDEX_KEY, []).sort(
    (a, b) => b.updatedAt - a.updatedAt,
  );
}

export function loadConversation(sessionId: string): ChatMessage[] {
  return readJson<ChatMessage[]>(`${CONV_PREFIX}${sessionId}`, []);
}

/** Persist a conversation's messages and update the session index. */
export function saveConversation(sessionId: string, messages: ChatMessage[]): void {
  if (!sessionId || messages.length === 0) return;

  try {
    localStorage.setItem(`${CONV_PREFIX}${sessionId}`, JSON.stringify(messages));
  } catch {
    return; // storage full / unavailable — fail silently
  }

  const index = readJson<ConversationSummary[]>(INDEX_KEY, []);
  const firstUser = messages.find((m) => m.role === "user");
  const title = firstUser
    ? firstUser.content.slice(0, 60) + (firstUser.content.length > 60 ? "…" : "")
    : "New conversation";
  const now = Date.now();
  const existing = index.find((c) => c.sessionId === sessionId);

  const summary: ConversationSummary = {
    sessionId,
    title,
    createdAt: existing?.createdAt ?? messages[0]?.createdAt ?? now,
    updatedAt: now,
    messageCount: messages.length,
  };

  const next = [summary, ...index.filter((c) => c.sessionId !== sessionId)]
    .slice(0, MAX_SESSIONS);
  localStorage.setItem(INDEX_KEY, JSON.stringify(next));

  // Garbage-collect transcripts that fell out of the index.
  const kept = new Set(next.map((c) => c.sessionId));
  for (const c of index) {
    if (!kept.has(c.sessionId)) localStorage.removeItem(`${CONV_PREFIX}${c.sessionId}`);
  }
}

export function deleteConversation(sessionId: string): void {
  localStorage.removeItem(`${CONV_PREFIX}${sessionId}`);
  const index = readJson<ConversationSummary[]>(INDEX_KEY, []).filter(
    (c) => c.sessionId !== sessionId,
  );
  localStorage.setItem(INDEX_KEY, JSON.stringify(index));
}
