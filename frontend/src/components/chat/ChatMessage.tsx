import { motion } from "framer-motion";
import { Bot, User, AlertCircle } from "lucide-react";
import { cn } from "@/lib/utils";
import { ToolTimeline } from "./ToolTimeline";
import { StreamingIndicator } from "./StreamingIndicator";
import type { ChatMessage as ChatMessageModel } from "@/types";

/** One turn in the transcript: user prompt or assistant answer + tool timeline. */
export function ChatMessage({ message }: { message: ChatMessageModel }) {
  const isUser = message.role === "user";

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className={cn("flex gap-3", isUser && "flex-row-reverse")}
    >
      <div
        className={cn(
          "flex h-8 w-8 shrink-0 items-center justify-center rounded-lg",
          isUser ? "bg-secondary" : "bg-primary text-primary-foreground",
        )}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      <div className={cn("min-w-0 max-w-[calc(100%-3rem)] flex-1", isUser && "flex flex-col items-end")}>
        {/* assistant tool timeline appears above the answer text */}
        {!isUser && message.tools && message.tools.length > 0 && (
          <div className="mb-2 w-full">
            <ToolTimeline executions={message.tools} />
          </div>
        )}

        {message.content && (
          <div
            className={cn(
              "inline-block whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
              isUser
                ? "rounded-tr-sm bg-primary text-primary-foreground"
                : "rounded-tl-sm border bg-card",
            )}
          >
            {message.content}
          </div>
        )}

        {!isUser && message.streaming && !message.content && (
          <div className="px-1 py-1">
            <StreamingIndicator label={message.tools?.length ? "Reasoning" : "Thinking"} />
          </div>
        )}

        {message.error && (
          <div className="mt-1.5 flex items-center gap-1.5 text-xs text-destructive">
            <AlertCircle className="h-3.5 w-3.5" />
            {message.error}
          </div>
        )}
      </div>
    </motion.div>
  );
}
