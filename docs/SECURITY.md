# Security Architecture

## Authentication & Authorization

- **JWT (HS256)** — Bearer token on API routes; `X-User-Id` header for dev/guest fallback
- **RBAC** — Roles: `admin`, `user`, `guest` (enforced in Phase 3 admin routes)
- **Password storage** — bcrypt via passlib

## Configuration Secrets

- Setup wizard generates **Fernet** key written to `.env`
- Database passwords stored encrypted in `CONFIGURATIONS` table
- Never commit `.env` or `config/config.yaml` with real secrets

## Claude CLI Subprocess Hardening

| Control | Implementation |
|---------|----------------|
| No shell | `asyncio.create_subprocess_exec` only |
| Argument list | CLI path + `--print` + bounded prompt string |
| Sanitization | `sanitize_cli_argument()` strips control characters |
| Isolation | Per-session temp directory under `workspace/temp/` |
| Cancellation | `terminate()` / `kill()` on stop or timeout |
| Timeout | Configurable `CLAUDE_TIMEOUT_SECONDS` |

User message content is **never** interpolated into a shell command string.

## Prompt Injection Mitigation

- Layered context wrapped in `<tag>...</tag>` delimiters
- Heuristic scan via `scan_prompt_injection()` logs warnings
- Security notice injected when patterns match
- User message in dedicated `<user_message>` block marked untrusted

## File Upload (Phase 2)

- Extension allowlist: `.md`, `.txt`, `.markdown`
- Max size from `MAX_UPLOAD_MB`
- Stored outside web root under `workspace/uploads/`

## Rate Limiting (Phase 5)

- `slowapi` dependency included; wire per-route limits in production

## Audit

- `AUDIT_LOGS` table for admin actions
- `CLAUDE_EXECUTIONS` for observability

## Production Recommendations

1. Rotate `JWT_SECRET` and `FERNET_KEY` on schedule
2. Run API under dedicated Windows service account
3. Restrict Claude CLI binary path via config allowlist
4. Enable TLS and HSTS at reverse proxy
5. Oracle column-level encryption for sensitive CLOB fields if required
