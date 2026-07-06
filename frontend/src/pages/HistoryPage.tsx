import { useState } from "react";
import { History, Trash2, MessagesSquare } from "lucide-react";
import { Topbar } from "@/components/layout/Topbar";
import { ScrollArea } from "@/components/ui/scroll-area";
import { EmptyState } from "@/components/common/EmptyState";
import { ChatMessageList } from "@/components/chat/ChatMessageList";
import { useSessions } from "@/hooks/useSessions";
import { cn, formatTime } from "@/lib/utils";
import type { ChatMessage } from "@/types";

/**
 * History — browse and replay past conversations (persisted client-side, since
 * the backend keeps history internally but exposes no transcript endpoint).
 */
export function HistoryPage() {
  const { conversations, load, remove, refresh } = useSessions();
  const [selected, setSelected] = useState<string | null>(null);
  const [transcript, setTranscript] = useState<ChatMessage[]>([]);

  const open = (sessionId: string) => {
    setSelected(sessionId);
    setTranscript(load(sessionId));
  };

  const del = (sessionId: string) => {
    remove(sessionId);
    if (selected === sessionId) {
      setSelected(null);
      setTranscript([]);
    }
    refresh();
  };

  return (
    <>
      <Topbar title="Conversation History" subtitle="Past copilot sessions" />
      <div className="flex min-h-0 flex-1">
        {/* List */}
        <div className="flex w-full shrink-0 flex-col border-r md:w-80 lg:w-96">
          {conversations.length === 0 ? (
            <div className="p-4">
              <EmptyState
                icon={<History className="h-5 w-5" />}
                title="No conversations yet"
                description="Chats you have with the copilot are saved here on this device."
              />
            </div>
          ) : (
            <ScrollArea className="flex-1">
              <ul className="divide-y">
                {conversations.map((c) => (
                  <li key={c.sessionId}>
                    <div
                      className={cn(
                        "group flex items-start gap-2 px-4 py-3 transition-colors hover:bg-accent/50",
                        selected === c.sessionId && "bg-accent",
                      )}
                    >
                      <button
                        type="button"
                        onClick={() => open(c.sessionId)}
                        className="min-w-0 flex-1 text-left"
                      >
                        <p className="truncate text-sm font-medium">{c.title}</p>
                        <p className="mt-0.5 text-xs text-muted-foreground">
                          {c.messageCount} messages · {formatTime(new Date(c.updatedAt).toISOString())}
                        </p>
                      </button>
                      <button
                        type="button"
                        onClick={() => del(c.sessionId)}
                        className="shrink-0 rounded p-1 text-muted-foreground opacity-0 transition-opacity hover:text-destructive group-hover:opacity-100"
                        aria-label="Delete conversation"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </ScrollArea>
          )}
        </div>

        {/* Transcript viewer */}
        <div className="hidden min-w-0 flex-1 overflow-y-auto md:block">
          {selected ? (
            <ChatMessageList messages={transcript} />
          ) : (
            <div className="flex h-full items-center justify-center p-6">
              <EmptyState
                icon={<MessagesSquare className="h-6 w-6" />}
                title="Select a conversation"
                description="Choose a session from the list to replay its full transcript and tool timeline."
              />
            </div>
          )}
        </div>
      </div>
    </>
  );
}
