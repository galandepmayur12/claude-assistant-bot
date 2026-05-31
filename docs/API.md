# API Reference (v1)

Base URL: `http://localhost:8000/api/v1`

## Setup Wizard

| Method | Path | Description |
|--------|------|-------------|
| GET | `/setup/status` | Returns whether initial setup is complete |
| POST | `/setup/validate-database` | Test Oracle/SQLite connection |
| POST | `/setup/validate-claude` | Test Claude CLI path |
| POST | `/setup/complete` | Save config, create admin, init workspace |

### POST `/setup/complete` body

```json
{
  "database": { "host": "localhost", "port": 1521, "service": "XEPDB1", "user": "app", "password": "***" },
  "claude_cli_path": "C:\\Program Files\\Claude\\claude.exe",
  "workspace_dir": "C:\\claude-assistant\\workspace",
  "uploads_dir": "C:\\claude-assistant\\uploads",
  "default_system_prompt": "You are a helpful assistant.",
  "default_assistant_behavior": "professional, concise",
  "admin": { "name": "Admin", "email": "admin@example.com", "password": "***" },
  "use_sqlite_dev": false
}
```

## Users

| Method | Path | Description |
|--------|------|-------------|
| POST | `/users/register` | Guest/user registration (name, email) |
| GET | `/users/me` | Current user (JWT or session header) |
| POST | `/users/login` | Optional login (Phase 3) |

## Conversations

| Method | Path | Description |
|--------|------|-------------|
| POST | `/conversations` | Create conversation |
| GET | `/conversations` | List user conversations |
| GET | `/conversations/{id}` | Get with messages |
| DELETE | `/conversations/{id}` | Soft delete |
| GET | `/conversations/{id}/export` | Export JSON/Markdown |

## Messages

| Method | Path | Description |
|--------|------|-------------|
| POST | `/conversations/{id}/messages` | Send message (non-streaming fallback) |
| POST | `/conversations/{id}/regenerate` | Regenerate last assistant message |

## WebSocket

**URL:** `ws://localhost:8000/ws/chat/{conversation_id}?user_id={uuid}`

### Client → Server

```json
{ "type": "message", "content": "Hello" }
{ "type": "stop" }
```

### Server → Client

```json
{ "type": "typing", "active": true }
{ "type": "chunk", "content": "partial text" }
{ "type": "done", "message_id": "uuid", "execution_ms": 1200 }
{ "type": "error", "message": "..." }
```

## Assistant Profiles

| Method | Path | Description |
|--------|------|-------------|
| GET | `/assistant-profiles` | List profiles |
| POST | `/assistant-profiles` | Create (admin) |
| PUT | `/assistant-profiles/{id}` | Update |
| POST | `/assistant-profiles/{id}/context` | Upload markdown context |

## Admin

| Method | Path | Description |
|--------|------|-------------|
| GET | `/admin/users` | List users |
| GET | `/admin/executions` | Claude execution logs |
| GET | `/admin/audit-logs` | Audit trail |

## Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness |
| GET | `/health/ready` | DB + Claude readiness |
