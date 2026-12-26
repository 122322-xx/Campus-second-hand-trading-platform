# 第 4 棒交接记录 · D 安全、备份与最终材料

**2026-12-26** · 分支 `feat/final-delivery-D`，基于已合并 A/B/C 的 `main@80d71b3` · 对应 [项目顺序表](project_order.md) 第 4 棒、[验收表](acceptance.md) S17—S20 与最终提交检查。

> **C 合并复验（2026-12-26 晚）**：将 D 交付与 C 的 DeepSeek AI 追加改动合并后，`pytest` 为 **12 passed**（D 备份恢复 1 项 + C 新增 AI provider/配置 2 项），`npm run build` 通过。`scripts/e2e_smoke.mjs` 修复了 `findChrome()` 只取第一个候选路径、未判断其是否存在的问题，并在本机 Node 22.24.0 + Edge 159 上复跑 **11 checks passed**（运行前需已经有一份成功备份和一次恢复审计，否则恢复按钮/恢复审计会按设计禁用）。证据：[phase4/verification.txt](evidence/phase4/verification.txt)、[phase6/e2e_smoke.txt](evidence/phase6/e2e_smoke.txt)。AI 追加验证见 [phase4/ai-live-deepseek.md](evidence/phase4/ai-live-deepseek.md)。

## 本棒完成了什么

- **正式 DCL**：`db/06_dac.sql` 创建 `cx_app`、`cx_ai_reader`、`cx_report_reader`、`cx_backup`，`scripts/setup_dac.ps1` 从本地被忽略的 `.env` 生成强密码并执行，不把密码写进仓库或终端输出。权限矩阵见 [security_matrix.md](security_matrix.md)。
- **授权链实测**：`scripts/dac_demo.ps1` 验证最小权限、AI/报表越权失败、`WITH GRANT OPTION` 临时转授、`REVOKE` 后被授账号失败（1044），临时账号自动清理；SQL 参考在 `scripts/dac_demo.sql`，输出在 [dac.txt](evidence/phase5/dac.txt)。
- **SQL 表级备份/影子恢复**：`scripts/backup_tables.ps1` → `SELECT ... INTO OUTFILE`，`scripts/restore_tables.ps1` → `CREATE TABLE ... LIKE` + `LOAD DATA INFILE ... REPLACE`；`db/09_backup_restore.sql` 是可被 `scripts/run_sql_backup_demo.ps1` 替换路径后执行的模板（MySQL 8.0 不允许动态 PREPARE `LOAD DATA`，故模板由脚本注入唯一路径）。实测影子表 900 行、校验和 1410429383 一致，见 [sql_backup_demo.txt](evidence/phase5/sql_backup_demo.txt)。
- **客户端备份/恢复**：`scripts/backup_db.ps1` 调用 mysqldump 全库导出并写 `backup_record`、SHA-256；`scripts/restore_db.ps1` 核验哈希后恢复到隔离库并逐表比对 15 张稳定表、4 视图、3 过程、4 触发器；`scripts/drill_delete_restore.ps1` 在隔离副本真实删除 3 条 review（240→237）再从同一 dump 恢复回 240，校验和恢复一致。见 [cli_backup_restore.txt](evidence/phase5/cli_backup_restore.txt)。
- **mysqlimport 与 Workbench 自带客户端**：`scripts/mysqlimport_demo.ps1` 将 course.tsv 导入隔离副本，25 行、校验和 852426067 一致，并把 `local_infile` 恢复为 0；用 Workbench 8.0 自带 mysql.exe/mysqldump.exe（8.0.34）通过同一 login-path 完成备份与隔离恢复。见 [mysqlimport.txt](evidence/phase5/mysqlimport.txt)、[workbench_client.txt](evidence/phase5/workbench_client.txt)。
- **定时备份**：`scripts/register_backup_task.ps1` 注册 Windows 每日任务 `BookCycle-Daily-Backup`（23:30），实际触发一次成功（`LastTaskResult=0`，对应 `backup_record #7`）；`scripts/unregister_backup_task.ps1` 可注销。本机当前保留该任务。
- **管理员备份 API 与前端**：新增 `backend/app/backup.py`：`POST /api/admin/backup`（模式 `MYSQLDUMP` / `SQL_EXPORT`）与 `POST /api/admin/backup/restore`（最近成功备份或指定 ID，按模式隔离恢复），仅管理员可写；管理员验收接口扩展备份校验和/错误/操作者与最近 5 次 `RESTORE_DRILL`。`AdminBackupTab.vue` 解除三个占位按钮，调用真实 API、刷新记录并展示恢复审计；真实浏览器点击验证并通过截图 [admin-backup.png](assets/admin-backup.png) 留证。
- **测试与材料**：新增后端真实 HTTP+MySQL 备份/恢复集成测试 `test_admin_backup_and_restore_drills`，后端 **10 passed**；`npm run build` 成功；复跑 B 的并发/乐观锁/隔离实验与 Q9 完整性检查；完成 [报告](report.md)、[验收对照](acceptance.md) 更新与 [答辩 PPT](../ppt/书循环-数据库系统综合实验答辩.pptx)。
- **AI real 真实联调（后续补充）**：在本机被忽略的 `backend/.env` 配置真实 DeepSeek key、`AI_MODE=real`、兼容接口和 `deepseek-flash` 后，通过真实 HTTP API（advice #7）和真实浏览器（advice #8）各完成一次成功估价。两次均 `mode=real`、`fallback=false`，返回区间/理由/置信度通过服务端校验并写入 `ai_advice`。证据：[ai_real_call.txt](evidence/phase5/ai_real_call.txt)、真实页面截图 [ai-price-advice-real.png](assets/ai-price-advice-real.png)。密钥、JWT 不写入证据。
- **自动化浏览器 E2E（后续补充）**：新增 [scripts/e2e_smoke.mjs](../scripts/e2e_smoke.mjs)，只用 Node.js 24 内置 `fetch`/`WebSocket` + 本机 Chrome DevTools Protocol，不依赖 Playwright/Puppeteer。2026-12-26 在本机运行 **11 checks passed**：买家 UI 登录→首页挂牌、AI 页生成 mock 建议并写入 `ai_advice #11`、管理员 UI 登录→备份页三按钮可用且显示 `backup_record`/恢复审计，页面无未捕获脚本错误。脚本自动启动并清理后端（仅子进程 `AI_MODE=mock`，不改 `.env`）、Vite 与 headless Chrome；日志与自动截图见 [phase6](evidence/phase6/)。

## 关键文件

| 类别 | 文件 |
|---|---|
| SQL | `db/06_dac.sql`、`db/09_backup_restore.sql` |
| 本地配置/授权 | `scripts/setup_dac.ps1`、`scripts/dac_demo.ps1`、`scripts/dac_demo.sql` |
| 备份/恢复 | `scripts/backup_tool.py`、`backup_db.ps1`、`backup_tables.ps1`、`restore_db.ps1`、`restore_tables.ps1`、`drill_delete_restore.ps1`、`run_sql_backup_demo.ps1`、`mysqlimport_demo.ps1` |
| 定时 | `scripts/register_backup_task.ps1`、`scripts/unregister_backup_task.ps1` |
| 后端 | `backend/app/backup.py`、`backend/app/admin.py`、`backend/app/main.py`、`backend/app/config.py`、`backend/tests/test_backend.py` |
| 前端 | `frontend/src/components/AdminBackupTab.vue`、`frontend/src/api/index.js`、`frontend/src/views/AdminView.vue`、`frontend/src/config/acceptance.js` |
| 文档 | `docs/report.md`、`docs/handoff-4.md`、`docs/security_matrix.md`、`docs/acceptance.md`、`docs/evidence/phase5/`、`docs/assets/admin-backup.png` |
| 示例环境 | `backend/.env.example`（仅占位，无真实密钥） |

## 如何启动 / 复跑

```powershell
# 仓库根目录；确保 MySQL 8 服务已启动，backend\.env 不存在时先从 .env.example 复制
pwsh -NoProfile -File scripts\setup_dac.ps1
.\backend\.venv\Scripts\python.exe scripts\prepare_backend.py

# 当前 main 的 B 过程脚本需要先在本地库重新执行（不要重跑种子）
Get-Content db\04_procedures.sql -Raw -Encoding UTF8 | mysql --login-path=local --default-character-set=utf8mb4

# 后端测试、前端构建
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
cd frontend; npm.cmd run build; cd ..

# 权限与备份自测（每次生成新 backup_record；导出文件进入被忽略的 backups/ 或 secure_file_priv）
pwsh -NoProfile -File scripts\dac_demo.ps1
pwsh -NoProfile -File scripts\backup_db.ps1 -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\restore_db.ps1 -BackupId <id> -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\backup_tables.ps1 -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\restore_tables.ps1 -BackupId <id> -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\drill_delete_restore.ps1 -BackupId <id> -LoginPath local -OperatorId 1

# 定时备份（本机已验证；需要时重新注册/注销）
pwsh -NoProfile -File scripts\register_backup_task.ps1
pwsh -NoProfile -File scripts\unregister_backup_task.ps1
```

启动前后端：

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
cd frontend; npm.cmd install; npm.cmd run dev   # http://127.0.0.1:5173
```

管理员 `2026000001` 登录后打开 `/admin?tab=backup` 可现场演示整库备份、SQL 表级导出与恢复最近成功备份。

## 本次复跑结果

- `pip check`：无损坏依赖。
- `python -m pytest backend\tests -q`：**10 passed in 15.67s**（含 D 新用例：管理员权限、非法/不存在输入、真实备份、两种隔离恢复、验收接口刷新与清理）。
- 当前 `db/04_procedures.sql` 刷新后，9 项既有测试 + 1 项 D 测试全部通过。
- `npm run build`：成功，Vite 8.4.6，仅有 chunk 大于 500 kB 的提示。
- `concurrency_claim.py` / `optimistic_lock_demo.py` / `isolation_demo.py`：全部 PASS；本次复跑与 `pip check`、pytest、构建、Q9 汇总见 [final_checks.txt](evidence/phase5/final_checks.txt)。
- Q9 三项完整性违规计数：0。
- DCL：4 个长期账号实际创建；`SHOW GRANTS`、允许操作与拒绝操作见 `docs/evidence/phase5/dac.txt`。
- 备份/恢复：SQL 表级 source=shadow=900 行且 checksum 1410429383 相同；全库隔离恢复 15 表 / 5058 行、4 视图 / 3 过程 / 4 触发器一致；delete→restore 240→237→240；mysqlimport 25→25 校验和一致。
- 真实浏览器 UI：管理员登录、备份页三按钮可用、SQL 导出成功提示、恢复演练“1 表 / 900 行”成功提示与刷新留痕通过，见 [ui_verification.md](evidence/phase5/ui_verification.md)。
- 真实 AI（后续补充）：`POST /api/ai/price-advice` 对 listing 832 返回 HTTP 200，`mode=real`、`fallback=false`、`model_name=deepseek-flash`；`ai_advice` 由 0 行增至 2 行（#7 区间 35.00/43.00/53.00，置信度 0.72；#8 区间 35.00/43.00/53.98，置信度 0.78），两行 `JSON_VALID=1`、`mode=real`、`fallback=false`。浏览器结果卡右上角显示“真实模型”，截图见 `docs/assets/ai-price-advice-real.png`。后续 E2E smoke 以 `AI_MODE=mock` 运行并新增 mock 留痕 #11（`model_name=mock-rule-v1`）；真实 #7/#8 不变，调试中产生的 #9/#10 已清理。

## 关键约束、遗留与交接说明

1. **不提交真实密钥**：本地 `backend/.env` 由 `setup_dac.ps1` 写入随机 DB/DCL 密码，`prepare_backend.py` 写 JWT 密钥；仓库只提交 `backend/.env.example`。备份 `.sql`、secure_dir 导出、`.venv`、`node_modules`、`dist` 均不进入 Git。
2. **恢复隔离性**：`restore_db.ps1` 只恢复到临时库 `bookcycle_restore_*` 并在校验后删除；`restore_tables.ps1` 只恢复影子表并删除；`drill_delete_restore.ps1` 只在 `bookcycle_drill_*` 副本删除数据。未覆盖本地 `bookcycle` 主库。`backup_record` 自引用运行日志不参与整库内容校验，其余 15 张表与对象数量全部比对。
3. **AI real 模式已实测，但演示仍默认 mock**：真实 DeepSeek 成功调用两次，结果见 [ai_real_call.txt](evidence/phase5/ai_real_call.txt)。`backend/.env` 不属于仓库交付，真实调用依赖现场网络、额度与有效 key；真实输出具有非确定性。`real` 不可达回退和配置缺失 503 已有测试，现场无网络时用 `AI_MODE=mock` 离线兜底。
4. **Workbench GUI（仍需桌面授权/人工操作）**：本机安装 Workbench 8.0，已实际使用其自带 `mysql.exe`/`mysqldump.exe`（8.0.34）；后续尝试通过桌面工具启动 GUI 时应用访问授权在等待期内未返回（`APP_ACCESS_TIMED_OUT`，见 [workbench_gui_attempt.txt](evidence/phase6/workbench_gui_attempt.txt)），所以没有进入 GUI、没有录入口令或 GUI 截图。验收所需客户端验证由服务器 8.0.35 `mysql`/`mysqlimport` 与 Workbench 自带 CLI 双证据覆盖；GUI 的 Data Export/Import 需在可授权的桌面会话手工补做。
5. **其它非阻塞差异**：图片仅 URL、不含二进制上传；自动化浏览器 E2E smoke 已补（[scripts/e2e_smoke.mjs](../scripts/e2e_smoke.mjs)，11 checks passed），但它是关键路径 smoke，不是 Playwright/Cypress 的全量 UI 回归，发布/预约/改价/并发/CSV 等多分支仍由 C/D 真实走查 + 后端 pytest 覆盖；本机 Windows 每日任务已注册为 `BookCycle-Daily-Backup`，须保持当前用户登录配置/`mysql_config_editor` login-path；跨机部署需重新运行 `register_backup_task.ps1`。本地 `cx_app` 具 schema 级 DML 权限（为兼容既有测试清理），生产上线可进一步按表收窄 DELETE。

## 最终提交检查

- [x] 在独立分支 `feat/final-delivery-D` 修改，A/B/C 原结构、阶段一数据、B 过程/接口契约未被推翻。
- [x] 仅新增/修改 D 所需 SQL、脚本、后端备份模块、前端备份页、测试、证据、报告与 PPT。
- [x] 无真实 `.env`、密钥、明文手机号或备份文件进入 Git（最终由 `git ls-files`/密钥扫描复核）。
- [x] S17—S20 有可执行脚本、真实输出、截图/接口证据，并已写入 21 项验收表和报告。
- [x] 后端 10 项、前端构建、并发/隔离、Q9、DCL、SQL/客户端恢复均通过。
- [x] 本地 `main` 合并 D 分支后工作区干净（合并与最终提交哈希见交付回复）。
