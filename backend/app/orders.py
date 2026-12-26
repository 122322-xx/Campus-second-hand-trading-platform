from typing import Annotated, Literal

from fastapi import APIRouter, Header
from pydantic import Field

from .auth import Admin, Body, Student
from .catalog import ID, Page, PageSize, paginate
from .db import DB
from .errors import fail, require_row

router = APIRouter(tags=["预约与评价"])


class Reservation(Body):
    listing_id: ID


class Transition(Body):
    action: Literal["CONFIRM", "COMPLETE", "CANCEL"]


class Review(Body):
    rating: int = Field(strict=True, ge=1, le=5)
    content: str | None = Field(None, max_length=1000)


@router.post("/orders", summary="预约，同一请求重试时复用 Idempotency-Key")
def reserve(data: Reservation, user: Student, db: DB,
            key: Annotated[str, Header(alias="Idempotency-Key", pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]):
    order = db.call("CALL sp_claim_listing(%s,%s,%s)", (data.listing_id, user["user_id"], key))
    order["replayed"] = bool(order["replayed"])
    return order


ORDER_COLUMNS = """o.order_id,o.order_no,o.listing_id,o.buyer_id,o.seller_id,
                   o.amount,o.status,o.version,o.expires_at,o.created_at,o.updated_at,
                   b.title,b.isbn,l.campus,r.review_id"""
ORDER_SOURCE = """trade_order o JOIN listing l ON l.listing_id=o.listing_id
                  JOIN book b ON b.book_id=l.book_id LEFT JOIN review r ON r.order_id=o.order_id"""


@router.get("/orders", summary="我的订单，按买卖方向和状态过滤")
def orders(db: DB, user: Student, side: Literal["all", "buyer", "seller"] = "all",
           status: Literal["RESERVED", "CONFIRMED", "COMPLETED", "CANCELLED", "EXPIRED"] | None = None,
           page: Page = 1, page_size: PageSize = 20):
    conditions = {"all": "%s IN (o.buyer_id,o.seller_id)", "seller": "o.seller_id=%s",
                  "buyer": "o.buyer_id=%s"}
    source = ORDER_SOURCE + " WHERE " + conditions[side]
    params = [user["user_id"]]
    if status:
        source += " AND o.status=%s"
        params.append(status)
    return paginate(db, ORDER_COLUMNS, source, params, "o.order_id DESC", page, page_size)


def participant_order(db, order_id, uid):
    return require_row(db.one(f"""SELECT {ORDER_COLUMNS} FROM {ORDER_SOURCE}
            WHERE o.order_id=%s AND %s IN (o.buyer_id,o.seller_id)""", (order_id, uid)), "订单")


@router.get("/orders/{order_id}", summary="仅交易双方可查看订单、事件与评价")
def order_detail(order_id: ID, db: DB, user: Student):
    order = participant_order(db, order_id, user["user_id"])
    order["events"] = db.all("""SELECT event_id,old_status,new_status,operator_id,event_time,reason
                               FROM order_event WHERE order_id=%s ORDER BY event_id""", (order_id,))
    order["review"] = db.one("SELECT rating,content,created_at FROM review WHERE order_id=%s", (order_id,))
    return order


@router.post("/orders/{order_id}/status", summary="卖家确认或完成，买卖双方均可取消")
def transition(order_id: ID, data: Transition, db: DB, user: Student):
    participant_order(db, order_id, user["user_id"])
    return db.call("CALL sp_change_order_status(%s,%s,%s)", (order_id, data.action, user["user_id"]))


@router.post("/orders/{order_id}/review", status_code=201, summary="买家评价已完成订单，每单一次")
def review(order_id: ID, data: Review, db: DB, user: Student):
    order = participant_order(db, order_id, user["user_id"])
    if user["user_id"] != order["buyer_id"]:
        fail(403, "ONLY_BUYER_CAN_REVIEW", "只有买家可以评价")
    # trg_review_before_insert enforces COMPLETED and both participants.
    review_id = db.insert("""INSERT INTO review(order_id,reviewer_id,reviewee_id,rating,content)
                  VALUES(%s,%s,%s,%s,%s)""",
                  (order_id, user["user_id"], order["seller_id"], data.rating, data.content))
    return {"review_id": review_id, "order_id": order_id}


@router.post("/admin/expire", summary="管理员按数据库当前时间释放过期预约")
def expire(admin: Admin, db: DB):
    return db.call("CALL sp_expire_reservations(NULL)")
