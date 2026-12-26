[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][int]$BackupId,
    [string]$LoginPath = "local",
    [string]$BackupDir = "",
    [int]$OperatorId = 1
)

$Root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { $python = "python" }
$toolArgs = @(
    (Join-Path $PSScriptRoot "backup_tool.py"), "drill-delete",
    "--login-path", $LoginPath, "--backup-id", "$BackupId", "--operator-id", "$OperatorId"
)
if ($BackupDir) { $toolArgs += @("--backup-dir", $BackupDir) }
& $python @toolArgs
exit $LASTEXITCODE
