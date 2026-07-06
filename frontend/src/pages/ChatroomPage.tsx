import { useEffect, useRef, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowUp, Users } from "lucide-react";
import { Topbar } from "@/components/layout/Topbar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/common/EmptyState";
import { useAuth } from "@/hooks/useAuth";
import { useChatroom } from "@/hooks/useChatroom";
import { postMessage } from "@/services/chatroomService";
import { cn, humanize } from "@/lib/utils";
import type { ChatroomMessage } from "@/types";

const ROLE_VARIANT: Record<string, "secondary" | "warning" | "default"> = {
  operator: "secondary",
  engineer: "warning",
  supervisor: "default",
};

/**
 * Shared team chatroom for operators, engineers and supervisors. Whoever opens it
 * joins the same room (a "joined" notice is broadcast once per session). Talk in
 * near-real-time (short polling). Demo-grade: process-local + polling.
 */
export function ChatroomPage() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const { data: messages, isLoading } = useChatroom();
  const [text, setText] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  const refresh = () => queryClient.invalidateQueries({ queryKey: ["chatroom"] });

  const send = useMutation({
    mutationFn: (t: string) =>
      postMessage({ author: user?.name ?? "Unknown", role: user?.role ?? "operator", text: t }),
    onSuccess: refresh,
  });

  // Announce joining ONCE per session (survives StrictMode double-mount and
  // navigating away/back), fire-and-forget so it never blocks the send button.
  useEffect(() => {
    if (!user) return;
    const key = `packassist.joined.${user.role}.${user.name}`;
    if (sessionStorage.getItem(key)) return;
    sessionStorage.setItem(key, "1");
    postMessage({
      author: user.name,
      role: user.role,
      text: `${user.name} (${humanize(user.role)}) joined the chat`,
      system: true,
    })
      .then(refresh)
      .catch(() => sessionStorage.removeItem(key));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages]);

  const submit = () => {
    const t = text.trim();
    if (!t) return;
    setText("");
    send.mutate(t);
  };

  return (
    <>
      <Topbar title="Team Chat" subtitle="Operators, engineers & supervisors — one shared room" />
      <div className="flex min-h-0 flex-1 flex-col">
        <div className="min-h-0 flex-1 overflow-y-auto p-4 md:p-6">
          <div className="mx-auto max-w-2xl space-y-3">
            {!isLoading && (!messages || messages.length === 0) && (
              <EmptyState
                icon={<Users className="h-6 w-6" />}
                title="No messages yet"
                description="Say hello — everyone signed in shares this room."
              />
            )}
            {messages?.map((m) => (
              <MessageRow key={m.id} m={m} mine={m.author === user?.name && !m.system} />
            ))}
            <div ref={bottomRef} />
          </div>
        </div>

        <div className="border-t bg-background/80 p-3 backdrop-blur md:p-4">
          <div className="mx-auto flex max-w-2xl items-end gap-2">
            <textarea
              rows={1}
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  submit();
                }
              }}
              placeholder="Message the team…"
              className="max-h-32 flex-1 resize-none rounded-2xl border bg-card px-4 py-2.5 text-sm shadow-sm outline-none placeholder:text-muted-foreground focus-visible:ring-2 focus-visible:ring-ring"
            />
            <Button size="icon" onClick={submit} disabled={!text.trim()} aria-label="Send message">
              <ArrowUp className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>
    </>
  );
}

function MessageRow({ m, mine }: { m: ChatroomMessage; mine: boolean }) {
  if (m.system) {
    return (
      <div className="flex justify-center">
        <span className="rounded-full bg-muted px-3 py-0.5 text-[11px] text-muted-foreground">
          {m.text}
        </span>
      </div>
    );
  }
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      className={cn("flex flex-col", mine ? "items-end" : "items-start")}
    >
      <div className="mb-0.5 flex items-center gap-1.5 px-1">
        <span className="text-xs font-medium">{mine ? "You" : m.author}</span>
        <Badge variant={ROLE_VARIANT[m.role] ?? "muted"}>{humanize(m.role)}</Badge>
        <span className="text-[10px] text-muted-foreground">
          {new Date(m.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </span>
      </div>
      <div
        className={cn(
          "max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2 text-sm",
          mine ? "rounded-tr-sm bg-primary text-primary-foreground" : "rounded-tl-sm border bg-card",
        )}
      >
        {m.text}
      </div>
    </motion.div>
  );
}
