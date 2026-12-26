[CmdletBinding()]
param(
    [string]$TaskName = "BookCycle-Daily-Backup",
    [string]$At = "23:30",
    [string]$LoginPath = "local",
    [int]$OperatorId = 1,
    [string]$OutputDir = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$entry = Join-Path $Root "scripts\backup_db.ps1"
if (-not (Test-Path -LiteralPath $entry)) { throw "backup_db.ps1 not found" }
$time = [datetime]::ParseExact($At, "HH:mm", [System.Globalization.CultureInfo]::InvariantCulture)
$shell = Join-Path $env:SystemRoot "System32\WindowsPowerShell\v1.0\powershell.exe"
$arguments = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$entry`" -LoginPath $LoginPath -OperatorId $OperatorId"
if ($OutputDir) { $arguments += " -OutputDir `"$OutputDir`"" }

$action = New-ScheduledTaskAction -Execute $shell -Argument $arguments -WorkingDirectory $Root
$trigger = New-ScheduledTaskTrigger -Daily -At $time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Force `
    -Description "BookCycle local daily mysqldump backup (login-path, no stored password)." | Out-Null
$task = Get-ScheduledTask -TaskName $TaskName
$info = Get-ScheduledTaskInfo -TaskName $TaskName
[pscustomobject]@{
    task_name = $task.TaskName
    state = "$($task.State)"
    daily_at = $At
    next_run = "$($info.NextRunTime)"
    action = $shell
    script = $entry
} | ConvertTo-Json -Compress
