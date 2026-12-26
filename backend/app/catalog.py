"""Public catalog and administrator-only maintenance. All identifiers are internal constants."""
from typing import Annotated

from fastapi import APIRouter, Query
from pydantic import Field, StringConstraints

from .auth import Admin, Body, Name
from .db import DB
from .errors import require_row

router = APIRouter(tags=["书目与课程"])
Page = Annotated[int, Query(ge=1, le=100000)]
PageSize = Annotated[int, Query(ge=1, le=100)]
Keyword = Annotated[str, Query(max_length=100)]
ID = Annotated[int, Field(gt=0, le=9223372036854775807)]


class Category(Body):
    category_name: Name
    description: str | None = Field(None, max_length=255)
    sort_order: int = Field(0, ge=0, le=2147483647)


class Course(Body):
    course_code: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,20}$")
    course_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Book(Body):
    isbn: str = Field(pattern=r"^[0-9]{13}$")
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    author: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    category_id: ID
    course_id: ID


def paginate(db, columns, source, params, order, page, page_size):
    # columns, source and order are internal SQL fragments, never request values.
    total = db.one(f"SELECT COUNT(*) AS n FROM {source}", params)["n"]
    rows = db.all(f"SELECT {columns} FROM {source} ORDER BY {order} LIMIT %s OFFSET %s",
                  (*params, page_size, (page - 1) * page_size))
    return {"items": rows, "page": page, "page_size": page_size, "total": total}


def book_filters(q, course_id, category_id):
    sql, params = "", []
    if q:
        sql += " AND (LOCATE(%s,b.title)>0 OR LOCATE(%s,b.author)>0 OR b.isbn=%s OR LOCATE(%s,c.course_name)>0)"
        params.extend([q] * 4)
    if course_id is not None:
        sql += " AND b.course_id=%s"
        params.append(course_id)
    if category_id is not None:
        sql += " AND b.category_id=%s"
        params.append(category_id)
    return sql, params


@router.get("/categories", summary="分类选项")
def categories(db: DB):
    return db.all("SELECT category_id,category_name,description,sort_order FROM category ORDER BY sort_order,category_id")


@router.get("/courses", summary="课程选项")
def courses(db: DB, available_only: bool = False):
    where = """WHERE EXISTS (SELECT 1 FROM v_public_listing v
               WHERE v.course_code=c.course_code AND v.status='AVAILABLE')""" if available_only else ""
    return db.all(f"SELECT course_id,course_code,course_name FROM course c {where} ORDER BY course_id")


@router.get("/books", summary="搜索书名、作者、ISBN 或课程")
def books(db: DB, q: Keyword = "", course_id: ID | None = None, category_id: ID | None = None,
          page: Page = 1, page_size: PageSize = 20):
    where, args = book_filters(q, course_id, category_id)
    return paginate(db, "b.*,c.course_name,c.course_code,k.category_name",
                    "book b JOIN course c USING(course_id) JOIN category k USING(category_id) WHERE 1=1" + where,
                    args, "b.book_id DESC", page, page_size)


@router.get("/books/{book_id}", summary="书目详情")
def book_detail(book_id: ID, db: DB):
    return require_row(db.one("""SELECT b.*,c.course_name,c.course_code,k.category_name FROM book b
                    JOIN course c USING(course_id) JOIN category k USING(category_id)
                    WHERE b.book_id=%s""", (book_id,)), "书目")


def create_record(db, table, data):
    fields = data.model_dump()
    columns = ",".join(fields)
    placeholders = ",".join(["%s"] * len(fields))
    return db.insert(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", tuple(fields.values()))


def edit_record(db, table, pk, row_id, data):
    fields = data.model_dump()
    require_row(db.one(f"SELECT {pk} FROM {table} WHERE {pk}=%s FOR UPDATE", (row_id,)))
    assignments = ",".join(f"{column}=%s" for column in fields)
    db.execute(f"UPDATE {table} SET {assignments} WHERE {pk}=%s", (*fields.values(), row_id))
    return {pk: row_id}


@router.post("/categories", status_code=201, summary="管理员新增分类")
def new_category(data: Category, db: DB, admin: Admin):
    return {"category_id": create_record(db, "category", data)}


@router.put("/categories/{category_id}", summary="管理员更新分类")
def edit_category(category_id: ID, data: Category, db: DB, admin: Admin):
    return edit_record(db, "category", "category_id", category_id, data)


@router.post("/courses", status_code=201, summary="管理员新增课程")
def new_course(data: Course, db: DB, admin: Admin):
    return {"course_id": create_record(db, "course", data)}


@router.put("/courses/{course_id}", summary="管理员更新课程")
def edit_course(course_id: ID, data: Course, db: DB, admin: Admin):
    return edit_record(db, "course", "course_id", course_id, data)


@router.post("/books", status_code=201, summary="管理员新增书目")
def new_book(data: Book, db: DB, admin: Admin):
    return {"book_id": create_record(db, "book", data)}


@router.put("/books/{book_id}", summary="管理员更新书目")
def edit_book(book_id: ID, data: Book, db: DB, admin: Admin):
    return edit_record(db, "book", "book_id", book_id, data)
