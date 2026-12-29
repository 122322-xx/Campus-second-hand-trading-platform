# 运维与实验脚本

> 环境预检、数据生成/导入、B 的并发实验与 D 的 DCL/备份恢复/定时任务均已实现并在本机实测。新电脑先按 [后端说明](../backend/README.md) 配置本机演示库；D 步骤见 [handoff-4](../docs/handoff-4.md)。
> 数据库名统一为 `bookcycle`；后端本地配置为 `backend/.env`，不提交真实值。实验环境约定见 [environment.md](../docs/environment.md)。

## 脚本清单（当前已实现）

| 脚本 | 用途 | 主责 | 对应验收点/阶段 |
|---|---|---|---|
| `check_env.ps1` | 检查 MySQL 版本、字符集、隔离级别、`secure_file_priv`、`mysqldump` | D（A/B 协助） | 启动预检 |
| `generate_demo_data.py` | 固定随机种子生成 CSV、密码哈希和手机号密文字段 | D | 第 1 棒准备 |
| `import_csv.py` | 按依赖顺序把种子 CSV 导入本地 `bookcycle` | A | S2 |
| `prepare_backend.py` | 补齐本机密钥，可选 `--align-demo` 对齐本机演示账号的手机号密文和指纹 | B | 后端准备 |
| `setup_dac.ps1` | 读取/生成本机被忽略的 DB/DCL 随机口令，执行 `db/06_dac.sql` | D | S20 |
| `dac_demo.ps1` / `dac_demo.sql` | 最小权限、越权失败、`WITH GRANT OPTION`、`REVOKE` 实测 | D | S20 |
| `backup_tool.py` | D 备份/恢复公共实现（仅标准库，不打印/接收口令） | D | S17—S19 |
| `backup_db.ps1` | `mysqldump --single-transaction --routines --triggers --events` 整库备份并写 SHA-256/`backup_record` | D | S18、S19 |
| `restore_db.ps1` | 校验备份哈希，用 `mysql` 恢复到隔离库并比对 15 张稳定表/对象后清理 | D | S19 |
| `backup_tables.ps1` | `SELECT ... INTO OUTFILE` 导出 listing，写 SHA-256/`backup_record` | D | S17、S18 |
| `restore_tables.ps1` | 影子表 `LOAD DATA INFILE ... REPLACE`，比对行数/校验和后清理 | D | S17 |
| `run_sql_backup_demo.ps1` | 注入唯一路径执行 `db/09_backup_restore.sql` 模板 | D | S17 |
| `drill_delete_restore.ps1` | 隔离副本真实删除 3 条 review 后重新恢复并核对 | D | S19 |
| `mysqlimport_demo.ps1` | 用 `mysqlimport --replace` 导入隔离 course 副本并恢复 `local_infile` | D | S19 |
| `register_backup_task.ps1` / `unregister_backup_task.ps1` | 注册/注销 Windows 每日 23:30 备份任务 | D | S18 |
| `concurrency_claim.py` | 两个独立 HTTP 请求调用预约过程，比较不同买家和同键重试的结果 | B | S21 |
| `optimistic_lock_demo.py` | 两个连接使用同一版本号更新售价，验证只有一个成功 | B | S21 |
| `isolation_demo.py` | 在 `READ COMMITTED` 下复现脏读、不可重复读、幻读等 | B | S21 |
| `demo_support.py` | 集成测试/演示脚本共用的启动与临时数据清理辅助 | B/D |

本仓库当前以 PowerShell + Python 实现，不提供 Bash 对等脚本；所有脚本禁止硬编码密码，使用本机 login-path/env 或会话变量。并发脚本使用独立连接并输出事务号、结果和清理情况。阶段一/二的约束探针由 SQL 证据记录，不再列未实现的占位脚本。

## 已实现脚本用法

### 环境预检

```powershell
.\scripts\check_env.ps1
```

- 默认读取 `mysql --login-path=local`；不保存数据库密码。
- 依次检查 MySQL 8.0.35、服务状态、三个客户端工具、`secure_file_priv`、字符集/排序规则、事务隔离级别、`bookcycle` 是否存在、临时 MEMORY 表 HASH 索引和 `mysqldump` 导出。
- `bookcycle` 尚未建库时该项记为 WARN，其余关键项应为 PASS。
- 阶段一记录见 [环境预检](../docs/preflight.md)。B 使用便携版 MySQL 的[复核输出](../docs/evidence/phase3/handoff-1-recheck.txt)中，Windows 服务检查失败的原因见[交接说明](../docs/handoff-2.md)。

### 初始数据生成

```powershell
python -m pip install argon2-cffi
python scripts/generate_demo_data.py
```

- 默认读取仓库根目录的 `data/` 为输出目录，读取未跟踪的 `backend/.env` 中的 `PHONE_ENC_KEY`、`PHONE_HMAC_KEY`；也可通过同名进程环境变量提供。
- 固定种子 `20261226`，生成 10 个 CSV 和 `data/demo_manifest.json`；不连接 MySQL，不包含真实学生信息。
- 同一密钥和种子下重复生成的 CSV SHA-256 一致；字段验证和复现记录见 [docs/preflight.md](../docs/preflight.md)。

### CSV 校验与导入（阶段二）

```powershell
python scripts/import_csv.py --login-path local
```

- 先校验 10 个 CSV 的表头、行数、唯一键、订单/挂牌状态对应关系和评价约束，再通过 `LOAD DATA LOCAL` 执行 `db/07_seed.sql`。
- 使用已配置的 MySQL login path，不保存数据库密码；导入前需已经执行 `db/01`—`db/05`。
- 脚本会临时开启服务端 `local_infile`，完成后恢复原值；本机为 OFF。
- 输入/输出计数、日志和失败的测试场景见 [docs/verification.md](../docs/verification.md) 和 [docs/evidence/phase2/](../docs/evidence/phase2/)。

### D：DCL、备份与恢复

```powershell
pwsh -NoProfile -File scripts\setup_dac.ps1
.\backend\.venv\Scripts\python.exe scripts\prepare_backend.py
pwsh -NoProfile -File scripts\dac_demo.ps1
pwsh -NoProfile -File scripts\backup_db.ps1 -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\restore_db.ps1 -BackupId <id> -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\backup_tables.ps1 -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\restore_tables.ps1 -BackupId <id> -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\drill_delete_restore.ps1 -BackupId <id> -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\mysqlimport_demo.ps1 -LoginPath local
pwsh -NoProfile -File scripts\register_backup_task.ps1
```

- 管理员连接使用 `mysql --login-path=local`；`setup_dac.ps1` 只在被忽略的 `backend/.env` 写随机口令，不输出密码。`prepare_backend.py` 保留已有手机号密钥并补齐 JWT。
- `backup_db.ps1` 默认写 `backups/`（被 `.gitignore` 忽略）；`backup_tables.ps1` 写 `@@secure_file_priv/bookcycle_backup`，位于仓库外。每次备份写 `backup_record` 的 RUNNING→SUCCESS/FAILED、校验和与操作者。
- `db/09_backup_restore.sql` 是模板，必须由 `run_sql_backup_demo.ps1` 替换路径后执行；MySQL 8.0 不支持动态 PREPARE `LOAD DATA`。`restore_db.ps1` 的整库校验排除自引用运行日志 `backup_record`，其余 15 张稳定表及 4 视图/3 过程/4 触发器比对一致。
- 含 JSON 列的表（`ai_advice`、`operation_audit`）按 JSON 语义比对：`mysqldump` 会把 JSON 数值 `42.00` 规范为 `42.0`，直接 `CHECKSUM TABLE` 会误报不一致。`operation_audit` 的业务审计行照常比较，仅忽略 `LOGOUT`、`RESTORE_DRILL` 两类运行日志，使同一备份可以连续做恢复演练。
- 定时任务实测记录在 [docs/evidence/phase5/scheduled_task.txt](../docs/evidence/phase5/scheduled_task.txt)；完整 D 命令、输出和限制见 [handoff-4.md](../docs/handoff-4.md)。

## 自动浏览器 E2E smoke（后续补充）

- [e2e_smoke.mjs](e2e_smoke.mjs)：只用 Node.js 22.24+（实测 22.24.0）内置 `fetch`/`WebSocket` 驱动本机 Chrome/Edge 的 DevTools Protocol，不依赖 Playwright/Puppeteer，也不需要额外 npm/pip 包；`findChrome()` 会选择第一个实际存在的浏览器路径，也可用 `CHROME_PATH` 显式指定。
- 从仓库根运行：`node scripts\e2e_smoke.mjs --output docs\evidence\phase6\e2e_smoke.txt`。脚本会复用已运行的 FastAPI/Vite；若端口未启动则由脚本启动，结束时清理自己启动的 uvicorn、Vite 与 headless Chrome。
- 自动启动后端时只在子进程环境覆盖 `AI_MODE=mock`，不修改 `backend/.env`。测试脚本走真实浏览器 UI：买家登录→首页挂牌、打开 AI 页点击估价并核对结果与 `ai_advice` 留痕、管理员登录→备份页三个按钮可用并显示 `backup_record`/恢复审计，同时断言无未捕获页面错误。
- 运行前建议在数据库里保留至少一条成功 `backup_record` 和一次 `RESTORE_DRILL` 审计；否则“恢复最近成功备份”按钮和恢复审计区会按设计禁用/不显示，脚本对应断言无法通过。用 D 的备份入口或 `pytest` 的备份用例可生成这些前置数据。
- 2026-12-26 在合并后的 main 上实测 **11 checks passed**（Node 22.24.0 + 本机 Edge 159，CDP 协议与 Chrome 相同），新增 mock 建议留痕 #32；输出与自动截图为 [e2e_smoke.txt](../docs/evidence/phase6/e2e_smoke.txt) 和 [e2e-admin-backup.png](../docs/evidence/phase6/e2e-admin-backup.png)。这是关键路径 smoke，不替代 C/D 的全量手工走查。

## 当前状态

- [x] 环境预检脚本（D，阶段一）
- [x] 数据生成脚本（D，阶段一）
- [x] CSV 导入脚本（A，阶段二）
- [x] DCL 配置与授权链实测（D）
- [x] 客户端备份与恢复、隔离库、真实删除后恢复、mysqlimport（D）
- [x] SQL 表级备份与影子恢复、模板实验（D）
- [x] Windows 每日备份任务注册与一次真实运行（D）
- [x] 双连接并发预约脚本（B）
- [x] 乐观锁冲突脚本（B）
- [x] 隔离级别实验脚本（B）
- [x] DAC/备份/恢复/界面/最终证据汇总（D；[phase5](../docs/evidence/phase5/)）
- [x] 自动浏览器 E2E smoke（D 后续补充、C 合并后复跑；Node 22.24+ + 本机 Chrome/Edge CDP，11 checks passed；[phase6](../docs/evidence/phase6/)）
- [ ] 一键空库初始化脚本（A/B/C/D 脚本已分步可执行；非 P0 阻塞项）
