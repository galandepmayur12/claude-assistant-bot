import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch } from "@/api/client";
import { useAppStore } from "@/store/appStore";

export default function WelcomePage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const setAuth = useAppStore((s) => s.setAuth);
  const navigate = useNavigate();

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await apiFetch<{
        access_token: string;
        user: { id: string; name: string; email: string; role: string };
      }>("/api/v1/users/register", {
        method: "POST",
        body: JSON.stringify({ name, email }),
      });
      setAuth(res.access_token, res.user);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-6">
      <form
        onSubmit={submit}
        className="w-full max-w-md rounded-2xl bg-[var(--surface-elevated)] p-8 shadow-xl border border-slate-200/10"
      >
        <h1 className="text-2xl font-semibold mb-2">Welcome</h1>
        <p className="text-[var(--muted)] mb-6 text-sm">
          Enter your name and email to start chatting.
        </p>
        <label className="block mb-4">
          <span className="text-sm text-[var(--muted)]">Name</span>
          <input
            className="mt-1 w-full rounded-lg border border-slate-300/30 bg-transparent px-3 py-2"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </label>
        <label className="block mb-6">
          <span className="text-sm text-[var(--muted)]">Email</span>
          <input
            type="email"
            className="mt-1 w-full rounded-lg border border-slate-300/30 bg-transparent px-3 py-2"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        {error && <p className="text-red-500 text-sm mb-4">{error}</p>}
        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-lg bg-[var(--accent)] text-white py-2.5 font-medium hover:opacity-90 disabled:opacity-50"
        >
          {loading ? "Starting…" : "Continue to Chat"}
        </button>
      </form>
    </div>
  );
}
