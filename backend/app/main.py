from pathlib import Path

import mysql.connector
from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException

app = FastAPI(title="书循环后端")
ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


@app.get("/health", summary="检查后端是否正在运行")
def health():
    return {"status": "ok"}


@app.get(
    "/health/db",
    summary="检查本机测试库连接",
    responses={503: {"description": "数据库未配置或暂时不可用"}},
)
def check_database():
    # 按需读取配置，未安装 MySQL 时仍能启动服务、查看接口文档。
    config = dotenv_values(ENV_FILE, interpolate=False)
    password = config.get("DB_PASSWORD")
    if (
        config.get("DB_HOST") != "127.0.0.1"
        or config.get("DB_NAME") != "bookcycle"
        or config.get("DB_USER") != "cx_app"
        or not password
        or password == "change_me"
    ):
        raise HTTPException(503, "请检查 backend/.env 的本地数据库配置")

    try:
        port = int(config.get("DB_PORT") or "3306")
        if not 1 <= port <= 65535:
            raise ValueError
        with mysql.connector.connect(
            host=config["DB_HOST"],
            port=port,
            user=config["DB_USER"],
            password=password,
            database=config["DB_NAME"],
            connection_timeout=3,
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT DATABASE(), 1")
                result = cursor.fetchone()
    except (ValueError, mysql.connector.Error):
        raise HTTPException(503, "请检查 MySQL 服务、端口和应用账号") from None

    if result != ("bookcycle", 1):
        raise HTTPException(503, "数据库检查未通过")
    return {"database": "ok"}
