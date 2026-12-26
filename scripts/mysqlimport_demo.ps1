[CmdletBinding()]
param([string]$LoginPath = "local")

$Root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $Root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) { $python = "python" }
& $python (Join-Path $PSScriptRoot "backup_tool.py") "mysqlimport-demo" "--login-path" $LoginPath
exit $LASTEXITCODE
