import { Link } from "react-router-dom";
import { useAppStore } from "@/store/appStore";

export default function AdminPage() {
  const user = useAppStore((s) => s.user);

  if (user?.role !== "admin") {
    return (
      <div className="p-8">
        <p>Admin access required.</p>
        <Link to="/">Back</Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen p-8 max-w-4xl mx-auto">
      <div className="flex justify-between items-center mb-8">
        <h1 className="text-2xl font-bold">Admin Dashboard</h1>
        <Link to="/" className="text-[var(--accent)]">
          ← Chat
        </Link>
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {[
          "Users",
          "Assistant Profiles",
          "Context Files",
          "Active Sessions",
          "Claude Executions",
          "Audit Logs",
          "Token Usage",
          "Errors",
        ].map((card) => (
          <div
            key={card}
            className="rounded-xl border border-slate-500/20 p-6 bg-[var(--surface-elevated)]"
          >
            <h2 className="font-medium mb-2">{card}</h2>
            <p className="text-sm text-[var(--muted)]">
              Phase 3 — API endpoints wired in backend schema; UI panels expand per release.
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}
