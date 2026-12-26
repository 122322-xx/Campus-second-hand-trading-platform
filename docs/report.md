# 书循环——校园二手教材预约与循环平台

## 数据库系统综合实验报告

> 四人组项目 · 吴小龙（A）· 孙明杰（B）· 袁毅（C）· 颜福洪（D）· 2026-12-26
> 运行基线：MySQL 8.0.35、Python 3.12.10、Node.js 24.16.0、Vue 3 + Vite、FastAPI
> 交付分支：`feat/final-delivery-D`，合并目标：本地 `main`。
> 说明：本报告按 A/B/C/D 四棒角色记录分工；A 吴小龙、B 孙明杰、C 袁毅、D 颜福洪已确认，见 [四人分工与协作约定](division.md)。

## 摘要

“书循环”是面向校园二手教材的线上预约、线下见面交易平台，不接入真实支付。系统围绕“教材可循环、同一挂牌不超卖、交易可追溯、权限与恢复可验证”设计：数据库使用 16 张表、4 个视图、3 个存储过程、4 个触发器；后端提供认证、RBAC、发布、搜索、预约、确认、完成、评价与 AI 估价；前端把主流程、统计视图和验收中心做成可操作页面。第 4 棒 D 补齐了最小权限账号、SQL 表级导出、`mysqldump`/`mysql`/`mysqlimport` 客户端恢复、Windows 任务计划、管理员备份按钮与恢复演练证据。最终复跑后端 **10 passed**，前端生产构建成功，三项完整性检查均为 0；随后用本机真实 DeepSeek 配置完成 AI real 模式两次成功联调（API 与浏览器各一次，`fallback=false`，留痕 #7/#8）。后续又补充无第三方依赖的 Chrome CDP 自动化 E2E smoke，**11 项检查全部通过**（登录、首页、AI mock、管理员备份页）。

## 1. 背景、痛点与目标

教材每学期更换，低年级学生购买新书成本高，高年级旧书又常闲置。线下群聊交易存在信息分散、重复预约、价格不透明、交易记录缺失和权限混乱等问题。项目目标：

1. 建立可检索、可发布、可预约、可确认、可完成和可评价的教材循环流程；
2. 用数据库约束、事务、行锁、幂等键与版本号保证一致性；
3. 对密码、手机号和审计信息做最小暴露与不可逆/可验证保护；
4. 让实验点 S1—S21 都能从脚本、API、页面和证据中复查；
5. 具备可执行的最小权限、备份、恢复和定时运行能力。

## 2. 系统架构

```text
浏览器
  └─ Vue 3 + Vite + Element Plus + ECharts
       └─ Axios Bearer JWT → FastAPI
            ├─ auth / catalog / listings / orders / admin / backup / ai
            ├─ Pydantic 校验、RBAC、错误映射、请求级事务（READ COMMITTED）
            └─ cx_app → MySQL 8.0.35 bookcycle
                           ├─ 16 表 / 4 视图 / 3 过程 / 4 触发器
                           ├─ root + 受控脚本：DCL、SQL 导出、mysqldump、恢复演练
                           └─ Windows 任务计划：每日整库备份
```

- 前后端职责分离：前端只持有公开 API 地址和用户 JWT；数据库密文、AI key、备份 login-path 均留在后端/本机。
- 应用运行账号是 `cx_app`，不是 root；授权范围与越权失败证据见 [security_matrix.md](security_matrix.md)。
- 备份通过管理员 API `/api/admin/backup` 与 `/api/admin/backup/restore` 受控调用本机脚本，不接受浏览器传入任意文件路径或 SQL。

## 3. 需求范围与关键业务规则

- 学生：登录/注册、搜索筛选、查看详情、收藏、发布、我的挂牌、预约、订单、评价、个人资料、AI 估价。
- 管理员：分类/课程/书目 CSV 导入、过期预约处理、对象/索引/审计/事件查看、并发实验、备份与恢复演练。
- 审计员：只读查询与验收查看，不显示写操作。
- 核心规则：同一挂牌同时最多一个有效订单；买家不能是卖家；挂牌售价不超过原价且大于 0；评价仅允许已完成订单的买家提交并指向订单卖家；改价写前后值审计；过期预约释放挂牌。

## 4. 数据库设计

### 4.1 概念结构

![书循环 ER 图](assets/er.png)

16 个实体覆盖：用户与角色（`student_user`、`sys_role`、`user_role`）、书目目录（`category`、`course`、`book`）、挂牌与互动（`listing`、`listing_photo`、`favorite`）、交易与评价（`trade_order`、`order_event`、`review`）、AI 与运维（`ai_advice`、`operation_audit`、`backup_record`、`hot_keyword_cache`）。

### 4.2 逻辑结构、约束与索引

- 16 张 BASE TABLE；20 个外键、5 个 CHECK、主码/唯一索引与复合索引齐备。
- `trade_order.active_listing_id` 是 STORED 生成列：仅 RESERVED/CONFIRMED/COMPLETED 取 `listing_id`，其他状态为 NULL；唯一索引 `uq_active_order_listing` 在数据库层保证一条挂牌至多一个有效订单。
- 常用复合索引如 `listing(status, campus, created_at)`；`book.idx_book_title` 在 CREATE TABLE 内声明；`hot_keyword_cache` 为 MEMORY 引擎并使用 HASH 索引，示例了不同存储引擎和索引结构。
- 唯一约束覆盖学号、手机号 HMAC 指纹、ISBN、课程代码、订单号、评价订单等；外键执行 RESTRICT/CASCADE 的差异化删除策略。

### 4.3 视图、存储过程与触发器

- 4 个视图：`v_available_listing`（可更新、WITH CHECK OPTION）、`v_public_listing`、`v_course_price_stats`、`v_ai_price_sample`。报表与 AI 只读取需要的公开/聚合/脱敏列。
- 3 个存储过程：`sp_claim_listing` 在事务中锁挂牌并创建预约；`sp_change_order_status` 执行确认/取消/完成等状态迁移；`sp_expire_reservations` 释放超时预约。重复幂等键返回同一订单，不新增订单。
- 4 个触发器：`trg_order_event_after_insert`、`trg_order_event_after_update` 记录订单事件与操作者；`trg_review_before_insert` 校验完成状态及买卖双方匹配；`trg_listing_price_audit` 写改价前后值。

完整字段与删除策略见 [data_dictionary.md](data_dictionary.md)、[er.md](er.md)。

## 5. 数据准备与安全存储

- 阶段一由 `scripts/generate_demo_data.py` 生成 10 份 UTF-8 CSV 及 manifest，固定种子可复现；演示数据全部为合成数据。
- 代表性基线与恢复核对计数：学生 240、角色关联 243、书目 320、课程 25、分类 10、挂牌 900、图片 525、收藏 1100、订单 725、订单事件 725、评价 240。
- 密码使用 Argon2id 哈希；手机号使用 AES-256-GCM 加密，同时保存 HMAC-SHA256 指纹与脱敏尾号，不保存明文手机号。
- 阶段一的 CLI 导入与管理员分类/课程/书目 CSV 上传均有证据；CSV 错误可按行号定位并整批回滚。

## 6. 核心功能与业务流程

1. **发布与搜索**：卖家选择书目、成色、原价/售价、校区和描述；首页按关键词、分类、课程、校区、价格筛选，写入热词缓存。
2. **预约**：买家提交幂等键；后端 `sp_claim_listing` 在事务内锁定挂牌、检查状态和买卖身份并写入订单与事件。双买家并发只有一个新订单成功，同键重试返回原订单。
3. **确认/取消/完成**：卖家确认，买家或相关方按状态机完成；超时任务释放挂牌。订单版本号同时支持乐观锁检查。
4. **评价**：仅已完成订单的买家可评价，触发器校验订单状态与参与者。
5. **改价**：卖家携带 version 改价；同版本两个请求只能一个成功，触发器记旧值/新值审计。
6. **数据洞察与 AI 估价**：报表读取 `v_course_price_stats` / `v_public_listing`；AI 默认 `AI_MODE=mock`，读取 `v_ai_price_sample`，返回区间、理由、置信度并写入 `ai_advice`。2026-12-26 使用真实 DeepSeek 配置（模型名 `deepseek-flash`）完成 real 模式联调：API 调用返回 HTTP 200、`mode=real`、`fallback=false`、建议区间 35.00—53.00 元（留痕 #7）；浏览器页面选择同一挂牌并点击“生成估价建议”显示“真实模型”，建议 35.00/43.00/53.98 元、置信度 78%（留痕 #8）。真实 provider 失败、超时、格式/校验错误时回退规则；详细证据见 [ai_real_call.txt](evidence/phase5/ai_real_call.txt)。
7. **验收中心**：管理员从页面查看对象/索引/审计/事件、导入 CSV、触发 S21 并发实验，并操作备份与恢复演练。

## 7. 自主存取控制（D / S20）

详见 [security_matrix.md](security_matrix.md) 与 [dac.txt](evidence/phase5/dac.txt)。

| 账号 | 权限范围 | 允许 | 典型拒绝 |
|---|---|---|---|
| `cx_app` | `bookcycle.*` SELECT/INSERT/UPDATE/DELETE/EXECUTE | 业务查询、存储过程、测试清理 | CREATE TABLE、读 mysql.user、GRANT（1142） |
| `cx_ai_reader` | 仅 `v_ai_price_sample` SELECT | 读 820 条脱敏样本 | 读 `student_user`（1142） |
| `cx_report_reader` | 仅两个公开/聚合视图 SELECT | 读报表视图 | UPDATE listing（1142） |
| `cx_backup` | SELECT/LOCK TABLES/SHOW VIEW/TRIGGER/EVENT + SHOW_ROUTINE | mysqldump 全库客户端备份 | DELETE favorite（1142） |

实时验证了管理员对临时委托账号授予 `WITH GRANT OPTION`、委托账号转授、被授账号读取、管理员 `REVOKE`、被授账号再次读取失败（1044），随后清理临时账号。生产账号本身不持有转授权。

## 8. 备份与恢复（D / S17—S19）

### 8.1 SQL 语句级备份与影子表恢复

- `scripts/backup_tables.ps1` / `backup_tool.py` 在 `@@secure_file_priv` 下创建 `bookcycle_backup`，执行 `SELECT ... INTO OUTFILE` 导出 `listing` 12 个数据列，并写 SHA-256 与 `backup_record`。
- `scripts/restore_tables.ps1` 将 TSV `LOAD DATA INFILE ... REPLACE` 到 `listing_shadow_verify`，对比 `COUNT(*)` 与 `CHECKSUM TABLE` 后删除影子表。
- 模板实验 [09_backup_restore.sql](../db/09_backup_restore.sql) 由 `run_sql_backup_demo.ps1` 替换唯一文件路径后执行。实测源表与影子表均为 **900 行**、校验和均为 **1410429383**。证据：[sql_backup_demo.txt](evidence/phase5/sql_backup_demo.txt)、[cli_backup_restore.txt](evidence/phase5/cli_backup_restore.txt)。

### 8.2 整库客户端备份、隔离恢复与真实删除恢复

- `scripts/backup_db.ps1` 调用 `mysqldump --single-transaction --routines --triggers --events --no-tablespaces --set-gtid-purged=OFF --hex-blob`，生成 `.sql`、SHA-256，并在 `backup_record` 写 RUNNING→SUCCESS（异常则 FAILED）。
- `scripts/restore_db.ps1` 先校验记录状态、文件名白名单与 SHA-256，再恢复到临时库 `bookcycle_restore_*`；逐表比对行数和 `CHECKSUM TABLE`，并核对 4 视图、3 过程、4 触发器，最后自动删除临时库。实测 **15 张稳定表、5058 行**一致（证据中的 #8/#24）。`backup_record` 自身是备份运行日志，dump 时该行仍是 RUNNING、结束后变 SUCCESS，因此不把该自引用日志表纳入内容校验并在结果中显式列出。
- `scripts/drill_delete_restore.ps1` 在隔离副本中真实删除 `review` 最后 3 行：240→237，校验和 1629226226→2706054377；丢弃副本后由同一 dump 重新恢复为 240 行并回到校验和 1629226226。证据：[cli_backup_restore.txt](evidence/phase5/cli_backup_restore.txt) 命令3。
- `mysqlimport_demo.ps1` 用 `mysqlimport --local --replace` 将 `course.tsv` 导入隔离副本 `course` 表，25 行、校验和 852426067 与源一致；`local_infile` 原值 0 并在结束时恢复为 0。证据：[mysqlimport.txt](evidence/phase5/mysqlimport.txt)。
- 另用 **MySQL Workbench 8.0 自带客户端** `mysql.exe`/`mysqldump.exe`（8.0.34）通过同一 login-path 完成备份 #11 与隔离恢复，`ok=true`，证据：[workbench_client.txt](evidence/phase5/workbench_client.txt)。本机未在 Workbench GUI 中录入口令或制作 GUI 截图，见第 11 节。

### 8.3 定时任务与管理员按钮

- `scripts/register_backup_task.ps1` 注册 Windows 每日任务 `BookCycle-Daily-Backup`，每天 23:30 调用 `backup_db.ps1 -LoginPath local -OperatorId 1`；实际通过 `Start-ScheduledTask` 运行一次，`LastTaskResult=0`，对应 `backup_record #7`。证据：[scheduled_task.txt](evidence/phase5/scheduled_task.txt)。可用 `unregister_backup_task.ps1` 注销。
- 验收中心“备份与恢复”页三个按钮已解除占位并调用真实接口。浏览器实测点击“表级 SQL 导出”得到成功提示与记录 #10；点击“恢复最近成功备份”得到“核对 1 张表、900 行”，写入审计 #27。截图：[admin-backup.png](assets/admin-backup.png)，走查：[ui_verification.md](evidence/phase5/ui_verification.md)。

### 8.4 关键脚本与接口

| 类型 | 位置 |
|---|---|
| DCL / 授权链 | `db/06_dac.sql`、`scripts/setup_dac.ps1`、`scripts/dac_demo.ps1`、`scripts/dac_demo.sql` |
| SQL 备份/影子恢复 | `db/09_backup_restore.sql`、`scripts/backup_tables.ps1`、`scripts/restore_tables.ps1`、`scripts/run_sql_backup_demo.ps1` |
| 客户端备份/恢复 | `scripts/backup_db.ps1`、`scripts/restore_db.ps1`、`scripts/drill_delete_restore.ps1`、`scripts/mysqlimport_demo.ps1` |
| 定时任务 | `scripts/register_backup_task.ps1`、`scripts/unregister_backup_task.ps1` |
| 公共实现 | `scripts/backup_tool.py`（标准库；不含口令，不接收浏览器路径） |
| 后端与前端 | `backend/app/backup.py`、`backend/app/admin.py`、`frontend/src/components/AdminBackupTab.vue`、`frontend/src/api/index.js` |

## 9. 测试与验收结果

- 后端：`pytest backend/tests -q` → **10 passed in 15.67s**（9 项既有 + D 新增真实备份/恢复 API 1 项）。D 先重跑了当前 `main` 的 `db/04_procedures.sql`，再跑当前 B 套件。
- 前端：`npm run build` 成功（Vite 8.4.6；仅 chunk 体积提示）。真实浏览器中管理员登录、备份页加载、SQL 导出、影子恢复、刷新留痕通过。
- 自动化浏览器 E2E（后续补充）：`node scripts/e2e_smoke.mjs --output docs/evidence/phase6/e2e_smoke.txt` → **11 checks passed; failed=0**。脚本只用 Node.js 24.16.0 内置 `fetch`/`WebSocket` + 本机 Chrome 159.0.8154.113 DevTools Protocol；自动启动并在结束时清理 uvicorn、Vite、headless Chrome。真实浏览器断言：买家 UI 登录并显示数据库挂牌、AI 页生成 mock 建议并写入 `ai_advice #11`、管理员 UI 登录后备份页三按钮全部可用且显示 `backup_record`/恢复审计、页面无未捕获脚本错误。日志见 [e2e_smoke.txt](evidence/phase6/e2e_smoke.txt)，自动截图见 [e2e-admin-backup.png](evidence/phase6/e2e-admin-backup.png)。本次后端子进程仅覆盖 `AI_MODE=mock`，不修改本机 `.env`。
- 真实 AI：本机 `AI_MODE=real`，DeepSeek 兼容接口返回成功；API 与浏览器两次调用均为 `mode=real`、`fallback=false`，`ai_advice` #7/#8 的 `model_name=deepseek-flash`、JSON 合法，建议区间与理由通过服务端校验。浏览器真实结果截图见 [ai-price-advice-real.png](assets/ai-price-advice-real.png)，API/UI/数据库证据见 [ai_real_call.txt](evidence/phase5/ai_real_call.txt)。
- S21 复跑：`concurrency_claim.py` PASS（不同买家一成一败、同键重试同订单）；`optimistic_lock_demo.py` PASS（同版本仅一个改价成功，含改价审计）；`isolation_demo.py` PASS（READ COMMITTED 四类实验及 READ UNCOMMITTED 对照）。
- 数据完整性：Q9 的 `active_order_conflict`、`listing_status_mismatch`、`review_order_mismatch` 三项违规计数均为 **0**。
- 最终种子计数仍为：listing 900、trade_order 725、order_event 725、student_user 240、book 320、review 240。
- S1—S21 的逐项状态、证据和验收标准见 [acceptance.md](acceptance.md)；D 的主交付证据在 [evidence/phase5/](evidence/phase5/)，后续自动化与 GUI 尝试记录在 [evidence/phase6/](evidence/phase6/)。

## 10. 四人分工与协作

| 角色 | 主要交付 | 验收职责 | 复核职责 |
|---|---|---|---|
| A · 吴小龙 · 数据库地基 | 需求/ER/数据字典、16 表、索引、视图、种子数据、基础查询、阶段一手工证据 | S1、S2、S4、S5、S7、S8—S14 | 孙明杰的过程/触发器/并发脚本表结构；袁毅的视图真实查询；颜福洪的权限与备份不破坏约束 |
| B · 孙明杰 · 后端与数据库特性 | FastAPI、JWT/RBAC、订单与幂等、Argon2id/AES-GCM/HMAC、3 过程、4 触发器、AI 接口、并发/隔离实验 | S15、S16、S21 | 吴小龙的表结构满足特性；袁毅的请求符合 API；颜福洪的导入/备份/密钥处理 |
| C · 袁毅 · 前端与演示 | Vue 3 全流程页面、统计图表、AI 估价、验收中心、并发演示与截图、demo 步骤 | S3、S6 | 孙明杰的接口与错误提示；吴小龙的视图结果；颜福洪的截图证据脱敏 |
| D · 颜福洪 · 安全、备份与材料 | 种子 CSV、正式 DCL、SQL/客户端备份恢复、定时任务、S17—S20 证据、报告、PPT、最终提交检查 | S17—S20 | 吴小龙的约束与设计一致；孙明杰的密钥与权限；袁毅的演示复现；全局环境变量与 Git 干净 |

协作按 A→B→C→D 接力；A/B/C 的提交均已在 `main`，D 从 `main@80d71b3` 新建独立分支完成。各人本地只保留被忽略的 `.env`，仓库不提交真实密钥、导出文件或完整日志。

## 11. 已知限制与后续改进

1. **AI real 模式的验证范围**：已在本机用真实 DeepSeek provider 成功联调两次并落库；真实模型输出具有非确定性，且依赖外部网络、额度与有效 key，所以正式演示默认仍用 mock 与规则回退，切到 real 需要现场配置 `AI_MODE=real` 和本机 `backend/.env` 中的三项 `LLM_*`。密钥不进入仓库与证据文件。
2. **图片**：目前只接受 HTTP(S) 图片地址，不含二进制上传、压缩或 CDN；不属于 P0。
3. **浏览器自动化的覆盖范围**：已补关键路径自动化 smoke（[scripts/e2e_smoke.mjs](../scripts/e2e_smoke.mjs)，真实 Chrome，11 checks passed），所以“仓库没有自动浏览器 E2E”不再是当前状态。它不依赖 Playwright/Cypress，当前只覆盖登录→首页、AI mock 估价、管理员备份页三类关键路径；发布、预约、改价、并发演示、CSV 导入等全部分支仍由 C/D 真实浏览器手工走查 + 后端 pytest 覆盖，不等同于全量 UI 回归。
4. **MySQL Workbench GUI**：本机安装 8.0，自带的 `mysql.exe`/`mysqldump.exe` 已完成真实备份与隔离恢复；后续尝试通过桌面工具启动 GUI 时，应用访问授权在等待期内未返回（`APP_ACCESS_TIMED_OUT`，见 [workbench_gui_attempt.txt](evidence/phase6/workbench_gui_attempt.txt)），因此仍未进入 GUI、没有输入口令或执行 Data Export/Import，也没有 GUI 截图。可复现证据以 CLI 为准；补齐这一项需要在可授权的桌面会话中人工操作并截图。
5. **备份日志自引用**：整库恢复校验排除 `backup_record` 的内容，因为本次备份记录自身在 dump 阶段为 RUNNING、完成后为 SUCCESS；其余 15 张稳定表全部校验并通过。
6. **生产性安全**：本机备份与 login-path 面向课程演示，备份文件含密码哈希/手机号密文，必须保持忽略和脱敏；上线应增加加密、异地轮换、保留策略及按表收窄 `cx_app` 的 DELETE。
7. **跨机与共享库部署**：完整重建、每日备份任务和真实 AI 只在本机 Windows 验证；没有第二台电脑或共享 MySQL 可用于实测，因此其他三台机器的本地重建、共享库联调和跨机调度仍未验证，需要在对应环境重新安装依赖、配置被忽略的环境变量并运行注册脚本。

## 12. 总结

项目把数据库课程的核心知识落在一个完整业务闭环中：用 ER/数据字典建模，以约束和索引守底，以过程/触发器/事务/幂等/版本号处理并发，以视图和聚合支持查询与 AI，以 DAC 和真实备份恢复证明可运维性。A/B/C 的业务与界面成果保持可用，D 补齐了 S17—S20 及最终材料；所有关键结果均有脚本或截图可复查，最终演示可使用本机 mock AI、真实 MySQL 与验收中心完成。

## 附：快速启动与复跑

```powershell
# 1) 申请本机 DB/DCL 口令（只写 backend\.env，不打印）；再补 JWT/手机号密钥
pwsh -NoProfile -File scripts\setup_dac.ps1
.\backend\.venv\Scripts\python.exe scripts\prepare_backend.py

# 2) 从当前 main 的 SQL 重建对象（已有数据时不要重跑 07 种子；空库按 handoff-1）
Get-Content db\04_procedures.sql -Raw -Encoding UTF8 | mysql --login-path=local --default-character-set=utf8mb4

# 3) 后端、前端
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
cd frontend; npm.cmd run dev

# 4) D 自测
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -q
cd frontend; npm.cmd run build; cd ..
pwsh -NoProfile -File scripts\dac_demo.ps1
pwsh -NoProfile -File scripts\backup_db.ps1 -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\restore_db.ps1 -BackupId <id> -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\backup_tables.ps1 -LoginPath local -OperatorId 1
pwsh -NoProfile -File scripts\restore_tables.ps1 -BackupId <id> -LoginPath local -OperatorId 1
```

> 完整备份文件、含口令的 `.env`、Python `.venv`、`node_modules` 和前端 `dist` 均为本机运行产物，不进入 Git。备份恢复操作只在临时库或影子表验证，不覆盖本地 `bookcycle` 主库。
