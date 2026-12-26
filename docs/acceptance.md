# S1—S21 验收对照

> 版本 v1.5（阶段四 C 端联调与演示，追加 DeepSeek 真实联调）
> C 的 Vue 3 主流程、S3/S6 页面、AI 估价、验收中心和浏览器走查已交付；2026-12-26 追加 DeepSeek real 真调成功。D 的 S17–S20、备份恢复、报告与 PPT 仍待完成。
> 维护：D 汇总，A/B/C 提供各自模块证据。  
> 执行顺序与主责以 [project_order.md](project_order.md) 为准。

## 1. 使用说明

- 证据必须是可复查的运行结果、截图、脚本输出或测试记录，不接受“口头说明”。
- 更新状态前先检查证据是否脱敏、是否能从空库复现、是否已在报告中对应说明。
- 状态建议使用：`待实现` → `进行中` → `待验收` → `已验收`。
- S4 是 S5—S7 的章节总项，S8 是 S9—S12 的章节总项，S18 是 S17 的操作方式补充；总项通过时子项也应有独立证据。
- P0 范围为 S1—S21；P1 的创新点不能替代基础验收点。
- 每棒结束前复跑上一棒 `handoff-X.md` 中的验证命令，并把本轮证据和遗留问题写入新的 `handoff-X.md`；未完成交棒条件不进入下一棒。

## 2. 验收总表

| 编号 | 踩分点 | 所属棒次 | 计划实现位置 | 计划证据 | 主责 | 复核 | 状态 |
|---|---|---|---|---|---|---|---|
| S1 | 创建基本表 | 第 1 棒 A | `db/01_tables.sql` | 16 张 BASE TABLE、20 个外键、5 个 CHECK、生成列已核对 | A | B、D | 待验收 |
| S2 | 导入数据 | 第 1 棒 A | `data/`、`db/07_seed.sql`、`backend/app/admin.py`、验收中心导入页 | CSV、CLI、逐表计数及管理员上传分类、课程、书目已实测，支持行号定位与整批回滚；C 页面已接入 `import` tab | A | B、D | 待验收（C 页面已接） |
| S3 | 数据查询 | 第 3 棒 C | `db/08_queries.sql`、`frontend/` 首页与数据洞察页 | A 已提供 JOIN、GROUP BY、子查询、EXISTS、窗口函数、分页样例；C 在页面上展示真实查询结果并实测 | C | A、B | 待验收 |
| S4 | 视图实验（总项） | 第 1 棒 A（S6 由 C 交付） | `db/03_views.sql`、`v_available_listing`、验收中心对象页 | S5/S7 本机证据已备；S6 查询页面已由 C 接入并走查 | A | C | 待验收 |
| S5 | 创建视图 | 第 1 棒 A | `db/03_views.sql` | 4 个视图创建成功；`SHOW FULL TABLES`/视图库存证据已记录 | A | D | 待验收 |
| S6 | 查询视图 | 第 3 棒 C | `v_public_listing`、`v_course_price_stats`、前台搜索/数据洞察页 | 首页搜索与数据洞察页实际查询视图，课程成交价统计、最低价榜单和分页已走查 | C | A、B | 待验收 |
| S7 | 更新视图 | 第 1 棒 A | `v_available_listing`、改价接口/我的挂牌页 | 通过视图改售价成功并回滚；`WITH CHECK OPTION` 拒绝改状态；C 改价入口携版本号并已实测 | A | B、C | 待验收 |
| S8 | 索引实验（总项） | 第 1 棒 A | `db/02_indexes.sql`、验收中心索引页 | S9—S12 的 `SHOW INDEX`/`EXPLAIN` 证据已齐 | A | D | 待验收 |
| S9 | 创建唯一索引 | 第 1 棒 A | `db/02_indexes.sql` / 建表脚本 | 学号、订单号、评价订单号、手机号指纹等唯一索引均有定义/核验 | A | D | 待验收 |
| S10 | 创建复合索引 | 第 1 棒 A | `db/02_indexes.sql` | `listing(status, campus, created_at)` 存在；EXPLAIN 实际选中 | A | B | 待验收 |
| S11 | 创建表时创建索引 | 第 1 棒 A | `db/01_tables.sql` | `book.idx_book_title` 建表内声明；多张表内唯一/普通索引已核对 | A | D | 待验收 |
| S12 | 创建 HASH 索引 | 第 1 棒 A | `db/01_tables.sql` / `db/02_indexes.sql` | MEMORY 表 + `ix_hot_keyword USING HASH`；`SHOW INDEX` 报告 HASH | A | D | 待验收 |
| S13 | 实体完整性 | 第 1 棒 A | 约束测试脚本、`db/01`、验收中心 | 重复主码/学号/指纹/评价被拒；非法售价、买家=卖家、非法评分被 CHECK 拒绝 | A | D | 待验收 |
| S14 | 参照完整性 | 第 1 棒 A | 外码、约束测试脚本 | 孤儿外键插入被拒、父记录删除受限、图片/收藏/用户角色级联删除探针通过 | A | D | 待验收 |
| S15 | 存储过程 | 第 2 棒 B | `db/04_procedures.sql`、`backend/app/orders.py` | 预约、幂等重试、冲突回滚、确认、取消、完成、超时释放和计数已实测 | B | A | 待验收 |
| S16 | 触发器 | 第 2 棒 B | `db/05_triggers.sql`、`backend/tests/test_backend.py` | 订单事件和操作者、非法评价拦截、改价前后值均有断言 | B | A | 待验收 |
| S17 | SQL 语句备份与恢复 | 第 4 棒 D | `scripts/backup_tables.*`、恢复脚本、管理员按钮 | `SELECT ... INTO OUTFILE` 成功；影子表恢复后行数和关键字段一致 | D | C、A | 待实现 |
| S18 | 定时备份或按钮备份 | 第 4 棒 D | 管理端按钮、任务计划程序/cron、`backup_record` | 按钮触发备份；定时任务运行记录；备份状态和校验和可查 | D | C | 待实现 |
| S19 | 客户端工具备份与恢复 | 第 4 棒 D | `scripts/backup_db.*`、`restore_db.*`、Workbench | `mysqldump` 整库/单表备份，`mysql`/`mysqlimport` 恢复；Workbench 演练截图 | D | A | 待实现 |
| S20 | 自主存取控制 | 第 4 棒 D | `db/06_dac.sql`、`scripts/dac_demo.sql` | 最小权限账号、`GRANT`/`WITH GRANT OPTION`/`REVOKE`；越权查询失败证据 | D | A | 待实现 |
| S21 | 并发控制 | 第 2 棒 B（C 页面入口） | `scripts/concurrency_claim.py`、`optimistic_lock_demo.py`、`isolation_demo.py`、验收中心并发实验 | 双买家一成一败、同键仅一单、同版本仅改价一次。四项隔离实验含脏读阻止及对照；C 页面已可实际触发并清理 | B | A | 待验收 |

### 阶段三后端证据（2026-12-26）

- [B 的交接记录](handoff-2.md) 和 [API 手册](api.md) 提供复跑步骤与已知差异。
- [复核和计数](evidence/phase3/handoff-1-recheck.txt) · [接口测试](evidence/phase3/backend.txt) · [并发和改价](evidence/phase3/s21-concurrency.txt) · [隔离实验](evidence/phase3/s21-isolation.txt)

### 阶段四 C 端联调与演示证据（2026-12-26）

- [C 的交接记录](handoff-3.md) 给出启动步骤、demo 脚本、验证命令、截图位置和已知问题。
- [浏览器走查与缺陷修复](evidence/phase4/ui-verification.md)：覆盖登录、搜索筛选、发布、改价、收藏、预约、确认、完成、评价、AI 估价、S3/S6、验收中心、CSV 导入、S21 并发演示、审计员只读和异常路径。
- C 补齐了 `/api/ai/price-advice` 和 `ai_advice` 留痕：`AI_MODE=mock` 可独立演示；`real` 模式优先 `LLM_API_KEY`，未填写时读取本机环境变量 `DEEPSEEK_API_KEY`；调用/格式失败回退规则，缺少真实模式配置则明确报 503。2026-12-26 以 `deepseek-flash` / `price-v2` 完成真实调用：列表 #832 返回建议价 ¥43.00、区间 ¥37.50—¥50.00、置信度 72%，`fallback=false`、`provider=deepseek`。详见 [AI 真实联调记录](evidence/phase4/ai-live-deepseek.md)。
- `pytest backend\tests -q` 现有 11 项通过（新增 real provider 成功路径与 DeepSeek 环境变量配置测试），`npm run build` 通过；复跑输出见 [verification.txt](evidence/phase4/verification.txt)。
- 界面截图：[首页](assets/home-browse.png) · [数据洞察](assets/insights-overview.png) · [图表](assets/insights-charts.png) · [AI 估价 mock](assets/ai-price-advice.png) · [AI 估价 DeepSeek](assets/ai-price-advice-deepseek.png) · [发布](assets/publish-form.png) · [订单详情](assets/order-detail-pending.png) · [验收总览](assets/admin-overview.png) · [并发演示](assets/admin-concurrency.png)。

### 阶段二实际证据（2026-12-26）

- 综合说明：[verification.md](verification.md)。
- 证据目录：[docs/evidence/phase2/](evidence/phase2/)：`schema_inventory.txt`、`s2_import.txt`、`s2_import_validation.txt`、`views.txt`、`indexes.txt`、`entity_integrity.txt`、`constraints_transactions.txt`、`referential_integrity.txt`、`procedures_triggers.txt`、`queries_output.txt`、`final_state.txt`。
- 第 1 棒交棒记录：[handoff-1.md](handoff-1.md)。
- 阶段一的预检与数据生成证据仍保留在 [preflight.md](preflight.md) 和 [docs/evidence/phase1/](evidence/phase1/)；它们不是 S17—S20 的正式验收。

## 3. 重点验收判定标准

### S4—S7 视图

- `v_available_listing` 必须为单表可更新视图，并带 `WITH CHECK OPTION`。
- 通过视图成功更新售价；试图通过视图把状态改为不可售时被拒绝。
- `v_public_listing` 不得包含手机号密文、指纹、学号、密码哈希。
- `v_course_price_stats` 至少可按课程和成色返回样本数、均价、最低价、最高价。

### S8—S12 索引

- 唯一索引、复合索引和建表时声明的索引有明确的 `SHOW INDEX` 或建表定义证据。
- InnoDB 表不宣称使用真正的 HASH 索引；HASH 索引只在 `hot_keyword_cache` 这个 MEMORY 表中演示。
- 复合索引需配合首页筛选查询，说明最左前缀或查询计划。

### S13—S14 完整性

- 实体完整性至少覆盖：主码重复、学号重复、非法价格、买家等于卖家、重复评价、非法评分。
- 参照完整性至少覆盖：删除被引用的书目/挂牌失败、插入不存在的用户/课程外键失败、收藏或图片随挂牌级联删除。

### S15—S16 存储过程与触发器

- 预约存储过程需在事务内锁定挂牌并在失败时回滚；幂等键重复调用返回同一订单。
- 订单插入和有效状态变化自动产生事件；事件记录操作者和时间。
- 评价触发器拒绝未完成订单评价、非买家评价或与订单卖家不一致的被评价人。
- 改价审计需包含旧值和新值，且触发器不修改业务结果。

### S17—S19 备份恢复

- SQL 表级备份需遵守 `@@secure_file_priv`；无权限时记录环境限制并采用可行的降级方案。
- 恢复后比对行数、关键字段和校验和，保留恢复前后对照。
- 客户端备份需使用 `--single-transaction --routines --triggers --events` 或其等价参数，并实际恢复。
- 定期任务需要有运行成功的日志或截图；按钮备份需记录操作人。

### S20 权限

- 应用账号查询未授权表/字段应失败；AI 账号不能读取完整用户表；报表账号不能修改业务数据。
- `GRANT OPTION` 与 `REVOKE` 演示要保留授权前后和失败结果。
- root 仅用于建库、授权和验收，不作为应用连接账号。

### S21 并发

- 双连接在同一挂牌上预约：只有一个新订单成功，另一个得到明确错误；最终订单数正确。
- 同一幂等键重试：不新增订单，返回同一订单信息。
- 两个连接读取相同版本号并先后改价：仅一个提交成功，另一个失败或提示刷新。
- 隔离级别实验记录事务号、每一步 SQL 和结果，并解释事务隔离、行锁和唯一约束各自的作用。

## 4. 交付物检查清单

| 交付物 | 计划位置 | 当前状态 |
|---|---|---|
| 建表、索引、视图、种子、查询、过程、触发器、DAC 脚本 | `db/` | 01—05、07、08 已交付并通过 SQL 层核验；06 DAC、09 备份恢复仍待实现 |
| 种子 CSV 与导入接口 | `data/`、`backend/` | 全量 CLI 和管理员目录 CSV 上传已实测 |
| SQL 备份恢复与客户端备份恢复脚本 | `scripts/` | 待实现 |
| 并发、乐观锁、隔离级别实验 | `scripts/`、`db/04` | 双连接实验已实测，证据归入 `evidence/phase3/` |
| 需求、ER、数据字典、报告 | `docs/` | 需求/ER/数据字典已有设计稿，报告待写 |
| 应用系统 | `backend/`、`frontend/` | 后端主流程和 C 的 Vue 3 前端已联调；S3/S6、AI、验收中心、并发演示可用；D 的 DAC/备份恢复仍待 |
| 第 1—4 棒交棒记录 | `docs/handoff-1.md`—`handoff-4.md` | 第 1、2、3 棒已填写；第 4 棒待 D |
| 四套验收证据与演示材料 | `docs/`、`ppt/` | 数据库和后端证据已归档；C 页面走查、截图和说明在 `evidence/phase4/` 与 `assets/`；D 的备份、DAC、报告、PPT 待补 |
| 答辩 PPT | `ppt/` | 待制作 |
| 后端/前端环境变量示例，无真实密钥 | `backend/.env.example`、`frontend/.env.example` | 已建立 |
| 本地/共享/最终演示环境 | 见 `environment.md` | 本地环境已实际预检通过；共享/最终演示环境待配置 |

## 5. 证据归档规范

- 每项证据标注：编号、命令或页面路径、执行账号、数据库版本、日期、执行结果。
- 截图使用 `docs/assets/` 下的稳定文件名，并在本表或报告中断言对应关系。
- 保留失败场景的证据；失败证明和成功结果同样重要。
- 数据库备份、完整日志和含敏感信息的原始数据不提交仓库，只提交脱敏后的关键证据。
- 本表状态变更时必须同时更新证据链接或报告章节，避免出现“状态完成但找不到证据”。
- 交棒证据写入 `docs/handoff-X.md`，并注明下一棒需要复跑的验证命令。

## 6. 最后复核

- [ ] S1—S21 全部有证据且报告中有对应说明。
- [ ] 四个成员都能说明自己的验收点和复核点。
- [ ] `docs/handoff-1.md`—`handoff-4.md` 已填写并通过下一棒复跑验证。
- [ ] 现场演示环境有离线数据库备份、录屏和关键查询截图。
- [ ] 四个人的本地 MySQL 都能用同一套 `db/` 脚本重建 `bookcycle`。
- [ ] 仓库只有 `.env.example`，没有真实 `.env`、`backend/.env`、`frontend/.env.local` 或 AI key。
- [ ] 共享库或最终演示机已验证 mock 与 real 两种 AI 模式（至少 mock 可兜底）。
- [ ] 报告中的分工与 [division.md](division.md) 和 [project_order.md](project_order.md) 一致。
- [ ] 所有链接、截图和脚本路径在最终提交前已检查。
