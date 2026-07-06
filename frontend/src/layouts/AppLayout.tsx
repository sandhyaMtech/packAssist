import { Outlet } from "react-router-dom";
import { Sidebar } from "@/components/layout/Sidebar";

/** App shell: persistent sidebar rail + routed page content. */
export function AppLayout() {
  return (
    <div className="flex h-screen overflow-hidden bg-background">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <Outlet />
      </div>
    </div>
  );
}
