# System Architecture

## High-Level Overview

```mermaid
flowchart TB
    subgraph Client["Browser (React)"]
        WZ[Setup Wizard]
        CH[Chat UI]
        AD[Admin Dashboard]
    end

    subgraph API["FastAPI Backend"]
        REST[REST API v1]
        WS[WebSocket /ws/chat]
        SW[Setup Service]
        CS[Chat Service]
        PS[Prompt Builder]
        CE[Claude Execution Service]
        SEC[Security Layer]
    end

    subgraph Data["Persistence"]
        ODB[(Oracle DB)]
        FS[Workspace FS]
        CFG[Encrypted Config]
    end

    subgraph AI["Local Windows Host"]
        CLI[Claude CLI subprocess]
    end

    WZ --> REST
    CH --> WS
    CH --> REST
    AD --> REST
    REST --> SW
    WS --> CS
    CS --> PS
    PS --> FS
    CS --> CE
    CE --> CLI
    CS --> ODB
    SW --> CFG
    SW --> ODB
    SEC --> CE
```

## Layered Context Architecture

Prompt assembly order (enforced by `PromptBuilder`):

1. `global.md` — platform-wide rules
2. `project.md` — project/client scope
3. `user.md` — per-user instructions
4. Assistant profile (personality, tone, restrictions)
5. Conversation history (configurable window)
6. Latest user message

Each layer is wrapped in XML-style delimiters to reduce prompt injection bleed-through.

## Module Boundaries

| Layer | Responsibility |
|-------|----------------|
| **API** | HTTP/WebSocket routing, validation, auth middleware |
| **Services** | Business logic, orchestration |
| **Repositories** | Data access (Oracle / SQLite) |
| **Providers** | Pluggable LLM backends (`ClaudeCLIProvider`) |
| **Core** | Config, crypto, logging, security utilities |

## Claude CLI Execution Flow

```mermaid
sequenceDiagram
    participant UI as Frontend
    participant WS as WebSocket Handler
    participant CS as ChatService
    participant PB as PromptBuilder
    participant CE as ClaudeExecutionService
    participant CLI as Claude CLI

    UI->>WS: user message
    WS->>CS: process_message()
    CS->>PB: build_prompt()
    PB-->>CS: prompt bundle path
    CS->>CE: execute_stream()
    CE->>CE: sanitize + temp dir
    CE->>CLI: subprocess (no shell)
    loop stdout lines
        CLI-->>CE: token chunk
        CE-->>WS: stream event
        WS-->>UI: JSON chunk
    end
    CS->>CS: persist assistant message
```

## Security Architecture

- **JWT** — HS256 access tokens; refresh in Phase 3
- **Subprocess** — `shell=False`, argument list only, path allowlist for CLI binary
- **Command sanitization** — User content never passed as shell arguments; written to temp file
- **Config encryption** — Fernet for DB passwords in `config.yaml`
- **RBAC** — `admin`, `user`, `guest` roles on `USERS.role`
- **Rate limiting** — Middleware stub (Phase 5 full implementation)
- **File validation** — Extension whitelist, max size, MIME sniffing

## Session Isolation

Each active chat session receives:

```
/workspace/temp/{session_id}/
  prompt.txt
  context_bundle/
```

Directory removed after execution or TTL cleanup job.

## Extensibility — Provider Abstraction

```python
class LLMProvider(Protocol):
    async def execute_stream(self, prompt: str, options: ExecutionOptions) -> AsyncIterator[str]: ...
    async def health_check(self) -> ProviderHealth: ...
```

Implementations: `ClaudeCLIProvider` (Phase 1), `OpenAIProvider`, `OllamaProvider` (Phase 4 stubs).

## Windows Considerations

- Paths via `pathlib.Path` — no hardcoded `/` assumptions
- Claude CLI resolved from config; validated with `--version`
- PowerShell scripts in `scripts/windows/` for service install and Task Scheduler
- Long path support: enable Windows long paths in deployment guide

## Folder Structure

```
claude-assistant-bot/
├── backend/app/
│   ├── api/v1/          # REST + WebSocket routers
│   ├── core/            # config, security, database
│   ├── models/          # Pydantic schemas
│   ├── repositories/    # repository pattern
│   ├── services/        # chat, setup, prompt, files
│   └── providers/       # LLM providers
├── frontend/src/
│   ├── features/        # wizard, chat, admin
│   ├── store/           # Zustand
│   └── api/             # React Query clients
├── workspace/
│   ├── global/global.md
│   ├── users/{user_id}/
│   ├── projects/{project_id}/
│   ├── contexts/
│   ├── temp/
│   └── logs/
├── database/schema/
└── config/
```
