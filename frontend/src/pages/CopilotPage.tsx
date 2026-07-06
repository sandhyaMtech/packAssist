import { Plus } from "lucide-react";
import { Topbar } from "@/components/layout/Topbar";
import { Button } from "@/components/ui/button";
import { ChatMessageList } from "@/components/chat/ChatMessageList";
import { ChatInput } from "@/components/chat/ChatInput";
import { McpCallHistory } from "@/components/chat/McpCallHistory";
import { useChatStream } from "@/hooks/useChatStream";

const SUGGESTIONS = [
  "Which machines are currently running?",
  "Is machine 5 going to fail?",
  "How do I fix a glue temperature fault on the cartoner?",
  "Open a high-severity work order for machine 5 and assign it to Dana",
];

/**
 * Copilot — the enterprise chat surface over the LangGraph agent. Streams the
 * agent's tool calls, results and final answer, with a live MCP call-history
 * side panel. Deliberately an operations tool, not a consumer chatbot.
 */
export function CopilotPage() {
  const { messages, isStreaming, send, stop, startNew } = useChatStream();

  return (
    <>
      <Topbar
        title="Shop-Floor Copilot"
        subtitle="Agentic assistant · machine data · RAG manuals · ML risk · maintenance"
      />
      <div className="flex min-h-0 flex-1">
        {/* Conversation column */}
        <div className="flex min-w-0 flex-1 flex-col">
          <div className="flex items-center justify-between border-b px-4 py-2 md:px-6">
            <p className="text-xs text-muted-foreground">
              {messages.length > 0
                ? `${messages.length} message${messages.length > 1 ? "s" : ""} in this session`
                : "New session"}
            </p>
            <Button variant="outline" size="sm" onClick={startNew} disabled={isStreaming}>
              <Plus className="h-4 w-4" />
              New chat
            </Button>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto">
            <ChatMessageList
              messages={messages}
              suggestions={SUGGESTIONS}
              onSuggestion={send}
            />
          </div>

          <ChatInput
            streaming={isStreaming}
            disabled={isStreaming}
            onSend={send}
            onStop={stop}
          />
        </div>

        {/* MCP call-history rail (desktop only) */}
        <div className="hidden w-80 shrink-0 border-l p-4 xl:block">
          <McpCallHistory messages={messages} />
        </div>
      </div>
    </>
  );
}
