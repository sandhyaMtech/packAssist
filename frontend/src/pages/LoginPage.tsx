import { useState } from "react";
import { motion } from "framer-motion";
import { Factory, HardHat, Wrench, ClipboardList, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/hooks/useAuth";
import { ROLES, type Role } from "@/context/AuthContext";
import { cn } from "@/lib/utils";

const ROLE_ICON: Record<Role, React.ComponentType<{ className?: string }>> = {
  operator: HardHat,
  engineer: Wrench,
  supervisor: ClipboardList,
};

/**
 * Sign-in screen: the user types their name and selects their role. The chosen
 * role determines which views and actions the app exposes.
 */
export function LoginPage() {
  const { login } = useAuth();
  const [name, setName] = useState("");
  const [role, setRole] = useState<Role>("operator");

  const submit = () => login(name, role);

  return (
    <div className="relative flex min-h-screen items-center justify-center bg-background bg-grid p-4">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
        className="w-full max-w-lg rounded-2xl border bg-card p-8 shadow-xl"
      >
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary text-primary-foreground">
            <Factory className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-semibold tracking-tight">PackAssist</h1>
            <p className="text-xs text-muted-foreground">Shop-Floor Operator Copilot</p>
          </div>
        </div>

        <label className="mb-1.5 block text-sm font-medium">Your name</label>
        <Input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Dana Okafor"
          onKeyDown={(e) => e.key === "Enter" && submit()}
          className="mb-5"
        />

        <p className="mb-2 text-sm font-medium">Sign in as</p>
        <div className="mb-6 space-y-2.5">
          {ROLES.map(({ role: r, label, blurb }) => {
            const Icon = ROLE_ICON[r];
            const active = role === r;
            return (
              <button
                key={r}
                type="button"
                onClick={() => setRole(r)}
                className={cn(
                  "flex w-full items-start gap-3 rounded-xl border p-3 text-left transition-colors",
                  active
                    ? "border-primary bg-primary/5 ring-1 ring-primary"
                    : "hover:border-primary/40 hover:bg-accent/40",
                )}
              >
                <div
                  className={cn(
                    "flex h-9 w-9 shrink-0 items-center justify-center rounded-lg",
                    active ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground",
                  )}
                >
                  <Icon className="h-4 w-4" />
                </div>
                <div>
                  <p className="text-sm font-medium">{label}</p>
                  <p className="text-xs text-muted-foreground">{blurb}</p>
                </div>
              </button>
            );
          })}
        </div>

        <Button className="w-full" onClick={submit}>
          Enter console
          <ArrowRight className="h-4 w-4" />
        </Button>

        <p className="mt-4 text-center text-[11px] text-muted-foreground">
          Demo sign-in — you self-select a role. Production would use real accounts.
        </p>
      </motion.div>
    </div>
  );
}
