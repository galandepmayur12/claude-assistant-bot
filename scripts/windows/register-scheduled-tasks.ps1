$action = New-ScheduledTaskAction -Execute "PowerShell.exe" -Argument "-File `"$PSScriptRoot\cleanup-temp.ps1`""
$trigger = New-ScheduledTaskTrigger -Daily -At 2am
Register-ScheduledTask -TaskName "ClaudeAssistant-CleanupTemp" -Action $action -Trigger $trigger -Description "Cleanup workspace temp files"

Write-Host "Registered ClaudeAssistant-CleanupTemp (daily 2 AM)"
