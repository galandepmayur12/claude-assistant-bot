# Claude Assistant Bot Platform

Production-grade customizable AI assistant web platform for Windows environments, powered by **Claude CLI** as the execution engine and **Oracle Database** for persistence.

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- Oracle Database (or use SQLite dev mode)
- [Claude CLI](https://docs.anthropic.com/en/docs/claude-code) installed locally

### Development (SQLite fallback)

```powershell
# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — complete the **Setup Wizard** on first launch.

### Docker (recommended for quick demo)

```bash
cp .env.docker.example .env
docker compose up --build
# UI: http://localhost:8080/setup
```

SQLite tables are **created automatically** in the container. For Oracle: `docker compose --profile oracle up --build` — see [docs/DOCKER.md](docs/DOCKER.md).

### Production (Oracle + Windows)

See [docs/WINDOWS_INSTALL.md](docs/WINDOWS_INSTALL.md) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Repository Layout

```
├── backend/          # FastAPI application
├── frontend/         # React + Vite + TypeScript
├── database/         # Oracle DDL scripts
├── docs/             # Architecture, API, phased plan
├── config/           # Sample configuration
├── workspace/        # Runtime context directories
└── docker-compose.yml
```

## Phased Delivery

| Phase | Scope |
|-------|--------|
| **1** | MVP: setup wizard, chat, Claude CLI, SQLite/Oracle, WebSocket streaming |
| **2** | Context uploads, assistant profiles, layered prompts |
| **3** | Multi-user JWT, RBAC, session isolation |
| **4** | APScheduler, provider plugins (OpenAI, Ollama) |
| **5** | Rate limits, audit, production hardening |

Details: [docs/PHASED_IMPLEMENTATION.md](docs/PHASED_IMPLEMENTATION.md)

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Database ER Diagram](docs/diagrams/ER_DIAGRAM.md)
- [Sequence Diagrams](docs/diagrams/SEQUENCE_DIAGRAMS.md)

## License

Proprietary — internal POC.
