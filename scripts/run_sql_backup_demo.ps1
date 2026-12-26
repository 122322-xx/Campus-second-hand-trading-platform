[CmdletBinding()]
param(
    [string]$LoginPath = "local",
    [switch]$KeepFile
)

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
$mysql = $env:MYSQL_BIN
if (-not $mysql) {
    $candidate = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    if (Test-Path -LiteralPath $candidate) { $mysql = $candidate }
    else { $mysql = (Get-Command mysql.exe -ErrorAction Stop).Source }
}
$secure = $env:MYSQL_SECURE_FILE_PRIV
if (-not $secure) {
    $secure = (& $mysql "--login-path=$LoginPath" --batch --skip-column-names -e "SELECT @@secure_file_priv;" 2>$null | Out-String).Trim()
}
if (-not $secure -or $secure.ToUpperInvariant() -eq "NULL") { throw "secure_file_priv is empty; SQL export unavailable" }
$securePath = [System.IO.Path]::GetFullPath($secure)
$dir = Join-Path $securePath "bookcycle_backup"
New-Item -ItemType Directory -Path $dir -Force | Out-Null
$name = "bookcycle_demo_listing_" + (Get-Date -Format "yyyyMMdd_HHmmss") + "_" + ([guid]::NewGuid().ToString("N").Substring(0, 6)) + ".tsv"
$target = Join-Path $dir $name
$sqlPath = $target.Replace("\", "/")
$template = Get-Content -LiteralPath (Join-Path $Root "db\09_backup_restore.sql") -Raw -Encoding UTF8
$payload = $template.Replace("__BOOKCYCLE_LISTING_OUTFILE__", $sqlPath)
$payload | & $mysql "--login-path=$LoginPath" "--default-character-set=utf8mb4" "--table" "bookcycle"
$code = $LASTEXITCODE
if ($code -ne 0) { exit $code }
if (-not $KeepFile) {
    Remove-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
    Write-Output "Exported file removed after verification: $name"
}
exit 0
