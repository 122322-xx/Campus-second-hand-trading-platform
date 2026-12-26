# 第 2 棒交接记录 · B 后端与并发

**2026-12-26** · 基于 A 的 `origin/main@bd8955d` · 对应 [项目顺序表](project_order.md) 第 2 棒和 [验收表](acceptance.md) S2、S15、S16、S21。

**C 可以先联调登录、挂牌、交易、报表和验收中心。** 先看 [接口手册](api.md) 的一单示例。AI 估价按组内最新分工留给组长单独接入，本次没有调用模型或写入 `ai_advice`。S17–S20 仍待 D 验证。

> 后续更新：C 在第 3 棒已接入前端并补齐 `/api/ai/price-advice`；当前状态、复跑结果和已知问题见 [handoff-3](handoff-3.md)。本文件其余内容保留 B 交付时的记录。
>
> 后续更新：D 在第 4 棒完成 DCL、备份恢复、定时任务与最终材料；当前状态见 [handoff-4](handoff-4.md)。本文件保留 B 交付时的记录。

## 数据库准备

使用自己的本机 `bookcycle` 演示库。后端以 `cx_app` 连接。需要管理员权限的操作仅用于建库、更新过程、导入和验收。不要把管理员密码写进应用配置。

**已完成 A 的建库和导入**时，只更新第 04 号脚本。关闭正在调用过程的应用，再在仓库根目录用已配置的本机管理员登录方式执行。下例适用于已有 `mysql --login-path=local` 的电脑。

```powershell
mysql --login-path=local --default-character-set=utf8mb4 --execute="source db/04_procedures.sql"
```

本次保留 A 的表、索引、视图和 4 个触发器。04 增加卖家状态、空动作、确认截止时间检查。批量超时释放同时更新订单和挂牌，原计数把一笔订单算作两行。现依据每条挂牌至多一个有效订单的唯一约束折算为订单数。

**仅在空的本机演示库**才按 [A 的交接](handoff-1.md) 依次建库、装入 10 份原始 CSV。`import_csv.py` 调用的 `07_seed.sql` 会清理已有业务数据。保留已有数据时跳过整个代码块。

```powershell
foreach ($file in '01_tables','02_indexes','03_views','04_procedures','05_triggers') {
    mysql --login-path=local --default-character-set=utf8mb4 --execute="source db/$file.sql"
    if ($LASTEXITCODE -ne 0) { throw "执行 $file 失败" }
}
.\backend\.venv\Scripts\python.exe scripts\import_csv.py --login-path local
```

本地配置按 [后端启动说明](../backend/README.md) 准备。独立库可运行 `scripts/prepare_backend.py --align-demo`，只在原始 CSV 和模拟账号匹配时对齐本地手机号密文及指纹。本次在 B 机对齐 240 个账号，复跑更新 0 行。原始 CSV 的 10 个文件摘要全部匹配。不要把不同电脑生成的密钥直接覆盖到已使用的库上。

## 启动和验证

在仓库根目录的 PowerShell 中运行，先启动自己的 MySQL。需要 Python 3.12+ 和 `backend/requirements-dev.txt`。下面前五条检查使用已准备好的本机演示库，最后一条启动持续服务。

```powershell
$python = '.\backend\.venv\Scripts\python.exe'
& $python -m pip check
& $python -m pytest backend\tests -q
& $python scripts\concurrency_claim.py
& $python scripts\optimistic_lock_demo.py
& $python scripts\isolation_demo.py
& $python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

查看 [数据库检查](http://127.0.0.1:8000/health/db)、[Swagger](http://127.0.0.1:8000/docs)、[公开挂牌](http://127.0.0.1:8000/api/listings)。前端使用 `frontend/.env.example` 中的根地址，业务接口加 `/api`。MySQL 客户端可用以下只读命令复核 Q9，三项均应为 0。

```powershell
mysql --login-path=local --default-character-set=utf8mb4 --database=bookcycle --execute="source db/08_queries.sql"
```

## 演示账号

以下是原始数据中的模拟学号。统一演示口令见 [data/README.md](../data/README.md)，只在本机演示使用。

| 用途 | 学号 | 建议测试 |
|---|---|---|
| 卖家 | `2026000004` | 发布、改价、确认、完成 |
| 买家甲、乙 | `2026000005`、`2026000006` | 收藏、预约竞争、取消、评价 |
| 管理员 | `2026000001` | 书目维护、CSV、验收中心、释放超时预约 |
| 审计员 | `2026000003` | 只读查看事件和审计，禁止交易写入 |
| 停用、已删除 | `2026000237`、`2026000240` | 验证登录返回 403 |

## 本机实测与证据

环境为 Windows、Python 3.14.6、MySQL 8.0.35。应用每请求独立连接，使用 READ COMMITTED，保留服务器默认隔离级别。测试在真实本地 HTTP 服务和真实数据库上完成，临时数据已清理，自增编号有跳号。

| 项目 | 观察结果 | 证据 |
|---|---|---|
| A 层复核 | 从空库装入 16 张表、4 个视图、3 个过程、4 个触发器，20 个外键和 5 个 CHECK。挂牌 900，在售 300，订单与初始事件各 725，评价 240。Q9 全部为 0，`local_infile` 已恢复关闭 | [复核输出](evidence/phase3/handoff-1-recheck.txt) |
| 认证与 S2 | Argon2id、AES-GCM、HMAC 查重、掩码、登录退出、角色限制均通过。管理员可上传分类、课程、书目。CSV 第 3 行冲突时第 2 行也回滚 | [8 组测试](evidence/phase3/backend.txt) · [断言](../backend/tests/test_backend.py) |
| S15 | 预约、重试、拒绝越权与非法流转、取消后再预约、拒绝超时确认、批量释放一笔返回 1，重复释放返回 0 | [交易测试](../backend/tests/test_backend.py) · [管理端实测](evidence/phase3/handoff-1-recheck.txt) |
| S16 | 预约、确认、完成事件的操作者依次为 5、4、4。触发器拒绝未完成订单和参与人不匹配的评价。改价只留一笔含前后金额的审计 | [交易和触发器断言](../backend/tests/test_backend.py) · [审计输出](evidence/phase3/s21-concurrency.txt) |
| S21 | 两个买家分别返回 200 和 409，最终一个订单和一个事件。同一键并发均返回 200，订单号相同，仅一条标记重放。同版本改价只有一次成功，版本 0 → 1 | [连接、锁等待与响应](evidence/phase3/s21-concurrency.txt) |
| S21 隔离 | 对照记录含连接、事务、SQL、参数和结果 | [两会话原始输出](evidence/phase3/s21-isolation.txt) |

### 解释并发结果

- 预约过程先锁住挂牌，再复查幂等键和状态。另一请求等待锁释放后，读取提交结果。`uq_active_order_listing` 防止同一挂牌出现第二条有效订单，`uq_order_idempotency` 防止重试新增订单。
- 改价通过 `v_available_listing` 更新，WHERE 同时校验卖家和版本号。先写入的人推进版本，后写入的人影响 0 行并收到 `VERSION_CONFLICT`。前端应重新查询后让卖家决定。
- T1–T2 缺少版本条件，两次基于 0 的加一最终只有 1。T3–T4 在 READ COMMITTED 下看不到未提交的 99。T5–T6 同一行两次读到 1、2。T7–T8 同一条件的记录数从 1 增至 2。
- 原方案要求在 READ COMMITTED 下复现脏读。实测该级别阻止了脏读。T9–T10 只把读连接临时改为 READ UNCOMMITTED，读到 99，写方回滚后又读到 2。参见 [MySQL 8.0 隔离级别说明](https://dev.mysql.com/doc/refman/8.0/en/innodb-transaction-isolation-levels.html)。
- 并发脚本先用第三个连接短暂锁住测试挂牌，让两个请求同时进入等待。本次用独立管理员连接只读查询 `information_schema.innodb_trx`，按 `trx_mysql_thread_id` 关联连接号，保存 `trx_id` 和 `trx_state`。普通复跑保留连接号、实验步骤和结果，应用无需 PROCESS 权限。

## 已知差异与后续分工

- B 机使用便携版 MySQL，预检时只替换本机登录参数。`check_env.ps1` 报 10 项通过、1 项失败，唯一失败为找不到 Windows 服务 `MySQL80`。进程可连接，数据库、临时 HASH 索引及临时库导出检查均通过。无需为此注册服务。
- 后端账号无权枚举全部触发器时验收接口的 `triggers` 可能为空。C 可用订单事件和改价记录演示效果，D 按管理员证据核对定义。正式 DCL、备份按钮与恢复演练留给 D。
- 管理员接口按数据库当前时间批量释放过期预约，尚未部署定时任务。导入接口限分类、课程和书目。初始化全量数据使用 A 的脚本。
- C 优先跑一笔完整交易，接上查询、统计和并发演示。AI 页面等组长的接口约定。不要在前端硬编码令牌、密钥、订单号或报表数据。

## 交接检查

- [x] A 的建库、数据导入与查询复跑完成，便携版预检差异已记录。
- [x] 启动命令、账号、验收输出、错误码和本次已知问题已归档。
- [x] 真实配置、密钥和个人数据未纳入交付文件。
- [x] [S1–S21 对照表](acceptance.md) 已更新。
- [ ] A 复核过程变更，C 在自己的本机库复跑后确认交接。
