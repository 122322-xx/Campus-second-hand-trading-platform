#!/usr/bin/env python3
"""D-safe local backup/restore engine used by the PowerShell entry points.

Only stdlib is required. Secrets are never accepted as command-line arguments:
MySQL admin access uses a local login path and cx_backup credentials are supplied
through the environment by dac_demo.ps1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal

ROOT = Path(__file__).resolve().parents[1]
MYSQL_DEFAULT = Path(r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe")
IDENTIFIER = re.compile(r"^[A-Za-z0-9_]+$")
MYSQLDUMP_FILE = re.compile(r"^bookcycle_\d{8}_\d{6}_[0-9a-f]{6}\.sql$")
SQL_EXPORT_FILE = re.compile(r"^listing_\d{8}_\d{6}_[0-9a-f]{6}\.tsv$")

LISTING_COLUMNS = (
    "listing_id,book_id,seller_id,condition_grade,original_price,sale_price,"
    "campus,description,status,version,created_at,updated_at"
)
OUTFILE_CLAUSE = (
    "CHARACTER SET utf8mb4 FIELDS TERMINATED BY '\\t' "
    "OPTIONALLY ENCLOSED BY '\"' ESCAPED BY '\\\\' LINES TERMINATED BY '\\n'"
)

# Operation logs are allowed to grow while the application is running.
# The restore drill itself appends RESTORE_DRILL, and a user signing out
# appends LOGOUT.  They are ignored for the operation_audit semantic compare;
# business audit rows (for example PRICE_CHANGE) are still compared.
IGNORED_OPERATION_AUDIT_ACTIONS = ("LOGOUT", "RESTORE_DRILL")


def tool_path(name: str) -> str:
    override = os.environ.get(f"{name.upper()}_BIN")
    if override:
        return override
    mysql_override = os.environ.get("MYSQL_BIN")
    if mysql_override:
        sibling = Path(mysql_override).with_name(name + (".exe" if os.name == "nt" else ""))
        if sibling.is_file():
            return str(sibling)
    found = shutil.which(name) or shutil.which(name + ".exe")
    if found:
        return found
    candidate = MYSQL_DEFAULT.with_name(name + (".exe" if os.name == "nt" else ""))
    if candidate.is_file():
        return str(candidate)
    raise RuntimeError(f"未找到 MySQL 客户端工具：{name}")


def stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sql_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def checksum_map(raw: str) -> dict[str, str]:
    values = {}
    for line in raw.splitlines():
        if line.strip():
            table_key, value = line.rsplit("\t", 1)
            values[table_key.replace("`", "").strip()] = value
    return values


def json_semantic_rows(
    login_path: str, schema: str, table: str, columns: list[str],
    order_columns: list[str], where: str = "",
) -> list:
    """Return table rows as parsed JSON, so JSON number spellings compare equal.

    mysqldump writes a JSON DECIMAL such as 42.00 as 42.0.  The value is
    semantically identical but CHECKSUM TABLE hashes the stored bytes and
    reports a difference after restore.  JSON_ARRAY serializes every column as
    a single JSON line; parsing floats as Decimal preserves numeric meaning.
    """
    column_sql = ",".join(
        f"`{safe_identifier(column, 'column')}`" for column in columns
    )
    order_sql = ",".join(
        f"`{safe_identifier(column, 'column')}`" for column in (order_columns or columns[:1])
    )
    query = (
        f"SELECT JSON_ARRAY({column_sql}) FROM `{schema}`.`{table}` "
        f"{where} ORDER BY {order_sql};"
    )
    raw = run_sql(login_path, query)
    return [
        json.loads(line, parse_float=Decimal)
        for line in raw.splitlines()
        if line.strip()
    ]


def run_sql(login_path: str, sql: str, database: str | None = None) -> str:
    command = [
        tool_path("mysql"), f"--login-path={login_path}",
        "--default-character-set=utf8mb4", "--batch", "--skip-column-names", "--raw",
    ]
    if database:
        command.append(database)
    proc = subprocess.run(
        command, input=sql.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout).decode("utf-8", errors="replace").strip()
        raise RuntimeError(message or f"mysql exited with {proc.returncode}")
    return proc.stdout.decode("utf-8", errors="replace").strip()


def safe_identifier(value: str, label: str) -> str:
    if not value or not IDENTIFIER.fullmatch(value) or len(value) > 64:
        raise RuntimeError(f"{label} 含非法字符")
    return value


def insert_running(login_path: str, file_name: str, mode: str, operator_id: int) -> int:
    sql = (
        "INSERT INTO bookcycle.backup_record(file_name,backup_mode,status,operator_id) "
        f"VALUES('{sql_escape(file_name)}','{mode}','RUNNING',{int(operator_id)});"
        "SELECT LAST_INSERT_ID();"
    )
    output = run_sql(login_path, sql)
    lines = [line for line in output.splitlines() if line.strip()]
    if not lines:
        raise RuntimeError("未能取得 backup_record 编号")
    return int(lines[-1])


def mark_success(login_path: str, backup_id: int, checksum: str) -> None:
    run_sql(
        login_path,
        "UPDATE bookcycle.backup_record SET status='SUCCESS',"
        f"checksum_sha256='{checksum}',finished_at=NOW(),error_message=NULL "
        f"WHERE backup_id={int(backup_id)};",
    )


def mark_failed(login_path: str, backup_id: int, message: str) -> None:
    clean = " ".join(message.splitlines())[:480]
    try:
        run_sql(
            login_path,
            "UPDATE bookcycle.backup_record SET status='FAILED',finished_at=NOW(),"
            f"error_message='{sql_escape(clean)}' WHERE backup_id={int(backup_id)};",
        )
    except Exception:
        pass


def read_record(login_path: str, backup_id: int) -> dict:
    raw = run_sql(
        login_path,
        "SELECT JSON_OBJECT('backup_id',backup_id,'file_name',file_name,"
        "'backup_mode',backup_mode,'checksum_sha256',checksum_sha256,'status',status,"
        "'operator_id',operator_id,'started_at',DATE_FORMAT(started_at,'%Y-%m-%d %H:%i:%s'),"
        "'finished_at',DATE_FORMAT(finished_at,'%Y-%m-%d %H:%i:%s'),"
        "'error_message',error_message) "
        f"FROM bookcycle.backup_record WHERE backup_id={int(backup_id)};",
    )
    if not raw:
        raise RuntimeError(f"backup_record #{backup_id} 不存在")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("backup_record 返回内容不是有效 JSON") from exc
    if data.get("backup_id") is None:
        raise RuntimeError("backup_record 返回字段不完整")
    data["backup_id"] = int(data["backup_id"])
    data["operator_id"] = int(data["operator_id"]) if data.get("operator_id") is not None else None
    return data


def secure_dir(login_path: str, provided: str | None) -> Path:
    raw = (provided or os.environ.get("MYSQL_SECURE_FILE_PRIV") or "").strip()
    if not raw:
        raw = run_sql(login_path, "SELECT @@secure_file_priv;").strip()
    if raw.upper() == "NULL" or not raw:
        raise RuntimeError("@@secure_file_priv 为空，SQL 语句导出不可用")
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise RuntimeError("@@secure_file_priv 目录不存在")
    return path


def backup_dir(provided: str | None) -> Path:
    path = Path(provided).expanduser().resolve() if provided else (ROOT / "backups").resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def add_audit(login_path: str, operator_id: int, backup_id: int, detail: dict) -> int:
    payload = sql_escape(json.dumps(detail, ensure_ascii=False))
    output = run_sql(
        login_path,
        "INSERT INTO bookcycle.operation_audit(user_id,action,object_type,object_id,detail_json) "
        f"VALUES({int(operator_id)},'RESTORE_DRILL','BACKUP',{int(backup_id)},CAST('{payload}' AS JSON));"
        "SELECT LAST_INSERT_ID();",
    )
    lines = [line for line in output.splitlines() if line.strip()]
    if not lines:
        raise RuntimeError("未能写入恢复演练审计")
    return int(lines[-1])


def backup_db(args) -> dict:
    database = safe_identifier(args.database, "database")
    target_dir = backup_dir(args.output_dir)
    file_name = f"bookcycle_{stamp()}_{secrets.token_hex(3)}.sql"
    target = target_dir / file_name
    backup_id = insert_running(args.login_path, file_name, "MYSQLDUMP", args.operator_id)
    started = time.monotonic()
    try:
        command = [
            tool_path("mysqldump"), f"--login-path={args.login_path}",
            "--default-character-set=utf8mb4", "--single-transaction", "--routines",
            "--triggers", "--events", "--no-tablespaces", "--set-gtid-purged=OFF",
            "--hex-blob", f"--result-file={target}", database,
        ]
        proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            message = (proc.stderr or proc.stdout).decode("utf-8", errors="replace").strip()
            raise RuntimeError(message or f"mysqldump exited with {proc.returncode}")
        if not target.is_file() or target.stat().st_size == 0:
            raise RuntimeError("mysqldump 未生成非空备份文件")
        checksum = sha256(target)
        mark_success(args.login_path, backup_id, checksum)
        record = read_record(args.login_path, backup_id)
        record["size_bytes"] = target.stat().st_size
        record["duration_ms"] = int((time.monotonic() - started) * 1000)
        return record
    except Exception as exc:
        if target.exists():
            try:
                target.unlink()
            except OSError:
                pass
        mark_failed(args.login_path, backup_id, str(exc))
        raise


def backup_tables(args) -> dict:
    server_dir = secure_dir(args.login_path, args.secure_dir)
    export_dir = server_dir / "bookcycle_backup"
    export_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"listing_{stamp()}_{secrets.token_hex(3)}.tsv"
    local_path = export_dir / file_name
    server_path = local_path.resolve().as_posix()
    if "'" in server_path:
        raise RuntimeError("安全导出目录路径包含单引号，无法安全生成 SQL")
    backup_id = insert_running(args.login_path, file_name, "SQL_EXPORT", args.operator_id)
    started = time.monotonic()
    try:
        sql = (
            f"SELECT {LISTING_COLUMNS} FROM bookcycle.listing INTO OUTFILE "
            f"'{sql_escape(server_path)}' {OUTFILE_CLAUSE};"
        )
        run_sql(args.login_path, sql)
        if not local_path.is_file() or local_path.stat().st_size == 0:
            raise RuntimeError("SELECT ... INTO OUTFILE 未生成非空文件")
        checksum = sha256(local_path)
        source_rows = int(run_sql(args.login_path, "SELECT COUNT(*) FROM bookcycle.listing;"))
        mark_success(args.login_path, backup_id, checksum)
        record = read_record(args.login_path, backup_id)
        record.update({
            "size_bytes": local_path.stat().st_size,
            "source_rows": source_rows,
            "duration_ms": int((time.monotonic() - started) * 1000),
        })
        return record
    except Exception as exc:
        mark_failed(args.login_path, backup_id, str(exc))
        raise


def require_success_record(login_path: str, backup_id: int, mode: str) -> dict:
    record = read_record(login_path, backup_id)
    if record["backup_mode"] != mode or record["status"] != "SUCCESS":
        raise RuntimeError("只能恢复状态为 SUCCESS 的对应模式备份")
    if not record["checksum_sha256"]:
        raise RuntimeError("备份记录缺少 SHA-256，无法核对")
    return record


def restore_db(args) -> dict:
    started = time.monotonic()
    record = require_success_record(args.login_path, args.backup_id, "MYSQLDUMP")
    file_name = record["file_name"]
    if not MYSQLDUMP_FILE.fullmatch(file_name):
        raise RuntimeError("备份文件名不符合受控命名")
    source_file = backup_dir(args.backup_dir) / file_name
    if not source_file.is_file():
        raise RuntimeError("备份文件不存在")
    if sha256(source_file) != record["checksum_sha256"]:
        raise RuntimeError("备份文件 SHA-256 与 backup_record 不一致")

    temp_db = f"bookcycle_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(2)}"
    safe_identifier(temp_db, "restore database")
    created = False
    try:
        run_sql(args.login_path, f"CREATE DATABASE `{temp_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;")
        created = True
        restore_cmd = [
            tool_path("mysql"), f"--login-path={args.login_path}",
            "--default-character-set=utf8mb4", temp_db,
        ]
        with source_file.open("rb") as dump:
            proc = subprocess.run(restore_cmd, stdin=dump, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            message = (proc.stderr or proc.stdout).decode("utf-8", errors="replace").strip()
            raise RuntimeError("恢复 dump 失败：" + (message or str(proc.returncode)))

        def objects(schema: str):
            raw = run_sql(
                args.login_path,
                f"SELECT TABLE_NAME,TABLE_TYPE FROM information_schema.TABLES WHERE TABLE_SCHEMA='{schema}';",
            )
            tables = {}
            for line in raw.splitlines():
                if not line.strip():
                    continue
                name, kind = line.split("\t")
                tables[name] = kind
            return tables

        source_objects = objects("bookcycle")
        restored_objects = objects(temp_db)
        if set(source_objects) != set(restored_objects):
            raise RuntimeError("恢复后表/视图对象集合不一致")
        source_tables = sorted(name for name, kind in source_objects.items() if kind == "BASE TABLE")
        restored_tables = sorted(name for name, kind in restored_objects.items() if kind == "BASE TABLE")
        if source_tables != restored_tables:
            raise RuntimeError("恢复后基础表集合不一致")

        # backup_record is the self-referential run log: the dump is taken while
        # its own row is RUNNING, then that row becomes SUCCESS after the dump.
        # Compare every business/storage table's rows and checksum, and document
        # this one operational log exclusion instead of pretending it is static.
        excluded_operational_tables = {"backup_record"}
        compared_tables = [name for name in source_tables if name not in excluded_operational_tables]

        # Discover JSON columns and primary-key columns from the source schema.
        # JSON columns must be compared semantically: mysqldump normalizes
        # decimal spellings inside JSON (42.00 -> 42.0), which changes
        # CHECKSUM TABLE even though the JSON value is unchanged.
        column_meta = run_sql(
            args.login_path,
            "SELECT TABLE_NAME,COLUMN_NAME,DATA_TYPE,COLUMN_KEY "
            "FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA='bookcycle' ORDER BY TABLE_NAME,ORDINAL_POSITION;",
        )
        columns_by_table: dict[str, list[str]] = {}
        json_columns_by_table: dict[str, list[str]] = {}
        pk_by_table: dict[str, list[str]] = {}
        for meta_line in column_meta.splitlines():
            parts = meta_line.split("\t")
            if len(parts) != 4:
                continue
            table_name, column_name, data_type, column_key = parts
            columns_by_table.setdefault(table_name, []).append(column_name)
            if data_type.lower() == "json":
                json_columns_by_table.setdefault(table_name, []).append(column_name)
            if column_key == "PRI":
                pk_by_table.setdefault(table_name, []).append(column_name)

        rows = {}
        checksums = []
        json_semantic_tables = []
        for table in compared_tables:
            safe_identifier(table, "table")
            source_count = int(run_sql(args.login_path, f"SELECT COUNT(*) FROM `bookcycle`.`{table}`;"))
            restored_count = int(run_sql(args.login_path, f"SELECT COUNT(*) FROM `{temp_db}`.`{table}`;"))
            semantic_where = ""
            if table == "operation_audit":
                ignored = ",".join(
                    f"'{action}'" for action in IGNORED_OPERATION_AUDIT_ACTIONS
                )
                # Operational log rows may grow between backup and restore
                # (the restore itself appends RESTORE_DRILL). Compare business
                # audit rows only; keep the table included in the drill.
                semantic_where = f"WHERE action NOT IN ({ignored})"
                source_count = int(run_sql(
                    args.login_path,
                    f"SELECT COUNT(*) FROM `bookcycle`.`operation_audit` {semantic_where};",
                ))
                restored_count = int(run_sql(
                    args.login_path,
                    f"SELECT COUNT(*) FROM `{temp_db}`.`operation_audit` {semantic_where};",
                ))
            if source_count != restored_count:
                raise RuntimeError(f"表 {table} 恢复行数不一致：{source_count} != {restored_count}")
            if table in json_columns_by_table:
                order_columns = pk_by_table.get(table) or columns_by_table[table][:1]
                source_rows = json_semantic_rows(
                    args.login_path, "bookcycle", table,
                    columns_by_table[table], order_columns, semantic_where,
                )
                restored_rows = json_semantic_rows(
                    args.login_path, temp_db, table,
                    columns_by_table[table], order_columns, semantic_where,
                )
                if source_rows != restored_rows:
                    raise RuntimeError(f"表 {table} JSON 语义比较不一致")
                rows[table] = source_count
                json_semantic_tables.append(table)
                continue
            raw_checksums = run_sql(
                args.login_path,
                f"CHECKSUM TABLE `bookcycle`.`{table}`,`{temp_db}`.`{table}`;",
            )
            values = checksum_map(raw_checksums)
            source_sum = values.get(f"bookcycle.{table}")
            restored_sum = values.get(f"{temp_db}.{table}")
            if source_sum is None or restored_sum is None or source_sum != restored_sum:
                raise RuntimeError(f"表 {table} CHECKSUM TABLE 不一致")
            rows[table] = source_count
            checksums.append({"table": table, "source": source_sum, "restored": restored_sum})

        def object_count(schema: str, sql: str) -> int:
            return int(run_sql(args.login_path, sql.format(schema=schema)))

        counts = {}
        for label, template in {
            "views": "SELECT COUNT(*) FROM information_schema.VIEWS WHERE TABLE_SCHEMA='{schema}';",
            "procedures": "SELECT COUNT(*) FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA='{schema}';",
            "triggers": "SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA='{schema}';",
        }.items():
            source_count = object_count("bookcycle", template)
            restored_count = object_count(temp_db, template)
            if source_count != restored_count:
                raise RuntimeError(f"恢复后 {label} 数量不一致：{source_count} != {restored_count}")
            counts[label] = source_count

        total_rows = sum(rows.values())
        detail = {
            "backup_file": file_name,
            "backup_mode": "MYSQLDUMP",
            "restore_database": temp_db,
            "tables_compared": len(compared_tables),
            "rows_compared": total_rows,
            "row_counts_match": True,
            "checksums_match": True,
            "objects_match": True,
            "excluded_operational_tables": sorted(excluded_operational_tables),
            "json_semantic_tables": sorted(json_semantic_tables),
            "ignored_operation_audit_actions": sorted(IGNORED_OPERATION_AUDIT_ACTIONS),
            "views_compared": counts["views"],
            "routines_compared": counts["procedures"],
            "triggers_compared": counts["triggers"],
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
        audit_id = add_audit(args.login_path, args.operator_id, args.backup_id, detail)
        return {"ok": True, "audit_id": audit_id, **detail, "row_counts": rows}
    finally:
        if created:
            try:
                run_sql(args.login_path, f"DROP DATABASE IF EXISTS `{temp_db}`;")
            except Exception:
                pass


def restore_shadow(args) -> dict:
    started = time.monotonic()
    record = require_success_record(args.login_path, args.backup_id, "SQL_EXPORT")
    file_name = record["file_name"]
    if not SQL_EXPORT_FILE.fullmatch(file_name):
        raise RuntimeError("SQL 导出文件名不符合受控命名")
    server_dir = secure_dir(args.login_path, args.secure_dir)
    source_file = server_dir / "bookcycle_backup" / file_name
    if not source_file.is_file():
        raise RuntimeError("SQL 导出文件不存在")
    if sha256(source_file) != record["checksum_sha256"]:
        raise RuntimeError("SQL 导出文件 SHA-256 与 backup_record 不一致")
    server_path = source_file.resolve().as_posix()
    if "'" in server_path:
        raise RuntimeError("导出文件路径包含单引号")

    shadow = "listing_shadow_verify"
    try:
        sql = (
            f"DROP TABLE IF EXISTS bookcycle.`{shadow}`;"
            f"CREATE TABLE bookcycle.`{shadow}` LIKE bookcycle.listing;"
            f"LOAD DATA INFILE '{sql_escape(server_path)}' REPLACE INTO TABLE bookcycle.`{shadow}` "
            f"{OUTFILE_CLAUSE} ({LISTING_COLUMNS});"
        )
        run_sql(args.login_path, sql)
        source_count = int(run_sql(args.login_path, "SELECT COUNT(*) FROM bookcycle.listing;"))
        shadow_count = int(run_sql(args.login_path, f"SELECT COUNT(*) FROM bookcycle.`{shadow}`;"))
        if source_count != shadow_count:
            raise RuntimeError(f"影子表行数不一致：{source_count} != {shadow_count}")
        raw_checksums = run_sql(
            args.login_path,
            f"CHECKSUM TABLE bookcycle.listing,bookcycle.`{shadow}`;",
        )
        values = checksum_map(raw_checksums)
        source_sum, shadow_sum = values.get("bookcycle.listing"), values.get(f"bookcycle.{shadow}")
        if source_sum is None or shadow_sum is None or source_sum != shadow_sum:
            raise RuntimeError("影子表 CHECKSUM TABLE 不一致")
        detail = {
            "backup_file": file_name,
            "backup_mode": "SQL_EXPORT",
            "table_name": "listing",
            "shadow_table": shadow,
            "tables_compared": 1,
            "rows_compared": source_count,
            "row_counts_match": True,
            "checksums_match": True,
            "source_checksum": source_sum,
            "shadow_checksum": shadow_sum,
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
        audit_id = add_audit(args.login_path, args.operator_id, args.backup_id, detail)
        return {"ok": True, "audit_id": audit_id, **detail}
    finally:
        try:
            run_sql(args.login_path, f"DROP TABLE IF EXISTS bookcycle.`{shadow}`;")
        except Exception:
            pass


def drill_delete(args) -> dict:
    """Real deletion + re-restore drill inside an isolated temporary copy."""
    started = time.monotonic()
    record = require_success_record(args.login_path, args.backup_id, "MYSQLDUMP")
    file_name = record["file_name"]
    if not MYSQLDUMP_FILE.fullmatch(file_name):
        raise RuntimeError("备份文件名不符合受控命名")
    source_file = backup_dir(args.backup_dir) / file_name
    if not source_file.is_file() or sha256(source_file) != record["checksum_sha256"]:
        raise RuntimeError("备份文件不存在或 SHA-256 不匹配")
    temp_db = f"bookcycle_drill_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(2)}"
    safe_identifier(temp_db, "drill database")
    created = False

    def restore_copy():
        nonlocal created
        run_sql(args.login_path, f"CREATE DATABASE `{temp_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;")
        created = True
        cmd = [tool_path("mysql"), f"--login-path={args.login_path}", "--default-character-set=utf8mb4", temp_db]
        with source_file.open("rb") as dump:
            proc = subprocess.run(cmd, stdin=dump, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if proc.returncode != 0:
            message = (proc.stderr or proc.stdout).decode("utf-8", errors="replace").strip()
            raise RuntimeError("隔离库恢复失败：" + (message or str(proc.returncode)))

    def review_state(schema):
        count = int(run_sql(args.login_path, f"SELECT COUNT(*) FROM `{schema}`.`review`;"))
        raw = run_sql(args.login_path, f"CHECKSUM TABLE `{schema}`.`review`;")
        return count, checksum_map(raw).get(f"{schema}.review")

    try:
        restore_copy()
        live_rows, live_checksum = review_state("bookcycle")
        before_rows, before_checksum = review_state(temp_db)
        if (before_rows, before_checksum) != (live_rows, live_checksum):
            raise RuntimeError("首次隔离恢复的 review 与源库不一致")
        run_sql(args.login_path, "DELETE FROM review ORDER BY review_id DESC LIMIT 3;", database=temp_db)
        deleted_rows, deleted_checksum = review_state(temp_db)
        if deleted_rows != before_rows - 3 or deleted_checksum == before_checksum:
            raise RuntimeError("隔离库真实删除 3 条 review 未生效")
        run_sql(args.login_path, f"DROP DATABASE `{temp_db}`;")
        created = False
        restore_copy()
        restored_rows, restored_checksum = review_state(temp_db)
        if (restored_rows, restored_checksum) != (live_rows, live_checksum):
            raise RuntimeError("删除后再次恢复仍未回到源库行数/校验和")
        detail = {
            "backup_file": file_name, "backup_mode": "MYSQLDUMP",
            "drill_type": "DELETE_AND_RESTORE", "restore_database": temp_db,
            "deleted_table": "review", "deleted_rows": 3,
            "rows_before_delete": before_rows, "rows_after_delete": deleted_rows,
            "rows_after_restore": restored_rows,
            "source_checksum": live_checksum, "checksum_after_delete": deleted_checksum,
            "checksum_after_restore": restored_checksum,
            "tables_compared": 1, "rows_compared": restored_rows,
            "row_counts_match": True, "checksums_match": True,
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
        audit_id = add_audit(args.login_path, args.operator_id, args.backup_id, detail)
        return {"ok": True, "audit_id": audit_id, **detail}
    finally:
        if created:
            try:
                run_sql(args.login_path, f"DROP DATABASE IF EXISTS `{temp_db}`;")
            except Exception:
                pass


def mysqlimport_demo(args) -> dict:
    """Exercise MySQL's mysqlimport client into an isolated copy of course."""
    started = time.monotonic()
    server_dir = secure_dir(args.login_path, None)
    import_dir = server_dir / "bookcycle_backup" / f"mysqlimport_{stamp()}_{secrets.token_hex(2)}"
    import_dir.mkdir(parents=True, exist_ok=False)
    local_file = import_dir / "course.tsv"
    server_path = local_file.resolve().as_posix()
    temp_db = f"bookcycle_mysqlimport_{stamp()}_{secrets.token_hex(2)}"
    safe_identifier(temp_db, "mysqlimport database")
    original_local_infile = run_sql(args.login_path, "SELECT @@GLOBAL.local_infile;").strip()
    created = False
    result = None
    restored_local_infile = None
    try:
        run_sql(
            args.login_path,
            f"CREATE DATABASE `{temp_db}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;"
            f"CREATE TABLE `{temp_db}`.`course` LIKE bookcycle.`course`;",
        )
        created = True
        run_sql(
            args.login_path,
            "SELECT course_id,course_code,course_name,created_at FROM bookcycle.course "
            f"INTO OUTFILE '{sql_escape(server_path)}' {OUTFILE_CLAUSE};",
        )
        run_sql(args.login_path, "SET GLOBAL local_infile=1;")
        command = [
            tool_path("mysqlimport"), f"--login-path={args.login_path}",
            "--local", "--replace", "--default-character-set=utf8mb4",
            "--fields-terminated-by=\\t", "--fields-enclosed-by=\"",
            "--fields-escaped-by=\\", "--lines-terminated-by=\\n",
            temp_db, str(local_file),
        ]
        proc = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        output = (proc.stdout or proc.stderr).decode("utf-8", errors="replace").strip()
        if proc.returncode != 0:
            raise RuntimeError("mysqlimport 失败：" + (output or str(proc.returncode)))
        source_rows = int(run_sql(args.login_path, "SELECT COUNT(*) FROM bookcycle.course;"))
        imported_rows = int(run_sql(args.login_path, f"SELECT COUNT(*) FROM `{temp_db}`.`course`;"))
        if source_rows != imported_rows:
            raise RuntimeError(f"mysqlimport 行数不一致：{source_rows} != {imported_rows}")
        values = checksum_map(run_sql(
            args.login_path, f"CHECKSUM TABLE bookcycle.course,`{temp_db}`.course;",
        ))
        source_sum, imported_sum = values.get("bookcycle.course"), values.get(f"{temp_db}.course")
        if source_sum is None or source_sum != imported_sum:
            raise RuntimeError("mysqlimport 导入后 CHECKSUM TABLE 不一致")
        result = {
            "ok": True, "tool": "mysqlimport", "source_table": "course",
            "target_database": temp_db, "rows_before_import": 0,
            "rows_after_import": imported_rows, "corresponding_source_rows": source_rows,
            "checksum_source": source_sum, "checksum_imported": imported_sum,
            "checksums_match": True, "local_infile_original": original_local_infile,
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
    finally:
        try:
            run_sql(args.login_path, f"SET GLOBAL local_infile={int(original_local_infile)};")
            restored_local_infile = run_sql(args.login_path, "SELECT @@GLOBAL.local_infile;").strip()
        except Exception as exc:
            restored_local_infile = f"ERROR: {exc}"
        if created:
            try:
                run_sql(args.login_path, f"DROP DATABASE IF EXISTS `{temp_db}`;")
            except Exception:
                pass
        shutil.rmtree(import_dir, ignore_errors=True)
    if restored_local_infile != original_local_infile:
        raise RuntimeError(f"local_infile 未恢复：原值 {original_local_infile}，当前 {restored_local_infile}")
    result["local_infile_restored"] = restored_local_infile
    return result


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("backup-db", "backup-tables"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--login-path", required=True)
        cmd.add_argument("--operator-id", type=int, default=1)
        if name == "backup-db":
            cmd.add_argument("--database", default="bookcycle")
            cmd.add_argument("--output-dir")
        else:
            cmd.add_argument("--secure-dir")
    for name in ("restore-db", "restore-shadow"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--login-path", required=True)
        cmd.add_argument("--operator-id", type=int, default=1)
        cmd.add_argument("--backup-id", type=int, required=True)
        if name == "restore-db":
            cmd.add_argument("--backup-dir")
        else:
            cmd.add_argument("--secure-dir")
    cmd = sub.add_parser("drill-delete")
    cmd.add_argument("--login-path", required=True)
    cmd.add_argument("--operator-id", type=int, default=1)
    cmd.add_argument("--backup-id", type=int, required=True)
    cmd.add_argument("--backup-dir")
    cmd = sub.add_parser("mysqlimport-demo")
    cmd.add_argument("--login-path", required=True)
    return p


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    args = parser().parse_args(argv)
    handlers = {
        "backup-db": backup_db,
        "backup-tables": backup_tables,
        "restore-db": restore_db,
        "restore-shadow": restore_shadow,
        "drill-delete": drill_delete,
        "mysqlimport-demo": mysqlimport_demo,
    }
    try:
        result = handlers[args.command](args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr, flush=True)
        return 1
    print(json.dumps(result, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
