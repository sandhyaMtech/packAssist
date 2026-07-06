/** Team chatroom message — mirrors `app/schemas/chatroom.py`. */
export interface ChatroomMessage {
  id: number;
  author: string;
  role: string;
  text: string;
  system: boolean;
  created_at: string;
}
