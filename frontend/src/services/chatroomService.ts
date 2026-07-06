/** Team chatroom API (GET/POST /chatroom/messages). */
import { getJson, postJson } from "./apiClient";
import type { ChatroomMessage } from "@/types";

export function getMessages(since = 0, signal?: AbortSignal): Promise<ChatroomMessage[]> {
  return getJson<ChatroomMessage[]>(`/chatroom/messages?since=${since}`, { signal });
}

export function postMessage(body: {
  author: string;
  role: string;
  text: string;
  system?: boolean;
}): Promise<ChatroomMessage> {
  return postJson<ChatroomMessage>("/chatroom/messages", body);
}
