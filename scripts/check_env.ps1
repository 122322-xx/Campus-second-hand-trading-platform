[CmdletBinding()]
param(
    [string]$LoginPath = "local",
    [string]$ServiceName = "MySQL80",
    [string]$ExpectedVersion = "8.0.35",
    [string]$DefaultBin = "C:\Program Files\MySQL\MySQL Server 8.0\bin"
)

$ErrorActionPreference = "Stop"
$script:Failures = 0
$script:Warnings = 0
$script:Passes = 0

function Write-Check {
    param(
        [Parameter(Mandatory = $true)][string]$Name,
        [Parameter(Mandatory = $true)][ValidateSet("PASS", "WARN", "FAIL")][string]$Status,
        [Parameter(Mandatory = $true)][string]$Detail
    )
    switch ($Status) {
        "PASS" { $script:Passes++ }
        "WARN" { $script:Warnings++ }
        "FAIL" { $script:Failures++ }
    }
    Write-Host ("[{0}] {1}: {2}" -f $Status, $Name, $Detail)
}

function Resolve-MySqlTool {
    param([Parameter(Mandatory = $true)][string]$Name)
    $command = Get-Command -Name "$Name.exe" -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($command) {
        return [pscustomobject]@{ Name = $Name; Path = $command.Path; OnPath = $true }
    }
    $fallback = Join-Path $DefaultBin "$Name.exe"
    if (Test-Path -LiteralPath $fallback -PathType Leaf) {
        return [pscustomobject]@{ Name = $Name; Path = $fallback; OnPath = $false }
    }
    return [pscustomobject]@{ Name = $Name; Path = $null; OnPath = $false }
}

function Invoke-MySqlScalar {
    param([Parameter(Mandatory = $true)][string]$Sql)
    $output = & $script:MySql.Path "--login-path=$LoginPath" "--default-character-set=utf8mb4" "-N" "-B" "-e" $Sql 2>&1
    $exitCode = $LASTEXITCODE
    $text = ($output | Out-String).Trim()
    if ($exitCode -ne 0) {
        throw "mysql command failed (exit $exitCode): $text"
    }
    return $text
}

Write-Host "BookCycle environment preflight"
Write-Host ("LoginPath={0}; ServiceName={1}; ExpectedVersion={2}" -f $LoginPath, $ServiceName, $ExpectedVersion)
Write-Host "No password is stored in this script; credentials come from the MySQL login path or interactive client prompt."
Write-Host ""

# 1. Resolve client tools.
$script:MySql = Resolve-MySqlTool -Name "mysql"
$mySqlDump = Resolve-MySqlTool -Name "mysqldump"
$mySqlImport = Resolve-MySqlTool -Name "mysqlimport"

foreach ($tool in @($script:MySql, $mySqlDump, $mySqlImport)) {
    if (-not $tool.Path) {
        Write-Check -Name ("{0} tool" -f $tool.Name) -Status "FAIL" -Detail "not found on PATH or at $DefaultBin\$($tool.Name).exe"
        continue
    }
    try {
        $versionOutput = (& $tool.Path --version 2>&1 | Out-String).Trim()
        $pathNote = if ($tool.OnPath) { "on PATH" } else { "found at default path; not on PATH" }
        Write-Check -Name ("{0} tool" -f $tool.Name) -Status "PASS" -Detail ("{0} ({1})" -f $versionOutput, $pathNote)
    }
    catch {
        Write-Check -Name ("{0} tool" -f $tool.Name) -Status "FAIL" -Detail ("cannot execute: {0}" -f $_.Exception.Message)
    }
}

if (-not $script:MySql.Path) {
    Write-Host ""
    Write-Host "Cannot perform server-side checks without mysql.exe. Summary: PASS=$script:Passes WARN=$script:Warnings FAIL=$script:Failures"
    exit 1
}

# 2. Service state.
try {
    $service = Get-Service -Name $ServiceName -ErrorAction Stop
    if ($service.Status -eq "Running") {
        Write-Check -Name "MySQL service" -Status "PASS" -Detail ("{0} is {1}" -f $service.Name, $service.Status)
    }
    else {
        Write-Check -Name "MySQL service" -Status "FAIL" -Detail ("{0} is {1}" -f $service.Name, $service.Status)
    }
}
catch {
    Write-Check -Name "MySQL service" -Status "FAIL" -Detail ("service '{0}' not found" -f $ServiceName)
}

# 3. Server connection and exact version.
$connected = $false
try {
    $version = Invoke-MySqlScalar -Sql "SELECT VERSION();"
    $connected = $true
    if ($version -eq $ExpectedVersion) {
        Write-Check -Name "MySQL version" -Status "PASS" -Detail ("{0} (expected {1})" -f $version, $ExpectedVersion)
    }
    else {
        Write-Check -Name "MySQL version" -Status "FAIL" -Detail ("{0} (expected {1})" -f $version, $ExpectedVersion)
    }
}
catch {
    Write-Check -Name "MySQL version" -Status "FAIL" -Detail ("cannot connect: {0}" -f $_.Exception.Message)
}

if (-not $connected) {
    Write-Host ""
    Write-Host "Server checks skipped because the connection failed. Summary: PASS=$script:Passes WARN=$script:Warnings FAIL=$script:Failures"
    exit 1
}

# 4. secure_file_priv.
$securePath = ""
try {
    $secureRaw = Invoke-MySqlScalar -Sql "SELECT IFNULL(@@secure_file_priv, '<NULL>');"
    $securePath = $secureRaw.Replace('\\', '\').Trim()
    if ($securePath -eq "" -or $securePath -eq "<NULL>") {
        Write-Check -Name "secure_file_priv" -Status "FAIL" -Detail "not configured (value is NULL or empty)"
    }
    elseif (Test-Path -LiteralPath $securePath -PathType Container) {
        Write-Check -Name "secure_file_priv" -Status "PASS" -Detail ("{0} (directory exists)" -f $securePath)
    }
    else {
        Write-Check -Name "secure_file_priv" -Status "FAIL" -Detail ("{0} (directory not accessible)" -f $securePath)
    }
}
catch {
    Write-Check -Name "secure_file_priv" -Status "FAIL" -Detail $_.Exception.Message
}

# 5. Server charset, collation and isolation level.
try {
    $metaText = Invoke-MySqlScalar -Sql "SELECT @@character_set_server, @@collation_server, @@transaction_isolation;"
    $meta = $metaText -split "`t"
    if ($meta.Count -ge 3) {
        $charset = $meta[0].Trim()
        $collation = $meta[1].Trim()
        $isolation = $meta[2].Trim()
        $charsetOk = ($charset -eq "utf8mb4" -and $collation -eq "utf8mb4_0900_ai_ci")
        Write-Check -Name "server charset/collation" -Status ($(if ($charsetOk) { "PASS" } else { "FAIL" })) -Detail ("{0} / {1}" -f $charset, $collation)
        if ($isolation -eq "REPEATABLE-READ") {
            Write-Check -Name "transaction_isolation" -Status "PASS" -Detail ("{0}" -f $isolation)
        }
        else {
            Write-Check -Name "transaction_isolation" -Status "WARN" -Detail ("{0}; project default baseline is REPEATABLE-READ" -f $isolation)
        }
    }
    else {
        Write-Check -Name "server charset/collation" -Status "FAIL" -Detail "unexpected query output: $metaText"
    }
}
catch {
    Write-Check -Name "server charset/collation" -Status "FAIL" -Detail $_.Exception.Message
}

# 6. bookcycle database existence and its default charset.
try {
    $dbCount = Invoke-MySqlScalar -Sql "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = 'bookcycle';"
    if ($dbCount -eq "1") {
        $dbMetaText = Invoke-MySqlScalar -Sql "SELECT DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = 'bookcycle';"
        $dbMeta = $dbMetaText -split "`t"
        if ($dbMeta.Count -ge 2 -and $dbMeta[0] -eq "utf8mb4" -and $dbMeta[1] -eq "utf8mb4_0900_ai_ci") {
            Write-Check -Name "bookcycle database" -Status "PASS" -Detail ("exists; default charset/collation = {0} / {1}" -f $dbMeta[0], $dbMeta[1])
        }
        else {
            Write-Check -Name "bookcycle database" -Status "FAIL" -Detail ("exists; unexpected default charset/collation: {0}" -f $dbMetaText)
        }
    }
    else {
        Write-Check -Name "bookcycle database" -Status "WARN" -Detail "not created yet (expected before the first schema build)"
    }
}
catch {
    Write-Check -Name "bookcycle database" -Status "FAIL" -Detail $_.Exception.Message
}

# 7. Temporary MEMORY table plus HASH index in one mysql session.
$hashDb = "bookcycle_hashcheck_$PID"
try {
    $hashDbSql = "CREATE DATABASE $hashDb CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
    $hashSetup = & $script:MySql.Path "--login-path=$LoginPath" "-e" $hashDbSql 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw ("cannot create scratch database for HASH probe: {0}" -f (($hashSetup | Out-String).Trim()))
    }
    $hashSql = @"
DROP TEMPORARY TABLE IF EXISTS _bookcycle_hash_probe;
CREATE TEMPORARY TABLE _bookcycle_hash_probe (
  cache_id BIGINT UNSIGNED NOT NULL PRIMARY KEY,
  keyword VARCHAR(64) NOT NULL,
  KEY ix_hash_probe USING HASH (keyword)
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4;
SHOW INDEX FROM _bookcycle_hash_probe;
"@
    $hashOutput = & $script:MySql.Path "--login-path=$LoginPath" "--default-character-set=utf8mb4" "-D" $hashDb "-N" "-B" "-e" $hashSql 2>&1
    $hashExit = $LASTEXITCODE
    $hashText = ($hashOutput | Out-String)
    $hashLine = ($hashText -split "`r?`n" | Where-Object { $_ -match "ix_hash_probe" } | Select-Object -First 1)
    if ($hashExit -eq 0 -and $hashLine -and $hashLine -match "`tHASH`t") {
        Write-Check -Name "MEMORY HASH index" -Status "PASS" -Detail "temporary MEMORY table created; SHOW INDEX reports ix_hash_probe as HASH"
    }
    else {
        Write-Check -Name "MEMORY HASH index" -Status "FAIL" -Detail ("SHOW INDEX did not report HASH; output: {0}" -f ($hashText.Trim() -replace "`r?`n", " | "))
    }
}
catch {
    Write-Check -Name "MEMORY HASH index" -Status "FAIL" -Detail $_.Exception.Message
}
finally {
    if ($script:MySql.Path) {
        & $script:MySql.Path "--login-path=$LoginPath" "-e" "DROP DATABASE IF EXISTS $hashDb;" 2>$null | Out-Null
    }
}

# 8. mysqldump export probe against a disposable scratch database.
$scratchDb = "bookcycle_envcheck_$PID"
$dumpFile = Join-Path ([System.IO.Path]::GetTempPath()) ("bookcycle_envcheck_$PID.sql")
try {
    $setupSql = "CREATE DATABASE $scratchDb CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci; " +
                "CREATE TABLE $scratchDb.env_probe (probe_id INT PRIMARY KEY, note VARCHAR(100) NOT NULL) ENGINE=InnoDB; " +
                "INSERT INTO $scratchDb.env_probe VALUES (1, 'BookCycle preflight row');"
    $setupOutput = & $script:MySql.Path "--login-path=$LoginPath" "--default-character-set=utf8mb4" "-e" $setupSql 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw ("cannot create scratch database: {0}" -f (($setupOutput | Out-String).Trim()))
    }
    if (Test-Path -LiteralPath $dumpFile) { Remove-Item -LiteralPath $dumpFile -Force }
    $dumpOutput = & $mySqlDump.Path "--login-path=$LoginPath" "--default-character-set=utf8mb4" "--no-tablespaces" "--skip-comments" "--single-transaction" "--result-file=$dumpFile" $scratchDb 2>&1
    $dumpExit = $LASTEXITCODE
    if ($dumpExit -ne 0) {
        throw ("mysqldump exited {0}: {1}" -f $dumpExit, (($dumpOutput | Out-String).Trim()))
    }
    if (-not (Test-Path -LiteralPath $dumpFile -PathType Leaf)) {
        throw "mysqldump did not create the expected file"
    }
    $dumpText = Get-Content -LiteralPath $dumpFile -Raw -Encoding UTF8
    $dumpSize = (Get-Item -LiteralPath $dumpFile).Length
    if ($dumpText -match "CREATE TABLE .*env_probe" -and $dumpText -match "BookCycle preflight row") {
        Write-Check -Name "mysqldump export" -Status "PASS" -Detail ("disposable database exported to a {0}-byte SQL file and content verified" -f $dumpSize)
    }
    else {
        Write-Check -Name "mysqldump export" -Status "FAIL" -Detail "dump file was created but expected table/data were not found"
    }
}
catch {
    Write-Check -Name "mysqldump export" -Status "FAIL" -Detail $_.Exception.Message
}
finally {
    if ($script:MySql.Path) {
        & $script:MySql.Path "--login-path=$LoginPath" "-e" "DROP DATABASE IF EXISTS $scratchDb;" 2>$null | Out-Null
    }
    if (Test-Path -LiteralPath $dumpFile) { Remove-Item -LiteralPath $dumpFile -Force -ErrorAction SilentlyContinue }
}

Write-Host ""
Write-Host ("Summary: PASS={0} WARN={1} FAIL={2}" -f $script:Passes, $script:Warnings, $script:Failures)
if ($script:Failures -gt 0) { exit 1 }
exit 0
