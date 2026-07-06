import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/layouts/AppLayout";
import { RoleHomePage } from "@/pages/RoleHomePage";
import { CopilotPage } from "@/pages/CopilotPage";
import { HistoryPage } from "@/pages/HistoryPage";
import { WorkOrdersPage } from "@/pages/WorkOrdersPage";
import { ChatroomPage } from "@/pages/ChatroomPage";
import { LoginPage } from "@/pages/LoginPage";
import { useAuth } from "@/hooks/useAuth";

/**
 * Route table. Unauthenticated users see the sign-in screen; once a role is
 * chosen, the app shell + a role-specific home page (RoleHomePage) take over.
 */
export default function App() {
  const { user } = useAuth();

  if (!user) return <LoginPage />;

  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<RoleHomePage />} />
        <Route path="copilot" element={<CopilotPage />} />
        <Route path="work-orders" element={<WorkOrdersPage />} />
        <Route path="team-chat" element={<ChatroomPage />} />
        <Route path="history" element={<HistoryPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
