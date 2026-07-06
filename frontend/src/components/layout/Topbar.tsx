import { NavLink } from "react-router-dom";
import {
  Bot,
  History,
  Wrench,
  LogOut,
  MessagesSquare,
  PlusCircle,
  LayoutDashboard,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { HealthIndicator } from "./HealthIndicator";
import { ThemeToggle } from "./ThemeToggle";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import type { Role } from "@/context/AuthContext";

const ROLE_LABEL: Record<Role, string> = {
  operator: "Operator",
  engineer: "Engineer",
  supervisor: "Supervisor",
};

interface TopbarProps {
  title: string;
  subtitle?: string;
}

/** Sticky page header: title, current user + role, live health, theme, sign-out. */
export function Topbar({ title, subtitle }: TopbarProps) {
  const { user, logout } = useAuth();

  const homeItem =
    user?.role === "supervisor"
      ? { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true }
      : user?.role === "engineer"
        ? { to: "/work-orders", label: "Orders", icon: Wrench, end: false }
        : { to: "/", label: "Home", icon: PlusCircle, end: true };

  const mobileNav = [
    homeItem,
    { to: "/copilot", label: "Copilot", icon: Bot, end: false },
    { to: "/team-chat", label: "Chat", icon: MessagesSquare, end: false },
    { to: "/history", label: "History", icon: History, end: false },
  ];

  return (
    <header className="sticky top-0 z-20 border-b bg-background/80 backdrop-blur">
      <div className="flex h-16 items-center justify-between gap-4 px-4 md:px-6">
        <div className="min-w-0">
          <h1 className="truncate text-base font-semibold tracking-tight">{title}</h1>
          {subtitle && <p className="truncate text-xs text-muted-foreground">{subtitle}</p>}
        </div>
        <div className="flex items-center gap-2">
          {user && (
            <div className="hidden items-center gap-2 rounded-full border bg-card px-3 py-1 sm:flex">
              <span className="max-w-[10rem] truncate text-xs font-medium">{user.name}</span>
              <Badge variant="secondary">{ROLE_LABEL[user.role]}</Badge>
            </div>
          )}
          <HealthIndicator />
          <ThemeToggle />
          {user && (
            <Button variant="ghost" size="icon" onClick={logout} aria-label="Sign out" title="Sign out">
              <LogOut className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {/* Mobile navigation (sidebar is hidden below md). */}
      <nav className="flex gap-1 border-t px-2 py-1.5 md:hidden">
        {mobileNav.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              cn(
                "flex flex-1 items-center justify-center gap-1.5 rounded-md px-2 py-1.5 text-xs font-medium",
                isActive ? "bg-primary/10 text-primary" : "text-muted-foreground",
              )
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}
      </nav>
    </header>
  );
}
