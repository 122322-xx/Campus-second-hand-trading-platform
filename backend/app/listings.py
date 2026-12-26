from decimal import Decimal
from hashlib import blake2b
from typing import Annotated, Literal

from fastapi import APIRouter
from pydantic import Field, HttpUrl, model_validator

from .auth import Body, Name, Student
from .catalog import ID, Keyword, Page, PageSize, book_filters, paginate
from .db import DB
from .errors import fail, require_row

router = APIRouter(tags=["挂牌与收藏"])
Grade = Literal["NEW", "LIKE_NEW", "GOOD", "FAIR", "POOR"]
Money = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
Photos = Annotated[list[Annotated[HttpUrl, Field(max_length=500)]], Field(max_length=8)]


class NewListing(Body):
    book_id: ID
    condition_grade: Grade
    original_price: Money
    sale_price: Money
    campus: Name
    description: str | None = Field(None, max_length=2000)
    photos: Photos = Field(default_factory=list)

    @model_validator(mode="after")
    def check_price(self):
        if self.sale_price > self.original_price:
            raise ValueError("售价不能超过原价")
        return self


class EditListing(Body):
    version: int = Field(ge=0, le=4294967295)
    sale_price: Money | None = None
    description: str | None = Field(None, max_length=2000)
    photos: Photos | None = None
    status: Literal["AVAILABLE", "OFFLINE"] | None = None

    @model_validator(mode="after")
    def check_action(self):
        changes = self.model_dump(exclude_none=True, exclude={"version"})
        if not changes or ("status" in changes and len(changes) > 1):
            raise ValueError("上下架需单独提交")
        return self


def add_photos(db, listing_id, photos):
    for position, url in enumerate(photos):
        db.execute("INSERT INTO listing_photo(listing_id,photo_url,sort_order) VALUES(%s,%s,%s)",
                   (listing_id, str(url), position))


PUBLIC = """v_public_listing v JOIN listing l ON v.listing_id=l.listing_id
            JOIN book b ON b.book_id=l.book_id JOIN course c ON c.course_id=b.course_id"""
COLUMNS = """v.*, l.version,l.book_id,b.course_id,b.category_id,
    (SELECT photo_url FROM listing_photo p WHERE p.listing_id=l.listing_id
     ORDER BY sort_order,photo_id LIMIT 1) AS cover_url"""


@router.get("/listings", summary="在售挂牌，按关键词、课程、分类、校区、成色、价格筛选")
def search(db: DB, q: Keyword = "", course_id: ID | None = None, category_id: ID | None = None,
           campus: Name | None = None, condition_grade: Grade | None = None,
           min_price: Money | None = None, max_price: Money | None = None,
           sort: Literal["latest", "price_asc", "price_desc"] = "latest",
           page: Page = 1, page_size: PageSize = 20):
    if min_price and max_price and min_price > max_price:
        fail(422, "PRICE_RANGE", "价格下限不能高于上限")
    q = q.strip()
    sql, args = book_filters(q, course_id, category_id)
    for expr, value in (("v.campus=%s", campus), ("v.condition_grade=%s", condition_grade),
                        ("v.sale_price>=%s", min_price), ("v.sale_price<=%s", max_price)):
        if value is not None:
            sql += " AND " + expr
            args.append(value)
    order = {"latest": "v.created_at DESC", "price_asc": "v.sale_price ASC",
             "price_desc": "v.sale_price DESC"}[sort]
    result = paginate(db, COLUMNS, PUBLIC + " WHERE v.status='AVAILABLE'" + sql,
                      args, order + ",l.listing_id DESC", page, page_size)
    # Aggregate matched catalog terms only. The MEMORY cache holds no user identifiers.
    term = q.lower()
    if (page == 1 and result["items"] and 1 <= len(term) <= 64 and
            any(term in result["items"][0][field].lower()
                for field in ("title", "author", "isbn", "course_name"))):
        cache_id = int.from_bytes(blake2b(term.encode(), digest_size=8).digest(), "big")
        db.execute("""INSERT INTO hot_keyword_cache(cache_id,keyword,hit_count,last_hit)
                      VALUES(%s,%s,1,NOW())
                      ON DUPLICATE KEY UPDATE hit_count=hit_count+1,last_hit=NOW()""",
                   (cache_id, term))
    return result


@router.get("/listings/{listing_id}", summary="查看挂牌和按顺序排列的图片")
def detail(listing_id: ID, db: DB):
    row = require_row(db.one(f"SELECT {COLUMNS} FROM {PUBLIC} WHERE l.listing_id=%s",
                             (listing_id,)), "挂牌")
    row["photos"] = [r["photo_url"] for r in db.all(
        "SELECT photo_url FROM listing_photo WHERE listing_id=%s ORDER BY sort_order,photo_id", (listing_id,))]
    return row


@router.get("/me/listings", summary="我发布的挂牌，含已下架和已成交")
def my_listings(user: Student, db: DB, page: Page = 1, page_size: PageSize = 20):
    return paginate(db, COLUMNS, PUBLIC + " WHERE l.seller_id=%s", (user["user_id"],),
                    "l.listing_id DESC", page, page_size)


@router.post("/listings", status_code=201, summary="发布教材")
def publish(data: NewListing, db: DB, user: Student):
    listing_id = db.insert("""INSERT INTO listing
        (book_id,seller_id,condition_grade,original_price,sale_price,campus,description)
        VALUES(%s,%s,%s,%s,%s,%s,%s)""",
        (data.book_id, user["user_id"], data.condition_grade, data.original_price,
         data.sale_price, data.campus, data.description))
    add_photos(db, listing_id, data.photos)
    return detail(listing_id, db)


@router.patch("/listings/{listing_id}", summary="携带 version 修改挂牌或单独上下架")
def edit(listing_id: ID, data: EditListing, db: DB, user: Student):
    row = require_row(db.one("SELECT seller_id,status,original_price FROM listing WHERE listing_id=%s",
                             (listing_id,)), "挂牌")
    if user["user_id"] != row["seller_id"]:
        fail(403, "NOT_SELLER", "只能修改自己的挂牌")
    if data.sale_price and data.sale_price > row["original_price"]:
        fail(422, "PRICE_RANGE", "售价不能超过原价")
    if data.status:
        old = "OFFLINE" if data.status == "AVAILABLE" else "AVAILABLE"
        count = db.execute("""UPDATE listing SET status=%s,version=version+1
              WHERE listing_id=%s AND seller_id=%s AND version=%s AND status=%s""",
              (data.status, listing_id, user["user_id"], data.version, old))
    else:
        # S7 + S21: the updatable view filters out reserved/offline listings.
        count = db.execute("""UPDATE v_available_listing SET sale_price=COALESCE(%s,sale_price),
              description=COALESCE(%s,description),version=version+1
              WHERE listing_id=%s AND seller_id=%s AND version=%s""",
              (data.sale_price, data.description, listing_id, user["user_id"], data.version))
    if count != 1:
        fail(409, "VERSION_CONFLICT", "挂牌状态或版本已变化，请刷新")
    if data.photos is not None:
        db.execute("DELETE FROM listing_photo WHERE listing_id=%s", (listing_id,))
        add_photos(db, listing_id, data.photos)
    return detail(listing_id, db)


@router.put("/favorites/{listing_id}", status_code=204, summary="收藏，重复请求不新增记录")
def add_favorite(listing_id: ID, db: DB, user: Student):
    require_row(db.one("SELECT 1 FROM v_public_listing WHERE listing_id=%s", (listing_id,)), "挂牌")
    db.execute("""INSERT INTO favorite(user_id,listing_id) VALUES(%s,%s)
                  ON DUPLICATE KEY UPDATE created_at=created_at""", (user["user_id"], listing_id))


@router.delete("/favorites/{listing_id}", status_code=204, summary="取消收藏")
def remove_favorite(listing_id: ID, db: DB, user: Student):
    db.execute("DELETE FROM favorite WHERE user_id=%s AND listing_id=%s", (user["user_id"], listing_id))


@router.get("/favorites", summary="我的收藏")
def favorites(user: Student, db: DB, page: Page = 1, page_size: PageSize = 20):
    return paginate(db, COLUMNS, PUBLIC + " JOIN favorite f ON f.listing_id=l.listing_id WHERE f.user_id=%s",
                    (user["user_id"],), "f.created_at DESC,l.listing_id DESC", page, page_size)
