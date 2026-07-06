import { useEffect, useRef } from "react";
import { Bot } from "lucide-react";
import { ChatMessage } from "./ChatMessage";
import { EmptyState } from "@/components/common/EmptyState";
import type { ChatMessage as ChatMessageModel } from "@/types";

interface ChatMessageListProps {
  messages: ChatMessageModel[];
  suggestions?: string[];
  onSuggestion?: (text: string) => void;
}

/** Scrollable transcript that auto-scrolls to the latest message. */
export function ChatMessageList({
  messages,
  suggestions = [],
  onSuggestion,
}: ChatMessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  if (messages.length === 0) {
    return (
      <div className="flex h-full items-center justify-center p-6">
        <EmptyState
          icon={<Bot className="h-6 w-6" />}
          title="Ask the shop-floor copilot"
          description="Query live machine status, sensor telemetry, failure risk, maintenance manuals, or open a work order — the agent picks the right tools."
          action={
            suggestions.length > 0 && onSuggestion ? (
              <div className="flex max-w-md flex-wrap justify-center gap-2">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => onSuggestion(s)}
                    className="rounded-full border bg-card px-3 py-1.5 text-xs text-muted-foreground transition-colors hover:border-primary/40 hover:text-foreground"
                  >
                    {s}
                  </button>
                ))}
              </div>
            ) : undefined
          }
        />
      </div>
    );
  }

  return (
    <div className="space-y-6 p-4 md:p-6">
      {messages.map((m) => (
        <ChatMessage key={m.id} message={m} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
