param(
    [Parameter(Mandatory = $true)]
    [string]$AppPath
)

$nssm = "nssm"
$serviceName = "ClaudeAssistantAPI"
$python = Join-Path $AppPath "backend\.venv\Scripts\python.exe"
$uvicorn = Join-Path $AppPath "backend\.venv\Scripts\uvicorn.exe"

& $nssm install $serviceName $uvicorn "app.main:app" "--host" "0.0.0.0" "--port" "8000"
& $nssm set $serviceName AppDirectory (Join-Path $AppPath "backend")
& $nssm set $serviceName DisplayName "Claude Assistant API"
& $nssm start $serviceName

Write-Host "Service $serviceName installed. Requires NSSM in PATH."
