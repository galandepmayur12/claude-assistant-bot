# Docker Deployment

## Option A — SQLite (simplest, local tables auto-created)

Tables are created automatically when the API container starts (`AUTO_INIT_DB=true`) and again when you complete the setup wizard.

```bash
cp .env.docker.example .env
docker compose up --build
```

| URL | Purpose |
|-----|---------|
| http://localhost:8080 | Web UI (nginx → API proxy) |
| http://localhost:8000/api/v1/health | API health |

1. Open **http://localhost:8080/setup**
2. Choose **SQLite** — host/port/SID/user/password stay visible but grayed out
3. Step **Validate DB** — confirms tables in `/app/data/app.db` inside the container
4. Complete wizard and register

Persisted data: Docker volume `api-data` (SQLite file), bind mount `./workspace`.

---

## Option B — Oracle XE in Docker

```bash
cp .env.docker.example .env
```

Edit `.env`:

```env
DB_MODE=oracle
DB_HOST=oracle
DB_PORT=1521
DB_SERVICE_NAME=XEPDB1
DB_USER=claude_app
DB_PASSWORD=claude_app
DATABASE_URL=oracle+oracledb://claude_app:claude_app@oracle:1521/?service_name=XEPDB1
```

Start with Oracle profile (first boot ~2 min for Oracle healthcheck):

```bash
docker compose --profile oracle up --build
```

In the setup wizard (**Database** step), use:

| Field | Value |
|-------|--------|
| Mode | Oracle Database |
| Host | `oracle` |
| Port | `1521` |
| Service name | `XEPDB1` |
| SID | *(leave empty if using service name)* |
| Username | `claude_app` |
| Password | `claude_app` |

**Validate DB** connects and runs `create_all` for all application tables.

---

## Environment variables (database)

| Variable | Description |
|----------|-------------|
| `DB_MODE` | `sqlite` or `oracle` |
| `DATABASE_URL` | SQLAlchemy URL (set in `.env`) |
| `DB_HOST` | Oracle hostname (`oracle` in Compose) |
| `DB_PORT` | Listener port (default `1521`) |
| `DB_SID` | Instance SID (optional) |
| `DB_SERVICE_NAME` | PDB service (e.g. `XEPDB1`) |
| `DB_USER` / `DB_PASSWORD` | Credentials |
| `AUTO_INIT_DB` | `true` = create tables on container start |

---

## Commands

```bash
# Logs
docker compose logs -f api

# Shell into API container
docker compose exec api sh

# Rebuild after code changes
docker compose up --build -d

# Stop and remove volumes (reset DB)
docker compose down -v
```

---

## Claude CLI note

Claude CLI is **not** inside the image. For real AI responses on Windows, run the API on the host or mount the CLI binary. For Docker-only demos, validation may fail until CLI is available on the host path configured in setup.

---

## Tables created locally (SQLite / Oracle)

Both modes use SQLAlchemy `create_all`:

- `assistant_profiles`
- `users`
- `conversations`
- `messages`
- `context_files`
- `configurations`
- `audit_logs`
- `claude_executions`

Oracle production DDL also available: `database/schema/001_initial_schema.sql`.
