"""Bounded, append-only catalog imports and read-only reporting for C."""
import csv
import json
from io import StringIO
from typing import Literal

from fastapi import APIRouter, UploadFile
from mysql.connector import IntegrityError, DataError
from pydantic import NaiveDatetime, ValidationError

from .auth import Admin, Auditor
from .catalog import Book, Category, Course, ID, Page, PageSize, create_record, paginate
from .db import DB
from .errors import fail

router = APIRouter(tags=["报表与管理"])
CATALOG = {
    "categories": ("category", "category_id", Category),
    "courses": ("course", "course_id", Course),
    "books": ("book", "book_id", Book),
}


def row_error(line, message):
    fail(422, "CSV_ROW_ERROR", message, line=line)


def import_rows(db, resource, text):
    table, pk, model = CATALOG[resource]
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    fields = list(model.model_fields)
    inserted = skipped = 0
    try:
        header = next(reader, [])
        if header not in (fields, [pk, *fields]):
            row_error(1, "表头应为 " + ",".join(fields) + "，首列可加 " + pk)
        for values in reader:
            if inserted + skipped >= 2000:
                row_error(reader.line_num, "单文件最多 2000 行")
            if len(values) != len(header):
                row_error(reader.line_num, "字段数与表头不一致")
            row = dict(zip(header, values))
            key = row.pop(pk, None)
            try:
                record = model.model_validate(row)
            except ValidationError as exc:
                fields_bad = [str(e["loc"][0]) for e in exc.errors() if e["loc"]]
                row_error(reader.line_num, "字段无效 " + ",".join(fields_bad))
            try:
                if key is None:
                    create_record(db, table, record)
                else:
                    # Idempotent import of the group's catalog CSVs. Never replace existing rows.
                    if not key.isascii() or not key.isdecimal() or not 1 <= len(key) <= 19 or int(key) == 0:
                        row_error(reader.line_num, "无效主键")
                    columns = ",".join(fields)
                    previous = db.one(f"SELECT {columns} FROM {table} WHERE {pk}=%s", (int(key),))
                    if previous is not None:
                        if previous != record.model_dump():
                            row_error(reader.line_num, "主键已存在，内容不一致")
                        skipped += 1
                        continue
                    marks = ",".join(["%s"] * len(header))
                    db.execute(f"INSERT INTO {table} ({pk},{columns}) VALUES ({marks})",
                               (int(key), *record.model_dump().values()))
            except (IntegrityError, DataError):
                row_error(reader.line_num, "重复记录、无效外键或字段超出范围")
            inserted += 1
    except csv.Error:
        row_error(reader.line_num, "CSV 格式错误")
    if not inserted + skipped:
        row_error(2, "没有数据行")
    return {"resource": resource, "inserted": inserted, "skipped": skipped}


@router.post("/admin/import/{resource}", summary="管理员上传 UTF-8 分类、课程或书目 CSV，失败整批回滚")
def import_csv(resource: Literal["categories", "courses", "books"], file: UploadFile, db: DB, admin: Admin):
    limit = 2 * 1024 * 1024
    raw = file.file.read(limit + 1)
    if len(raw) > limit:
        fail(413, "FILE_TOO_LARGE", "单个 CSV 最多 2 MiB")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        fail(422, "CSV_ENCODING", "请上传 UTF-8 文件")
    result = import_rows(db, resource, text)
    result["audit_id"] = db.insert("""INSERT INTO operation_audit(user_id,action,object_type,detail_json)
        VALUES(%s,'IMPORT_CSV',%s,JSON_OBJECT('inserted',%s,'skipped',%s))""",
        (admin["user_id"], resource.upper(), result["inserted"], result["skipped"]))
    return result


@router.get("/stats/course-prices", summary="从 v_course_price_stats 查询各课程、成色的成交价")
def course_prices(db: DB, course_id: ID | None = None, page: Page = 1, page_size: PageSize = 20):
    source = "v_course_price_stats" + (" WHERE course_id=%s" if course_id else "")
    return paginate(db, "*", source, (course_id,) if course_id else (), "course_id,condition_grade", page, page_size)


@router.get("/stats/cheapest", summary="每门课程价格最低的三条在售挂牌")
def cheapest(db: DB, page: Page = 1, page_size: PageSize = 20):
    # db/08 Q12. Apply pagination only after ranking within each course.
    source = """(SELECT course_code,course_name,listing_id,title,condition_grade,sale_price,
                ROW_NUMBER() OVER (PARTITION BY course_code ORDER BY sale_price,listing_id) AS price_rank
                FROM v_public_listing WHERE status='AVAILABLE') ranked WHERE price_rank<=3"""
    return paginate(db, "*", source, (), "course_code,price_rank", page, page_size)


@router.get("/stats/overview", summary="分类挂牌量、月度订单、复购买家数与热门关键词")
def overview(db: DB):
    return {
        "categories": db.all("""SELECT c.category_id,c.category_name,COUNT(l.listing_id) AS total,
              COALESCE(SUM(l.status='AVAILABLE'),0) AS available
              FROM category c LEFT JOIN book b USING(category_id) LEFT JOIN listing l USING(book_id)
              GROUP BY c.category_id,c.category_name ORDER BY total DESC,c.category_id"""),
        "months": db.all("""SELECT DATE_FORMAT(created_at,'%Y-%m') AS month,COUNT(*) AS total,
              SUM(status='COMPLETED') AS completed,
              SUM(IF(status='COMPLETED',amount,0)) AS turnover
              FROM trade_order GROUP BY month ORDER BY month DESC LIMIT 24"""),
        "repeat_buyers": db.one("""SELECT COUNT(*) AS n FROM (SELECT buyer_id FROM trade_order
              WHERE status='COMPLETED' GROUP BY buyer_id HAVING COUNT(*)>1) r""")["n"],
        "hot_keywords": db.all("SELECT keyword,hit_count FROM hot_keyword_cache ORDER BY hit_count DESC LIMIT 10"),
    }


def time_range(column, start, end, params):
    if start and end and end <= start:
        fail(422, "TIME_RANGE", "结束时间应晚于开始时间")
    sql = ""
    for op, value in ((">=", start), ("<", end)):
        if value:
            sql += f" AND {column}{op}%s"
            params.append(value)
    return sql


@router.get("/admin/audit", summary="管理员和审计员只读查询改价、导入审计")
def audit(user: Auditor, db: DB, listing_id: ID | None = None, page: Page = 1, page_size: PageSize = 20,
          start: NaiveDatetime | None = None, end: NaiveDatetime | None = None):
    source = "operation_audit WHERE action IN ('PRICE_CHANGE','IMPORT_CSV')"
    params = []
    if listing_id:
        source += " AND object_type='LISTING' AND object_id=%s"
        params.append(listing_id)
    source += time_range("created_at", start, end, params)
    return paginate(db, "audit_id,user_id,action,object_type,object_id,detail_json,created_at",
                    source, params, "audit_id DESC", page, page_size)


@router.get("/admin/events", summary="只读查询订单事件")
def events(user: Auditor, db: DB, order_id: ID | None = None, page: Page = 1, page_size: PageSize = 20,
           start: NaiveDatetime | None = None, end: NaiveDatetime | None = None):
    source = "order_event WHERE 1=1"
    params = []
    if order_id:
        source += " AND order_id=%s"
        params.append(order_id)
    source += time_range("event_time", start, end, params)
    return paginate(db, "*", source, params, "event_id DESC", page, page_size)


@router.get("/admin/acceptance", summary="验收中心只读清单，按应用账号可见范围统计")
def acceptance(user: Auditor, db: DB):
    return {
        "session": db.one("""SELECT CURRENT_USER() AS account,@@transaction_isolation AS isolation_level,
                              VERSION() AS mysql_version"""),
        "counts": db.one("""SELECT (SELECT COUNT(*) FROM student_user) AS students,
                            (SELECT COUNT(*) FROM listing) AS listings,(SELECT COUNT(*) FROM trade_order) AS orders,
                            (SELECT COUNT(*) FROM review) AS reviews,(SELECT COUNT(*) FROM order_event) AS events,
                            (SELECT COUNT(*) FROM operation_audit WHERE action='PRICE_CHANGE') AS price_changes"""),
        "views": db.all("""SELECT TABLE_NAME AS name,IS_UPDATABLE AS updatable FROM information_schema.views
                         WHERE table_schema=DATABASE() ORDER BY TABLE_NAME"""),
        "procedures": db.all("""SELECT ROUTINE_NAME AS name FROM information_schema.routines
                               WHERE routine_schema=DATABASE() ORDER BY ROUTINE_NAME"""),
        "triggers": db.all("""SELECT TRIGGER_NAME AS name,EVENT_OBJECT_TABLE AS table_name
                             FROM information_schema.triggers WHERE trigger_schema=DATABASE()
                             ORDER BY TRIGGER_NAME"""),
        "indexes": db.all("""SELECT TABLE_NAME AS table_name,INDEX_NAME AS name,INDEX_TYPE AS type,
                     NON_UNIQUE AS non_unique,GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX) AS fields
                     FROM information_schema.statistics WHERE table_schema=DATABASE()
                     GROUP BY TABLE_NAME,INDEX_NAME,INDEX_TYPE,NON_UNIQUE ORDER BY TABLE_NAME,INDEX_NAME"""),
        "backup_records": db.all("""SELECT backup_id,file_name,backup_mode,checksum_sha256,
                                           started_at,finished_at,status,operator_id,error_message
                                    FROM backup_record ORDER BY backup_id DESC LIMIT 10"""),
        "restore_checks": restore_checks(db),
    }


def restore_checks(db):
    rows = db.all("""SELECT audit_id,user_id,object_id AS backup_id,detail_json,created_at
                     FROM operation_audit WHERE action='RESTORE_DRILL'
                     ORDER BY audit_id DESC LIMIT 5""")
    for row in rows:
        detail = row.pop("detail_json")
        if isinstance(detail, str):
            try:
                detail = json.loads(detail)
            except json.JSONDecodeError:
                detail = {}
        row["detail"] = detail or {}
    return rows
