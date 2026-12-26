"""D: administrator-triggered backup/restore drill endpoints.

The web process never handles DB passwords or backup paths chosen by a browser.
It runs the repository PowerShell entry points with the server-local login path.
"""
from pathlib import Path
import json
import shutil
import subprocess
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .auth import Admin
from .config import backup_options
from .db import DB
from .errors import fail, require_row

router = APIRouter(tags=["备份与恢复"])
ROOT = Path(__file__).resolve().parents[2]


class BackupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["MYSQLDUMP", "SQL_EXPORT"] = "MYSQLDUMP"


class RestoreRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    backup_id: int | None = Field(default=None, ge=1)


def run_entry(script, args, timeout=240):
    shell = shutil.which("pwsh") or shutil.which("powershell")
    if not shell:
        fail(503, "BACKUP_UNAVAILABLE", "未找到 PowerShell，无法调用备份脚本")
    entry = ROOT / "scripts" / script
    if not entry.is_file():
        fail(503, "BACKUP_UNAVAILABLE", f"缺少备份入口 {script}")
    command = [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
               "-File", str(entry), *args]
    try:
        proc = subprocess.run(command, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        fail(504, "BACKUP_TIMEOUT", "备份或恢复演练超时")
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if proc.returncode != 0:
        message = (proc.stderr or proc.stdout or "").strip()
        fail(502, "BACKUP_FAILED", "备份或恢复脚本执行失败", detail=message[-500:])
    try:
        return json.loads(lines[-1])
    except (IndexError, json.JSONDecodeError):
        fail(502, "BACKUP_FAILED", "备份脚本未返回可解析的结果")


def common_args(admin):
    cfg = backup_options()
    return cfg, ["-LoginPath", cfg["login_path"], "-OperatorId", str(admin["user_id"])]


@router.post("/admin/backup", summary="管理员触发整库 mysqldump 或 listing 表级 SQL 导出")
def trigger_backup(data: BackupRequest, admin: Admin):
    cfg, args = common_args(admin)
    if data.mode == "MYSQLDUMP":
        return run_entry("backup_db.ps1", args + ["-OutputDir", cfg["backup_dir"]])
    if cfg["secure_dir"]:
        args += ["-SecureDir", cfg["secure_dir"]]
    return run_entry("backup_tables.ps1", args)


@router.post("/admin/backup/restore", summary="对最近一次成功备份或指定备份执行隔离恢复演练")
def restore_drill(data: RestoreRequest, admin: Admin, db: DB):
    cfg, args = common_args(admin)
    if data.backup_id is None:
        record = db.one("""SELECT backup_id,backup_mode,status FROM backup_record
                           WHERE status='SUCCESS' ORDER BY backup_id DESC LIMIT 1""")
        record = require_row(record, "可恢复的备份")
    else:
        record = db.one("SELECT backup_id,backup_mode,status FROM backup_record WHERE backup_id=%s",
                        (data.backup_id,))
        record = require_row(record, "备份记录")
    if record["status"] != "SUCCESS":
        fail(409, "BACKUP_NOT_READY", "只能恢复状态为 SUCCESS 的备份")
    args += ["-BackupId", str(record["backup_id"])]
    if record["backup_mode"] == "MYSQLDUMP":
        args += ["-BackupDir", cfg["backup_dir"]]
        return run_entry("restore_db.ps1", args)
    if record["backup_mode"] == "SQL_EXPORT":
        if cfg["secure_dir"]:
            args += ["-SecureDir", cfg["secure_dir"]]
        return run_entry("restore_tables.ps1", args)
    fail(409, "BACKUP_MODE_UNSUPPORTED", "该备份模式没有自动恢复演练入口")
