[CmdletBinding()]
param(
    [string]$LoginPath = "local",
    [string]$Database = "bookcycle",
    [switch]$Rotate
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$EnvPath = Join-Path $Root "backend\.env"
$ExamplePath = Join-Path $Root "backend\.env.example"
$DclPath = Join-Path $Root "db\06_dac.sql"

$mysql = $env:MYSQL_BIN
if (-not $mysql) {
    $candidate = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    if (Test-Path -LiteralPath $candidate) { $mysql = $candidate }
    else { $mysql = (Get-Command mysql.exe -ErrorAction Stop).Source }
}
if (-not (Test-Path -LiteralPath $mysql)) { throw "mysql client not found" }
if (-not (Test-Path -LiteralPath $EnvPath)) { Copy-Item -LiteralPath $ExamplePath -Destination $EnvPath }

function New-LocalSecret {
    $bytes = New-Object byte[] 24
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return ([BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant())
}

function Set-EnvValue([string]$Text, [string]$Key, [string]$Value) {
    $pattern = "(?m)^" + [regex]::Escape($Key) + "=.*$"
    if ([regex]::IsMatch($Text, $pattern)) {
        return [regex]::Replace($Text, $pattern, { param($m) "$Key=$Value" })
    }
    return $Text.TrimEnd() + "`n$Key=$Value`n"
}

$originalText = Get-Content -LiteralPath $EnvPath -Raw -Encoding UTF8
$text = $originalText
$map = @{}
foreach ($line in ($text -split "`r?`n")) {
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        $map[$Matches[1]] = $Matches[2].Trim()
    }
}

$defaults = @{
    DB_HOST = "127.0.0.1"
    DB_PORT = "3306"
    DB_NAME = "bookcycle"
    DB_USER = "cx_app"
    AI_MODE = "mock"
    BACKUP_LOGIN_PATH = "local"
}
foreach ($key in $defaults.Keys) {
    if ([string]::IsNullOrWhiteSpace($map[$key]) -or $map[$key] -eq "change_me" -or $map[$key].StartsWith("replace_with_")) {
        $map[$key] = $defaults[$key]
        $text = Set-EnvValue $text $key $defaults[$key]
    }
}

$secretKeys = @("DB_PASSWORD", "CX_AI_READER_PASSWORD", "CX_REPORT_READER_PASSWORD", "CX_BACKUP_PASSWORD")
foreach ($key in $secretKeys) {
    $value = $map[$key]
    $missing = [string]::IsNullOrWhiteSpace($value) -or $value -eq "change_me" -or $value.StartsWith("replace_with_")
    if ($Rotate -or $missing) {
        $value = New-LocalSecret
        $map[$key] = $value
        $text = Set-EnvValue $text $key $value
    }
}

$prefix = @(
    "SET @cx_app_password='" + $map["DB_PASSWORD"] + "';"
    "SET @cx_ai_password='" + $map["CX_AI_READER_PASSWORD"] + "';"
    "SET @cx_report_password='" + $map["CX_REPORT_READER_PASSWORD"] + "';"
    "SET @cx_backup_password='" + $map["CX_BACKUP_PASSWORD"] + "';"
) -join "`n"
$sql = Get-Content -LiteralPath $DclPath -Raw -Encoding UTF8
$payload = $prefix + "`n" + $sql

$output = $payload | & $mysql "--login-path=$LoginPath" "--default-character-set=utf8mb4" 2>&1
$exitCode = $LASTEXITCODE
if ($exitCode -ne 0) {
    $output | ForEach-Object { Write-Output ($_.ToString()) }
    throw "DCL script failed with exit code $exitCode; backend/.env was not changed."
}

if ($text -ne $originalText) {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($EnvPath, $text, $utf8NoBom)
}

Write-Output "DCL applied for cx_app, cx_ai_reader, cx_report_reader, cx_backup."
Write-Output "Local credentials were generated/updated only in the ignored backend/.env (values hidden)."
Write-Output "Next: run backend\.venv\Scripts\python.exe scripts\prepare_backend.py if JWT_SECRET is still a placeholder."
