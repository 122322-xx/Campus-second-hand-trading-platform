# 书循环后端

FastAPI 通过 `cx_app` 连接本机 MySQL。先看 [B 的交接记录](../docs/handoff-2.md) 和 [接口手册](../docs/api.md)。已配好的电脑只需启动 MySQL，再执行下面的启动命令。

## 启动

在仓库根目录打开 PowerShell。保持窗口打开，按 Ctrl+C 停止。

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

- [服务检查](http://127.0.0.1:8000/health) 应返回 `{"status":"ok"}`。[数据库检查](http://127.0.0.1:8000/health/db) 应返回 `{"database":"ok"}`。若后者返回 503，检查本机 MySQL、`bookcycle` 库、`cx_app` 及 `backend/.env`。
- 用 [Swagger UI](http://127.0.0.1:8000/docs) 试调接口，或直接读取 [OpenAPI JSON](http://127.0.0.1:8000/openapi.json)。演示账号在 [交接记录](../docs/handoff-2.md) 中。
- 前端可从 `http://localhost:5173` 或 `http://127.0.0.1:5173` 访问。已有配置以 `CORS_ORIGINS` 为准。演示数据和账号仅用于本机实验。

## 新电脑首次准备

1. 安装 Python 3.12+ 和 MySQL 8.0.35。按 [本地环境](../docs/environment.md) 创建 `cx_app`，按 [交接记录的建库步骤](../docs/handoff-2.md#数据库准备) 装入种子数据。已有 A 版数据库只需要更新 `db/04_procedures.sql`，不要重复导入。
2. 在仓库根目录执行下列命令。将 `-3.14` 换成本机已有的 Python 版本。测试和并发实验需要 `requirements-dev.txt`，运行服务只需 `requirements.txt`。

```powershell
py -3.14 -m venv .\backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
if (-not (Test-Path -LiteralPath 'backend\.env')) {
    Copy-Item -LiteralPath 'backend\.env.example' -Destination 'backend\.env'
}
```

3. 在 `backend/.env` 填本机 `DB_PASSWORD`，其余数据库设置沿用 `127.0.0.1:3306`、`bookcycle`、`cx_app`。环境变量优先于该文件。不要提交配置、令牌、密码或密钥。
4. 初次使用原始种子数据时，在**本机独立演示库**运行以下命令。它仅补齐缺失的 JWT 和两项手机号密钥，核对原始 CSV、账号和现有密文，再按需更新本库 240 名模拟用户的密文与指纹。已使用配套密钥的记录会跳过。不要拿它迁移真实用户或轮换密钥。

```powershell
.\backend\.venv\Scripts\python.exe scripts\prepare_backend.py --align-demo
```

若已获得与原 CSV 配套的两项手机号密钥，可在步骤 4 前同时填好这两项。若本地已完成对齐，保留原配置。不要把不同数据库的手机号密钥、密文和指纹混用。普通启动无需反复运行准备脚本。

## 验证

启动本机数据库，在仓库根目录执行。测试自行启动本地 HTTP 服务，不依赖 8000 端口。

```powershell
$python = '.\backend\.venv\Scripts\python.exe'
& $python -m pip check
& $python -m pytest backend\tests -q
& $python scripts\concurrency_claim.py
& $python scripts\optimistic_lock_demo.py
& $python scripts\isolation_demo.py
```

使用独立演示库，避免同时做其他写入。脚本会创建临时数据并按标记清理，自增编号可能跳号。[测试证据](../docs/evidence/phase3/) 中记录了 HTTP 返回值、行锁等待、结果行数和隔离级别实验。AI 估价的 `/api/ai/price-advice` 已由 C 在第 3 棒补齐并接入页面，接口说明见 [API 手册的 AI 估价一节](../docs/api.md#ai-估价)。D 已接入 `POST /api/admin/backup`、`POST /api/admin/backup/restore` 并新增真实集成测试，合并后 `pytest` 为 **12 passed**；实现与限制见 [handoff-4](../docs/handoff-4.md)。

## AI 真实模式

- `AI_MODE=mock` 可直接演示和跑自动化测试；`AI_MODE=real` 调用真实模型。
- `real` 模式优先使用 `LLM_API_KEY`；未填写或仍为占位符时读取后端进程环境变量 `DEEPSEEK_API_KEY`。只设置它时，未填的 `LLM_API_BASE` / `LLM_MODEL` 默认 `https://api.deepseek.com` / `deepseek-flash`。
- 启动后端的终端需继承 `DEEPSEEK_API_KEY`（例如在本机 PowerShell 中已设置为用户/系统环境变量）。密钥只在后端使用，不写入前端、日志或 `ai_advice`；`/api/ai/price-advice` 返回的 `provider`、`fallback`、`fallback_code` 可用于确认是否走了真实模型。
- 2026-12-26 已在本地以 `deepseek-flash`、提示词 `price-v2` 完成真实调用，证据见 [AI 真实联调记录](../docs/evidence/phase4/ai-live-deepseek.md)。
