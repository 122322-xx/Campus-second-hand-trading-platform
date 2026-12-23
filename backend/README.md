# 后端（FastAPI）

> 准备阶段已提供 FastAPI 入口和两个健康检查接口。业务接口与数据库脚本待第 1 棒交接后实现。
> 接棒要求与交付条件见 [四棒接力顺序表](../docs/project_order.md)，环境约定见 [environment.md](../docs/environment.md)。

## 本地启动

在仓库根目录打开 PowerShell。首次运行时用 Python 3.12 或更高版本创建虚拟环境，下面以 3.14 为例。

```powershell
py -3.14 -m venv .\backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
```

以后只需启动服务，按 Ctrl+C 停止。

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload --reload-dir backend\app
```

- [接口文档](http://127.0.0.1:8000/docs) 和 [服务检查](http://127.0.0.1:8000/health) 无需数据库和 AI 密钥。服务正常时返回 `{"status":"ok"}`。
- [数据库检查](http://127.0.0.1:8000/health/db) 只在访问时连接本机 `127.0.0.1`。在 `backend/.env` 配好 `bookcycle` 库和 `cx_app` 账号后，查询成功返回 `{"database":"ok"}`。未配置或连接失败时返回 HTTP 503，不影响其他检查。

## 目标

提供书循环平台的全部业务 API，使用显式 SQL 和事务连接 MySQL，使视图、存储过程、触发器、权限与并发控制能够直接演示和验收。

第 2 棒 B 除了 FastAPI 后端，还负责：

- `db/04_procedures.sql`、`db/05_triggers.sql` 的存储过程和触发器实现。
- 幂等、行锁、版本号、双连接并发和 `READ COMMITTED` 隔离级别实验。
- `docs/handoff-2.md` 的启动命令、测试账号、已通过测试和已知问题。

## 计划技术栈

- Python 3.12+、FastAPI、Uvicorn
- mysql-connector-python
- Pydantic v2
- Argon2id（`argon2-cffi`）
- AES-256-GCM 与 HMAC（`cryptography`）
- pytest、httpx

## 计划目录

```text
backend/
├── app/
│   ├── main.py              FastAPI 入口
│   ├── config.py            环境变量读取
│   ├── db.py                连接与事务工具
│   ├── security.py          密码、手机号、JWT 工具
│   ├── dependencies.py      身份认证与角色校验
│   ├── schemas/             Pydantic 请求/响应模型
│   ├── api/                 路由
│   └── services/            业务逻辑与 SQL
├── tests/
├── .env.example             可提交的占位配置
├── .env                     本机真实配置，不提交
├── requirements.txt
└── README.md
```

## 数据库配置与后续 AI 模式规划

需要连接数据库时再复制示例并填写本机配置。当前健康检查不调用 AI。

```powershell
if (-not (Test-Path -LiteralPath 'backend\.env')) {
    Copy-Item -LiteralPath 'backend\.env.example' -Destination 'backend\.env'
}
```

- 本地数据库统一为 `bookcycle`，应用连接账号使用 `cx_app`，不使用 root。
- `AI_MODE=mock`：无需 key，返回与真实模式相同结构的 JSON，供 C 联调、自动化测试和演示兜底。
- `AI_MODE=real`：从 `LLM_API_KEY` 读取密钥，调用 `LLM_API_BASE` 指定的 OpenAI 兼容接口；缺少配置时启动给出明确提示。
- `LLM_API_KEY` 只放本机 `backend/.env` 或最终演示机的受控环境，不进入前端代码、日志、数据库和 Git。
- 真实 `.env` 已被 `.gitignore` 忽略；仓库只能提交 `.env.example`。

## 计划 API 分组

- 认证：注册、登录、当前用户、修改个人资料
- 教材与挂牌：书目查询、发布、编辑、下架、图片、详情、搜索
- 收藏：收藏与取消收藏
- 订单：预约、确认、完成、取消、我的订单
- 评价：完成订单后的买家评价
- AI 估价：获取建议价并写入 `ai_advice`
- 统计：课程成交价、分类挂牌量、月度订单等
- 管理：CSV 导入、备份、权限健康检查、验收中心数据

## 关键实现约定

- 不默认允许跨库事务、拼接 SQL 或使用 ORM。
- 订单预约调用 `sp_claim_listing`，状态变化调用 `sp_change_order_status`。
- 请求重试携带同一个 `Idempotency-Key`，重复请求返回同一订单。
- 手机号、密码明文不出现在日志、异常、响应和数据库中。
- 公共接口只返回脱敏手机号；管理员接口也受角色控制。
- 应用账号 `cx_app` 不使用 root，权限由 `db/` 中 DCL 脚本配置。
- 端到端测试需在真实 MySQL 上运行；单元测试不应假装完成了数据库验收。
- 第 2 棒结束前按 [handoff 模板](../docs/handoff-template.md) 生成 `docs/handoff-2.md`，下一棒先复跑其中的验证命令。

## 当前状态

- [x] `.env.example`（占位配置）
- [x] 依赖清单、服务健康检查和本地数据库配置读取
- [ ] 真实 MySQL 联调与事务封装
- [ ] 认证与 RBAC
- [ ] 挂牌、搜索、收藏
- [ ] 存储过程与触发器（`db/04`、`db/05`）
- [ ] 订单存储过程接入与幂等
- [ ] 评价与 AI 估价（`mock`/`real`）
- [ ] 管理、导入和备份接口
- [ ] pytest、双连接并发和隔离级别测试
