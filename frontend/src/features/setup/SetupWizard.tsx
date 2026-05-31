import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch } from "@/api/client";
import { useAppStore } from "@/store/appStore";

const STEPS = [
  "Database",
  "Claude CLI",
  "Workspace",
  "Uploads",
  "System Prompt",
  "Behavior",
  "Admin Account",
  "Validate Claude",
  "Validate DB",
  "Complete",
];

type DbValidateResult = {
  ok: boolean;
  message: string;
  mode?: string;
  tables_created?: boolean;
  tables?: string[];
  database_path?: string;
  connection_display?: string;
};

function Field({
  label,
  hint,
  children,
  disabled,
}: {
  label: string;
  hint?: string;
  children: React.ReactNode;
  disabled?: boolean;
}) {
  return (
    <label className={`block ${disabled ? "opacity-50" : ""}`}>
      <span className="text-sm font-medium text-[var(--text)]">{label}</span>
      {hint && <span className="block text-xs text-[var(--muted)] mb-1">{hint}</span>}
      <div className="mt-1">{children}</div>
    </label>
  );
}

const inputClass =
  "w-full px-3 py-2 rounded-lg border border-slate-400/40 bg-transparent font-mono text-sm";

export default function SetupWizard() {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({
    use_sqlite_dev: true,
    host: "localhost",
    port: 1521,
    sid: "",
    service_name: "XEPDB1",
    db_user: "claude_app",
    db_password: "claude_app",
    claude_cli_path: "claude",
    workspace_dir: "../workspace",
    uploads_dir: "../workspace/uploads",
    default_system_prompt: "You are a helpful, accurate AI assistant.",
    default_assistant_behavior: "professional, concise",
    admin_name: "Admin",
    admin_email: "admin@example.com",
    admin_password: "ChangeMe123!",
  });
  const [log, setLog] = useState<string[]>([]);
  const [lastDbResult, setLastDbResult] = useState<DbValidateResult | null>(null);
  const { setSetupComplete, setAuth } = useAppStore();
  const navigate = useNavigate();

  const patch = (k: string, v: string | boolean | number) =>
    setForm((f) => ({ ...f, [k]: v }));

  const databasePayload = () => ({
    host: form.host,
    port: form.port,
    sid: form.sid,
    service_name: form.service_name,
    user: form.db_user,
    password: form.db_password,
    use_sqlite_dev: form.use_sqlite_dev,
  });

  const validateDb = async () => {
    const r = await apiFetch<DbValidateResult>("/api/v1/setup/validate-database", {
      method: "POST",
      body: JSON.stringify({ database: databasePayload() }),
    });
    setLastDbResult(r);
    const lines = [
      `Mode: ${r.mode ?? "unknown"}`,
      r.connection_display && `Connection: ${r.connection_display}`,
      r.database_path && `File: ${r.database_path}`,
      r.tables_created && `Tables created: yes (${r.tables?.length ?? 0})`,
      r.tables?.length ? `Tables: ${r.tables.join(", ")}` : null,
      `Result: ${r.message}`,
    ].filter(Boolean) as string[];
    setLog((l) => [...l, ...lines]);
    return r.ok;
  };

  const validateClaude = async () => {
    const r = await apiFetch<{ ok: boolean; message: string }>(
      "/api/v1/setup/validate-claude",
      { method: "POST", body: JSON.stringify({ claude_cli_path: form.claude_cli_path }) }
    );
    setLog((l) => [...l, `Claude: ${r.message}`]);
    return r.ok;
  };

  const complete = async () => {
    const res = await apiFetch<{
      ok: boolean;
      tables?: string[];
      tables_created?: boolean;
      database_url_masked?: string;
      token: { access_token: string; user: { id: string; name: string; email: string; role: string } };
    }>("/api/v1/setup/complete", {
      method: "POST",
      body: JSON.stringify({
        database: databasePayload(),
        claude_cli_path: form.claude_cli_path,
        workspace_dir: form.workspace_dir,
        uploads_dir: form.uploads_dir,
        default_system_prompt: form.default_system_prompt,
        default_assistant_behavior: form.default_assistant_behavior,
        admin: {
          name: form.admin_name,
          email: form.admin_email,
          password: form.admin_password,
        },
      }),
    });
    if (res.tables && res.tables.length > 0) {
      setLog((l) => [
        ...l,
        `Setup complete — DB: ${res.database_url_masked ?? "configured"}`,
        `Tables: ${res.tables!.join(", ")}`,
      ]);
    }
    if (res.token) {
      setAuth(res.token.access_token, res.token.user);
    }
    setSetupComplete(true);
    navigate("/welcome");
  };

  const next = async () => {
    if (step === 7) await validateClaude();
    if (step === 8) await validateDb();
    if (step === 9) {
      await complete();
      return;
    }
    setStep((s) => Math.min(s + 1, STEPS.length - 1));
  };

  const oracleMode = !form.use_sqlite_dev;

  return (
    <div className="min-h-screen p-8 max-w-2xl mx-auto">
      <h1 className="text-3xl font-bold mb-2">Setup Wizard</h1>
      <p className="text-[var(--muted)] mb-6">
        Step {step + 1} of {STEPS.length}: {STEPS[step]}
      </p>
      <div className="h-2 bg-slate-700/30 rounded mb-8">
        <div
          className="h-full bg-[var(--accent)] rounded transition-all"
          style={{ width: `${((step + 1) / STEPS.length) * 100}%` }}
        />
      </div>

      <div className="rounded-xl bg-[var(--surface-elevated)] p-6 border border-slate-500/20 space-y-4">
        {step === 0 && (
          <>
            <p className="text-sm text-[var(--muted)]">
              All connection fields are shown below. For <strong>local dev</strong>, choose
              SQLite — tables are created automatically in <code className="text-xs">backend/data/app.db</code>.
              For <strong>Oracle</strong>, fill host, port, SID or service name, username, and password.
            </p>

            <div className="flex flex-col gap-2 sm:flex-row">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="dbmode"
                  checked={form.use_sqlite_dev}
                  onChange={() => patch("use_sqlite_dev", true)}
                />
                SQLite (local file, auto-create tables)
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="radio"
                  name="dbmode"
                  checked={oracleMode}
                  onChange={() => patch("use_sqlite_dev", false)}
                />
                Oracle Database
              </label>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 border-t border-slate-500/20 pt-4">
              <Field
                label="Host"
                hint={oracleMode ? "DB server hostname" : "Not used for SQLite (shown for reference)"}
                disabled={!oracleMode}
              >
                <input
                  className={inputClass}
                  value={form.host}
                  onChange={(e) => patch("host", e.target.value)}
                  disabled={!oracleMode}
                  placeholder="localhost"
                />
              </Field>

              <Field
                label="Port"
                hint="Default Oracle listener: 1521"
                disabled={!oracleMode}
              >
                <input
                  type="number"
                  className={inputClass}
                  value={form.port}
                  onChange={(e) => patch("port", Number(e.target.value))}
                  disabled={!oracleMode}
                  placeholder="1521"
                />
              </Field>

              <Field
                label="SID (instance)"
                hint="Oracle SID e.g. ORCL — use SID or Service Name, not both required"
                disabled={!oracleMode}
              >
                <input
                  className={inputClass}
                  value={form.sid}
                  onChange={(e) => patch("sid", e.target.value)}
                  disabled={!oracleMode}
                  placeholder="ORCL (optional if using service name)"
                />
              </Field>

              <Field
                label="Service name (PDB)"
                hint="Pluggable DB service e.g. XEPDB1"
                disabled={!oracleMode}
              >
                <input
                  className={inputClass}
                  value={form.service_name}
                  onChange={(e) => patch("service_name", e.target.value)}
                  disabled={!oracleMode}
                  placeholder="XEPDB1"
                />
              </Field>

              <Field label="Username" hint="Database user / schema owner" disabled={!oracleMode}>
                <input
                  className={inputClass}
                  value={form.db_user}
                  onChange={(e) => patch("db_user", e.target.value)}
                  disabled={!oracleMode}
                  placeholder="claude_app"
                  autoComplete="username"
                />
              </Field>

              <Field label="Password" hint="Database password" disabled={!oracleMode}>
                <input
                  type="password"
                  className={inputClass}
                  value={form.db_password}
                  onChange={(e) => patch("db_password", e.target.value)}
                  disabled={!oracleMode}
                  placeholder="••••••••"
                  autoComplete="current-password"
                />
              </Field>
            </div>

            {form.use_sqlite_dev && (
              <div className="rounded-lg bg-emerald-500/10 border border-emerald-500/30 px-4 py-3 text-sm">
                SQLite mode: on validate/complete, the API creates{" "}
                <strong>users, conversations, messages</strong>, and related tables locally — no
                Oracle credentials required.
              </div>
            )}
          </>
        )}
        {step === 1 && (
          <input
            className={inputClass}
            placeholder="C:\path\to\claude.exe or claude"
            value={form.claude_cli_path}
            onChange={(e) => patch("claude_cli_path", e.target.value)}
          />
        )}
        {step === 2 && (
          <input className={inputClass} value={form.workspace_dir} onChange={(e) => patch("workspace_dir", e.target.value)} />
        )}
        {step === 3 && (
          <input className={inputClass} value={form.uploads_dir} onChange={(e) => patch("uploads_dir", e.target.value)} />
        )}
        {step === 4 && (
          <textarea className={`${inputClass} min-h-[120px]`} value={form.default_system_prompt} onChange={(e) => patch("default_system_prompt", e.target.value)} />
        )}
        {step === 5 && (
          <input className={inputClass} value={form.default_assistant_behavior} onChange={(e) => patch("default_assistant_behavior", e.target.value)} />
        )}
        {step === 6 && (
          <>
            <input className={`${inputClass} mb-2`} placeholder="Name" value={form.admin_name} onChange={(e) => patch("admin_name", e.target.value)} />
            <input className={`${inputClass} mb-2`} placeholder="Email" value={form.admin_email} onChange={(e) => patch("admin_email", e.target.value)} />
            <input type="password" className={inputClass} placeholder="Password" value={form.admin_password} onChange={(e) => patch("admin_password", e.target.value)} />
          </>
        )}
        {step >= 7 && (
          <div className="space-y-2">
            {step === 8 && lastDbResult && (
              <div className="rounded-lg border border-slate-500/30 p-3 text-sm font-mono mb-3">
                <div>Mode: {lastDbResult.mode}</div>
                {lastDbResult.connection_display && (
                  <div>Connection: {lastDbResult.connection_display}</div>
                )}
                {lastDbResult.database_path && <div>Path: {lastDbResult.database_path}</div>}
                {lastDbResult.tables_created && (
                  <div className="text-emerald-600 dark:text-emerald-400">
                    Tables created locally: {lastDbResult.tables?.join(", ")}
                  </div>
                )}
              </div>
            )}
            <ul className="text-sm text-[var(--muted)] font-mono space-y-1">
              {log.map((line, i) => (
                <li key={i}>{line}</li>
              ))}
              {step === 9 && <li>Click Complete to save configuration and create tables if needed.</li>}
            </ul>
          </div>
        )}
      </div>

      <div className="flex gap-3 mt-6">
        <button
          type="button"
          disabled={step === 0}
          onClick={() => setStep((s) => s - 1)}
          className="px-4 py-2 rounded border disabled:opacity-40"
        >
          Back
        </button>
        <button
          type="button"
          onClick={next}
          className="px-6 py-2 rounded bg-[var(--accent)] text-white font-medium"
        >
          {step === 9 ? "Complete Setup" : step === 8 ? "Validate DB & Next" : "Next"}
        </button>
      </div>
    </div>
  );
}
