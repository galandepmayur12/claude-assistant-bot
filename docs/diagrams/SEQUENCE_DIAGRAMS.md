# Sequence Diagrams

## Setup Wizard (First Startup)

```mermaid
sequenceDiagram
    participant U as User
    participant FE as React Wizard
    participant API as Setup API
    participant DB as Oracle
    participant FS as Filesystem

    U->>FE: Open app
    FE->>API: GET /setup/status
    API-->>FE: setup_complete=false
    U->>FE: Step 1-5 config forms
    FE->>API: POST /setup/validate-database
    API->>DB: test connection
    DB-->>API: OK
    FE->>API: POST /setup/validate-claude
    API-->>FE: CLI version OK
    U->>FE: Create admin + defaults
    FE->>API: POST /setup/complete
    API->>FS: write config.yaml, .env, workspace dirs
    API->>DB: run migrations / seed admin
    API-->>FE: JWT + setup_complete=true
```

## Regenerate Response

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Chat UI
    participant WS as WebSocket
    participant CS as ChatService
    participant CE as Claude CLI

    U->>FE: Click Regenerate
    FE->>WS: { type: "regenerate" }
    WS->>CS: regenerate_last()
    CS->>CS: soft-delete last assistant message
    CS->>CE: execute_stream(previous user msg)
    CE-->>WS: chunks
    WS-->>FE: stream UI update
    CS->>CS: insert new assistant message
```

## Stop Generation

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant WS as WebSocket
    participant CE as ExecutionService

    FE->>WS: { type: "stop" }
    WS->>CE: cancel(session_id)
    CE->>CE: terminate subprocess
    WS-->>FE: { type: "stopped" }
```
