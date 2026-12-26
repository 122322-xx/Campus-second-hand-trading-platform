from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import admin, ai, auth, backup, catalog, listings, orders
from .config import settings
from .db import DB
from .errors import fail, install_handlers

app = FastAPI(title="书循环后端", version="1.0.0")
origins = settings().get("CORS_ORIGINS") or "http://localhost:5173,http://127.0.0.1:5173"
app.add_middleware(
    CORSMiddleware, allow_origins=[s.strip() for s in origins.split(",") if s.strip()],
    allow_methods=["GET", "POST", "DELETE", "PUT", "PATCH"],
    allow_headers=["Authorization", "Idempotency-Key", "Content-Type"],
)
install_handlers(app)
for module in (auth, catalog, listings, orders, admin, backup, ai):
    app.include_router(module.router, prefix="/api")


@app.get("/health", summary="检查后端是否正在运行")
def health():
    return {"status": "ok"}


@app.get("/health/db", summary="检查数据库连接", responses={503: {"description": "数据库不可用"}})
def check_database(db: DB):
    if db.one("SELECT DATABASE() AS dbname")["dbname"] != "bookcycle":
        fail(503, "DATABASE_ERROR", "数据库检查未通过")
    return {"database": "ok"}
