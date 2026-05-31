import { useEffect } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/api/client";
import { useAppStore } from "@/store/appStore";
import SetupWizard from "@/features/setup/SetupWizard";
import ChatPage from "@/features/chat/ChatPage";
import WelcomePage from "@/features/auth/WelcomePage";
import AdminPage from "@/features/admin/AdminPage";

function SetupGuard({ children }: { children: React.ReactNode }) {
  const { setupComplete, setSetupComplete } = useAppStore();
  const { data, isLoading } = useQuery({
    queryKey: ["setup-status"],
    queryFn: () => apiFetch<{ setup_complete: boolean }>("/api/v1/setup/status"),
  });

  useEffect(() => {
    if (data) setSetupComplete(data.setup_complete);
  }, [data, setSetupComplete]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-[var(--muted)]">
        Loading…
      </div>
    );
  }
  if (!setupComplete && !data?.setup_complete) {
    return <Navigate to="/setup" replace />;
  }
  return <>{children}</>;
}

export default function App() {
  const { theme } = useAppStore();

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }, [theme]);

  return (
    <Routes>
      <Route path="/setup" element={<SetupWizard />} />
      <Route path="/welcome" element={<WelcomePage />} />
      <Route
        path="/"
        element={
          <SetupGuard>
            <ChatPage />
          </SetupGuard>
        }
      />
      <Route
        path="/admin"
        element={
          <SetupGuard>
            <AdminPage />
          </SetupGuard>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
