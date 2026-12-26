[CmdletBinding()]
param([string]$LoginPath = "local")

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
$EnvPath = Join-Path $Root "backend\.env"
$mysql = $env:MYSQL_BIN
if (-not $mysql) {
    $candidate = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    if (Test-Path -LiteralPath $candidate) { $mysql = $candidate }
    else { $mysql = (Get-Command mysql.exe -ErrorAction Stop).Source }
}
$mysqldump = Join-Path (Split-Path -Parent $mysql) "mysqldump.exe"
if (-not (Test-Path -LiteralPath $mysqldump)) { $mysqldump = (Get-Command mysqldump.exe -ErrorAction Stop).Source }

$envMap = @{}
foreach ($line in (Get-Content -LiteralPath $EnvPath -Encoding UTF8)) {
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') { $envMap[$Matches[1]] = $Matches[2].Trim() }
}
foreach ($key in @("DB_PASSWORD", "CX_AI_READER_PASSWORD", "CX_REPORT_READER_PASSWORD", "CX_BACKUP_PASSWORD")) {
    if ([string]::IsNullOrWhiteSpace($envMap[$key])) { throw "Run scripts/setup_dac.ps1 first; missing $key" }
}

function New-RandomHex([int]$ByteCount) {
    $bytes = New-Object byte[] $ByteCount
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return ([BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant())
}

function Invoke-Admin([string]$Sql) {
    $output = $Sql | & $mysql "--login-path=$LoginPath" "--default-character-set=utf8mb4" "--batch" "--skip-column-names" 2>&1
    return [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = (($output | ForEach-Object { $_.ToString() }) -join "`n") }
}

function Invoke-AsUser([string]$User, [string]$Password, [string]$Sql) {
    $old = $env:MYSQL_PWD
    try {
        $env:MYSQL_PWD = $Password
        $output = $Sql | & $mysql "--host=127.0.0.1" "--port=3306" "--user=$User" "--default-character-set=utf8mb4" "--batch" "--skip-column-names" "bookcycle" 2>&1
        return [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = (($output | ForEach-Object { $_.ToString() }) -join "`n") }
    }
    finally {
        if ($null -eq $old) { Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue } else { $env:MYSQL_PWD = $old }
    }
}

function Show-Result([string]$Title, $Result) {
    Write-Output "--- $Title ---"
    if ($Result.Output) { Write-Output $Result.Output }
    Write-Output "exit=$($Result.ExitCode)"
}

function Assert-Success($Result, [string]$Title) {
    Show-Result $Title $Result
    if ($Result.ExitCode -ne 0) { throw "$Title failed" }
}

function Assert-Denied($Result, [string]$Title) {
    Show-Result $Title $Result
    if ($Result.ExitCode -eq 0) { throw "$Title unexpectedly succeeded" }
}

Write-Output "DAC least-privilege verification on local bookcycle (no passwords shown)"
try {
    foreach ($account in @("cx_app", "cx_ai_reader", "cx_report_reader", "cx_backup")) {
        Assert-Success (Invoke-Admin "SHOW GRANTS FOR '$account'@'localhost';") "SHOW GRANTS $account"
    }

    Assert-Success (Invoke-AsUser "cx_app" $envMap["DB_PASSWORD"] "SELECT COUNT(*) AS listings_visible FROM listing;") "cx_app can query business table"
    Assert-Denied (Invoke-AsUser "cx_app" $envMap["DB_PASSWORD"] "CREATE TABLE dac_probe_should_fail (id int);") "cx_app cannot create table"
    Assert-Denied (Invoke-AsUser "cx_app" $envMap["DB_PASSWORD"] "SELECT COUNT(*) FROM mysql.user;") "cx_app cannot read mysql.user"
    Assert-Denied (Invoke-AsUser "cx_app" $envMap["DB_PASSWORD"] "GRANT SELECT ON bookcycle.listing TO 'cx_ai_reader'@'localhost';") "cx_app has no GRANT OPTION"

    Assert-Success (Invoke-AsUser "cx_ai_reader" $envMap["CX_AI_READER_PASSWORD"] "SELECT COUNT(*) AS ai_samples FROM v_ai_price_sample;") "cx_ai_reader can query AI context view"
    Assert-Denied (Invoke-AsUser "cx_ai_reader" $envMap["CX_AI_READER_PASSWORD"] "SELECT COUNT(*) AS students FROM student_user;") "cx_ai_reader cannot read student_user"

    Assert-Success (Invoke-AsUser "cx_report_reader" $envMap["CX_REPORT_READER_PASSWORD"] "SELECT COUNT(*) AS course_condition_groups FROM v_course_price_stats;") "cx_report_reader can query report view"
    Assert-Denied (Invoke-AsUser "cx_report_reader" $envMap["CX_REPORT_READER_PASSWORD"] "UPDATE listing SET version=version WHERE listing_id=1;") "cx_report_reader cannot update business data"

    Assert-Denied (Invoke-AsUser "cx_backup" $envMap["CX_BACKUP_PASSWORD"] "DELETE FROM favorite WHERE 1=0;") "cx_backup cannot delete business data"
    $old = $env:MYSQL_PWD
    $tempDump = [System.IO.Path]::GetTempFileName()
    try {
        $env:MYSQL_PWD = $envMap["CX_BACKUP_PASSWORD"]
        $dumpOutput = & $mysqldump "--host=127.0.0.1" "--port=3306" "--user=cx_backup" "--default-character-set=utf8mb4" "--single-transaction" "--routines" "--triggers" "--events" "--no-tablespaces" "--set-gtid-purged=OFF" "--result-file=$tempDump" "bookcycle" 2>&1
        $dumpExit = $LASTEXITCODE
        $dumpLength = (Get-Item -LiteralPath $tempDump).Length
        Write-Output "--- cx_backup mysqldump --single-transaction --routines --triggers --events ---"
        if ($dumpOutput) { $dumpOutput | ForEach-Object { Write-Output ($_.ToString()) } }
        Write-Output "exit=$dumpExit bytes=$dumpLength"
        if ($dumpExit -ne 0 -or $dumpLength -le 0) { throw "cx_backup mysqldump failed" }
    }
    finally {
        if ($null -eq $old) { Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue } else { $env:MYSQL_PWD = $old }
        Remove-Item -LiteralPath $tempDump -Force -ErrorAction SilentlyContinue
    }

    $suffix = New-RandomHex 6
    $grantor = "cx_delegator_$suffix"
    $delegatee = "cx_delegatee_$suffix"
    $grantorPassword = New-RandomHex 18
    $delegateePassword = New-RandomHex 18
    try {
        $setup = @"
DROP USER IF EXISTS '$grantor'@'localhost';
DROP USER IF EXISTS '$delegatee'@'localhost';
CREATE USER '$grantor'@'localhost' IDENTIFIED BY '$grantorPassword';
CREATE USER '$delegatee'@'localhost' IDENTIFIED BY '$delegateePassword';
GRANT SELECT ON bookcycle.hot_keyword_cache TO '$grantor'@'localhost' WITH GRANT OPTION;
GRANT USAGE ON *.* TO '$delegatee'@'localhost';
"@
        Assert-Success (Invoke-Admin $setup) "create delegation demo accounts (temporary names)"
        Assert-Success (Invoke-Admin "SHOW GRANTS FOR '$grantor'@'localhost';") "GRANT WITH GRANT OPTION on non-sensitive cache"
        Assert-Success (Invoke-AsUser $grantor $grantorPassword "GRANT SELECT ON bookcycle.hot_keyword_cache TO '$delegatee'@'localhost';") "delegator grants privilege to delegatee"
        Assert-Success (Invoke-AsUser $delegatee $delegateePassword "SELECT COUNT(*) AS visible_hot_keywords FROM bookcycle.hot_keyword_cache;") "delegatee can query before REVOKE"
        Assert-Success (Invoke-Admin "REVOKE SELECT ON bookcycle.hot_keyword_cache FROM '$delegatee'@'localhost';") "administrator REVOKEs delegated privilege"
        Assert-Denied (Invoke-AsUser $delegatee $delegateePassword "SELECT COUNT(*) FROM bookcycle.hot_keyword_cache;") "delegatee is denied after REVOKE"
    }
    finally {
        Invoke-Admin "DROP USER IF EXISTS '$grantor'@'localhost'; DROP USER IF EXISTS '$delegatee'@'localhost';" | Out-Null
    }
    Write-Output "DAC demo passed: least privilege, GRANT OPTION, REVOKE and negative access checks."
}
catch {
    Write-Error $_
    exit 1
}
