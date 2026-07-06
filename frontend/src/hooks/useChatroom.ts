/** Poll the shared team chatroom (simple full-list poll; demo-grade). */
import { useQuery } from "@tanstack/react-query";
import { getMessages } from "@/services/chatroomService";
import type { ChatroomMessage } from "@/types";

export function useChatroom(pollMs = 3000) {
  return useQuery<ChatroomMessage[]>({
    queryKey: ["chatroom"],
    queryFn: ({ signal }) => getMessages(0, signal),
    refetchInterval: pollMs,
    refetchOnWindowFocus: true,
    retry: false,
  });
}
