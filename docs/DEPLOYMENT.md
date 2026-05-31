# Deployment Guide

## Environment Variables

Copy `.env.example` to `.env` after setup wizard, or configure manually:

| Variable | Description |
|----------|-------------|
| `APP_ENV` | `development` \| `production` |
| `DATABASE_URL` | Oracle DSN or `sqlite+aiosqlite:///./data/app.db` |
| `JWT_SECRET` | Min 32 chars random string |
| `FERNET_KEY` | Fernet key for config encryption |
| `CLAUDE_CLI_PATH` | Absolute path to `claude` executable |
| `WORKSPACE_ROOT` | Workspace directory root |
| `CORS_ORIGINS` | Comma-separated frontend origins |

## Oracle Setup

1. Create tablespace and user:

```sql
CREATE USER claude_app IDENTIFIED BY "YourSecurePassword";
GRANT CONNECT, RESOURCE TO claude_app;
ALTER USER claude_app QUOTA UNLIMITED ON USERS;
```

2. Run schema:

```bash
sqlplus claude_app/YourSecurePassword@//host:1521/XEPDB1 @database/schema/001_initial_schema.sql
```

3. Install Python driver:

```bash
pip install oracledb
```

Set `DATABASE_URL=oracle+oracledb://claude_app:pass@host:1521/?service_name=XEPDB1`

## Docker (Optional)

```bash
docker compose up -d
```

- `api` — FastAPI on port 8000
- `frontend` — nginx serving built assets
- `oracle-xe` — optional dev database (profile `oracle`)

**Note:** Claude CLI must run on the **host** or a Windows VM with CLI installed; it is not containerized by default.

## Production Checklist

- [ ] TLS terminated at reverse proxy
- [ ] `JWT_SECRET` and `FERNET_KEY` from secrets manager
- [ ] Oracle connection pool sized for expected load
- [ ] Windows service account for API + restricted Claude CLI access
- [ ] Log rotation under `workspace/logs/`
- [ ] Backup policy for Oracle + uploaded context files
- [ ] Rate limiting enabled (`RATE_LIMIT_PER_MINUTE`)

## IIS Reverse Proxy (Windows)

Use URL Rewrite + ARR to proxy:

- `/api` → `http://127.0.0.1:8000`
- `/ws` → WebSocket upgrade to backend
- `/` → static frontend build

See `scripts/windows/install-iis-proxy.ps1`.
