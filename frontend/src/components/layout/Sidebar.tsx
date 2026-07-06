import { NavLink } from "react-router-dom";
import { motion } from "framer-motion";
import {
  Bot,
  History,
  Factory,
  Wrench,
  MessagesSquare,
  PlusCircle,
  LayoutDashboard,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/hooks/useAuth";

/** Left navigation rail — the home item and layout adapt to the user's role. */
export function Sidebar() {
  const { user } = useAuth();

  const homeItem =
    user?.role === "supervisor"
      ? { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true }
      : user?.role === "engineer"
        ? { to: "/work-orders", label: "My Work Orders", icon: Wrench, end: false }
        : { to: "/", label: "Raise Request", icon: PlusCircle, end: true };

  const nav = [
    homeItem,
    { to: "/copilot", label: "Copilot", icon: Bot, end: false },
    { to: "/team-chat", label: "Team Chat", icon: MessagesSquare, end: false },
    { to: "/history", label: "History", icon: History, end: false },
  ];

  return (
    <aside className="hidden w-64 shrink-0 flex-col border-r bg-card/50 md:flex">
      <div className="flex h-16 items-center gap-2.5 border-b px-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
          <Factory className="h-5 w-5" />
        </div>
        <div className="leading-tight">
          <p className="text-sm font-semibold tracking-tight">PackAssist</p>
          <p className="text-[11px] text-muted-foreground">Operator Copilot</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {nav.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              cn(
                "relative flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "text-primary"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground",
              )
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  <motion.span
                    layoutId="nav-active"
                    className="absolute inset-0 rounded-md bg-primary/10"
                    transition={{ type: "spring", stiffness: 400, damping: 32 }}
                  />
                )}
                <Icon className="relative h-4 w-4" />
                <span className="relative">{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="border-t p-4 text-[11px] leading-relaxed text-muted-foreground">
        <p className="font-medium text-foreground">Shop-Floor Copilot</p>
        <p>Live machine data, RAG manuals, ML risk & maintenance actions.</p>
      </div>
    </aside>
  );
}
