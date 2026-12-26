from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from mysql.connector import Error
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import ConfigError


def fail(status, code, message, **extra):
    raise HTTPException(status, {"code": code, "message": message, **extra})


def require_row(row, what="记录"):
    if row is None:
        fail(404, "NOT_FOUND", f"{what}不存在")
    return row


SIGNALS = {
    "INVALID_ARGUMENT": (422, "请求参数无效"),
    "IDEMPOTENCY_KEY_CONFLICT": (409, "该幂等键已用于其他请求"),
    "BUYER_NOT_ACTIVE": (403, "账号不可用"),
    "SELLER_NOT_ACTIVE": (409, "卖家账号不可用"),
    "LISTING_NOT_FOUND": (404, "挂牌不存在"),
    "BUYER_CANNOT_BE_SELLER": (409, "不能预约自己发布的教材"),
    "LISTING_NOT_AVAILABLE": (409, "这本教材已被预约或已下架"),
    "LISTING_STATE_CONFLICT": (409, "挂牌状态已变化，请刷新"),
    "ORDER_NOT_FOUND": (404, "订单不存在"),
    "INVALID_ORDER_TRANSITION": (409, "当前订单状态不允许此操作"),
    "RESERVATION_EXPIRED": (409, "已超过预约确认时间"),
    "ONLY_SELLER_CAN_CONFIRM": (403, "只有卖家可以确认预约"),
    "ONLY_SELLER_CAN_COMPLETE": (403, "只有卖家可以完成交易"),
    "ONLY_ORDER_PARTY_CAN_CANCEL": (403, "只有订单双方可以取消"),
    "ORDER_STATE_CONFLICT": (409, "订单状态已变化，请刷新"),
    "REVIEW_REQUIRES_COMPLETED_ORDER": (409, "只能评价已完成的订单"),
    "REVIEW_PARTICIPANTS_MUST_MATCH_ORDER": (403, "只有订单买家可以评价卖家"),
    "PRICE_CHANGE_ONLY_AVAILABLE": (409, "只有在售教材可以改价"),
}


def install_handlers(app):
    @app.exception_handler(StarletteHTTPException)
    async def http_error(request, exc):
        detail = exc.detail if isinstance(exc.detail, dict) else {
            "code": "HTTP_ERROR", "message": str(exc.detail)
        }
        return JSONResponse(detail, status_code=exc.status_code, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, exc):
        # FastAPI's default errors include raw inputs. Do not echo passwords or tokens.
        fields = [".".join(map(str, e["loc"])) for e in exc.errors()[:10]]
        return JSONResponse({"code": "VALIDATION_ERROR", "message": "请检查请求字段",
                             "fields": fields}, 422)

    @app.exception_handler(ConfigError)
    async def config_error(request, exc):
        return JSONResponse({"code": "CONFIG_ERROR", "message": f"请检查后端配置项 {exc}"}, 503)

    @app.exception_handler(Error)
    async def database_error(request, exc):
        code = exc.msg
        if code in SIGNALS:
            status, message = SIGNALS[code]
        elif exc.errno == 1062:
            if "uq_order_idempotency" in exc.msg:
                code = "IDEMPOTENCY_KEY_CONFLICT"
                status, message = SIGNALS[code]
            else:
                status, code, message = 409, "DUPLICATE", "重复记录，请检查后重试"
        elif exc.errno in (1205, 1213):
            status, code, message = 409, "RETRY_TRANSACTION", "操作冲突，请重试"
        elif exc.errno in (1452, 3819, 1406, 1264, 1292):
            status, code, message = 422, "CONSTRAINT_ERROR", "数据超出范围或关联记录不存在"
        else:
            status, code, message = 503, "DATABASE_ERROR", "数据库暂时不可用，请检查服务和配置"
        return JSONResponse({"code": code, "message": message}, status)
