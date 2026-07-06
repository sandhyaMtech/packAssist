/**
 * Role-based access context.
 *
 * This is a lightweight, demo-appropriate sign-in: the user identifies
 * themselves by name and picks their role (operator / engineer / supervisor).
 * The choice is persisted to localStorage and drives which views and actions
 * the app exposes. It is NOT secure authentication — a production deployment
 * would back this with real accounts + a backend auth check (see ROADMAP).
 */
import { createContext, useCallback, useEffect, useMemo, useState } from "react";

export type Role = "operator" | "engineer" | "supervisor";

export interface AuthUser {
  name: string;
  role: Role;
}

export const ROLES: { role: Role; label: string; blurb: string }[] = [
  {
    role: "operator",
    label: "Machine Operator",
    blurb: "Run the line — check machine status and sensors, and ask the copilot for help.",
  },
  {
    role: "engineer",
    label: "Maintenance Engineer",
    blurb: "Fix things — see the work orders assigned to you and act on them.",
  },
  {
    role: "supervisor",
    label: "Production Supervisor",
    blurb: "Oversee the floor — fleet-wide risk alerts, dispatch, and full access.",
  },
];

interface AuthContextValue {
  user: AuthUser | null;
  login: (name: string, role: Role) => void;
  logout: () => void;
}

// eslint-disable-next-line react-refresh/only-export-components
export const AuthContext = createContext<AuthContextValue | null>(null);

const STORAGE_KEY = "packassist.auth";

function initialUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as AuthUser;
    if (parsed?.name && parsed?.role) return parsed;
    return null;
  } catch {
    return null;
  }
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(initialUser);

  useEffect(() => {
    if (user) localStorage.setItem(STORAGE_KEY, JSON.stringify(user));
    else localStorage.removeItem(STORAGE_KEY);
  }, [user]);

  const login = useCallback((name: string, role: Role) => {
    setUser({ name: name.trim() || "Operator", role });
  }, []);

  const logout = useCallback(() => setUser(null), []);

  const value = useMemo(() => ({ user, login, logout }), [user, login, logout]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
