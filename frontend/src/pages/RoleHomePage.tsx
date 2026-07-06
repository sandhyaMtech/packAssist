import { Navigate } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { OperatorHomePage } from "./OperatorHomePage";
import { SupervisorHomePage } from "./SupervisorHomePage";

/**
 * The index route renders a different home per role, so each role gets its own
 * landing experience rather than a shared console:
 *   operator   -> raise-request console
 *   supervisor -> approvals + fleet-risk dashboard
 *   engineer   -> their work-order queue
 */
export function RoleHomePage() {
  const { user } = useAuth();
  if (user?.role === "supervisor") return <SupervisorHomePage />;
  if (user?.role === "engineer") return <Navigate to="/work-orders" replace />;
  return <OperatorHomePage />;
}
