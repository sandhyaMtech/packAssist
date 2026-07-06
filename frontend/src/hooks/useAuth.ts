import { useContext } from "react";
import { AuthContext } from "@/context/AuthContext";

/** Access the current signed-in user + login/logout. Must be within AuthProvider. */
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
