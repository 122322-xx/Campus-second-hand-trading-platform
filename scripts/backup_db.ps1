[CmdletBinding()]
param(
    [string]$LoginPath = "local",
    [string]$Database = "bookcycle",
    [string]$OutputDir = "",
    [int]$OperatorId = 1
)

$Root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { $python = "python" }
$toolArgs = @(
    (Join-Path $PSScriptRoot "backup_tool.py"), "backup-db",
    "--login-path", $LoginPath, "--database", $Database, "--operator-id", "$OperatorId"
)
if ($OutputDir) { $toolArgs += @("--output-dir", $OutputDir) }
& $python @toolArgs
exit $LASTEXITCODE
