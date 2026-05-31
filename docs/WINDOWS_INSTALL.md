# Windows Installation

## Prerequisites

1. **Windows 10/11** or Windows Server 2019+
2. **Python 3.11+** — [python.org](https://www.python.org/downloads/) — check "Add to PATH"
3. **Node.js 20 LTS**
4. **Oracle Instant Client** — required for `oracledb` thick mode (optional thin mode)
5. **Claude CLI** — install per Anthropic documentation

## Step 1: Install Claude CLI

```powershell
# Verify installation
claude --version
# Or custom path:
& "C:\Users\<you>\AppData\Local\Programs\claude\claude.exe" --version
```

Record the full path for the setup wizard.

## Step 2: Clone and Configure

```powershell
cd C:\apps
git clone <repo-url> claude-assistant-bot
cd claude-assistant-bot\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Step 3: Run Setup Wizard

```powershell
# Terminal 1 - API
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Terminal 2 - Frontend
cd ..\frontend
npm install
npm run dev
```

Browse to `http://localhost:5173/setup` and complete all 10 steps.

## Step 4: Windows Service (NSSM)

```powershell
.\scripts\windows\install-service.ps1 -AppPath "C:\apps\claude-assistant-bot"
```

Registers `ClaudeAssistantAPI` service running uvicorn.

## Step 5: Task Scheduler (Automation)

```powershell
.\scripts\windows\register-scheduled-tasks.ps1
```

Jobs (Phase 4):

- `ClaudeAssistant-CleanupTemp` — daily 2 AM
- `ClaudeAssistant-Summarize` — weekly Sunday 3 AM

## Path Handling

- Use **backslashes** in UI forms; backend normalizes via `pathlib`
- Avoid spaces in `CLAUDE_CLI_PATH` when possible, or always quote in config
- Workspace default: `C:\claude-assistant\workspace`

## PowerShell Execution Policy

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Claude CLI not found | Set absolute path in `config.yaml` |
| Oracle ORA-12154 | Check `TNS_ADMIN` and service name |
| WebSocket blocked | Enable WebSocket in IIS ARR |
| Long paths | `New-ItemProperty HKLM:\...\FileSystem -Name LongPathsEnabled -Value 1` |
