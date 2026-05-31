# Phased Implementation Plan

## Phase 1 — Core MVP (Current)

**Goal:** End-to-end chat with setup wizard and Claude CLI execution.

| Component | Deliverable |
|-----------|-------------|
| Setup Wizard | 10-step UI + `/api/v1/setup/*` APIs |
| Chat | WebSocket streaming, message persistence |
| Claude Engine | Subprocess isolation, prompt assembly, sanitization |
| Database | Oracle DDL + SQLite dev repository |
| Config | `config.yaml`, encrypted secrets, `.env` generation |
| Frontend | React chat UI, guest registration (name/email) |

**Exit criteria:** User completes wizard → chats → messages stored → streamed Claude response.

---

## Phase 2 — Customization Layer

| Component | Deliverable |
|-----------|-------------|
| Context System | `global.md`, `project.md`, `user.md` upload + versioning |
| Assistant Profiles | CRUD, personality, tone, restrictions |
| Prompt Builder | Layered assembly with cache invalidation |
| File Management | Drag-drop uploads, validation, workspace paths |
| Settings Panel | Per-user assistant selector |

**Exit criteria:** User uploads `user.md` → behavior changes on next message.

---

## Phase 3 — Streaming + Multi-user

| Component | Deliverable |
|-----------|-------------|
| JWT Auth | Login, refresh tokens, optional guest mode |
| RBAC | Admin / user / guest roles |
| Session Isolation | Per-conversation temp dirs, concurrent sessions |
| Admin Dashboard | Users, profiles, executions, errors |
| Export | Conversation JSON/Markdown export |

**Exit criteria:** Two users concurrent chats with isolated contexts.

---

## Phase 4 — Automation + Plugins

| Component | Deliverable |
|-----------|-------------|
| APScheduler | Summarize, report, cleanup jobs |
| Windows Task Scheduler | PowerShell registration scripts |
| Provider Abstraction | `LLMProvider` interface |
| Plugins | OpenAI, Ollama, Gemini stubs |
| MCP / RAG hooks | Extension points in `providers/` |

**Exit criteria:** Nightly conversation summary job runs on Windows.

---

## Phase 5 — Production Hardening

| Component | Deliverable |
|-----------|-------------|
| Rate Limiting | Per-IP and per-user limits |
| Prompt Injection | Input scanning, delimiter boundaries |
| Audit Logs | Full admin audit trail |
| Observability | Structured logging, metrics hooks |
| HA / Scale | Connection pooling, horizontal API notes |
| Security Review | Pen-test checklist, secrets rotation |

**Exit criteria:** Load test 50 concurrent WebSocket sessions with SLA targets.

---

## Recommended Production Improvements

1. **Oracle RAC** + connection pool (`oracledb` pool min/max)
2. **Redis** for session cache and rate-limit counters
3. **Reverse proxy** (IIS or nginx) with TLS termination
4. **Secrets Manager** (Azure Key Vault / AWS Secrets) instead of local Fernet only
5. **Claude CLI sandbox** — dedicated Windows service account, job objects for CPU/memory limits
6. **Object storage** (S3/Azure Blob) for context file versions
7. **OpenTelemetry** tracing from WebSocket → subprocess
8. **CI/CD** — GitHub Actions with Oracle XE test container
9. **Backup** — RMAN + conversation export to cold storage
10. **DR** — documented RPO/RTO for `MESSAGES` and `CONTEXT_FILES`
