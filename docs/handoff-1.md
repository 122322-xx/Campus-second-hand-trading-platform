# 第 1 棒交棒记录（A：数据库地基）

> 后续状态（D 最终收口）：本文件是 A 交付时的记录；其中“S17—S20 未实现”等缺口已由 [handoff-4](handoff-4.md) 补齐，最终验收见 [acceptance](acceptance.md)。

## 基本信息

- 棒次：第 1 棒（执行人：A）
- 执行人：A（数据库主责；阶段二开发记录）
- 日期：2026-12-26
- 对应顺序表：[四棒接力顺序表](project_order.md)

## 本棒完成了什么

- 完成 `db/01_tables.sql`：创建 `bookcycle`、16 张基础表（13 张业务/权限表 + 3 张支撑表）、主键、20 个外键、5 个 CHECK 约束，以及 `trade_order.active_listing_id` 存储生成列。
- 完成 `db/02_indexes.sql`：显式唯一索引、`listing(status, campus, created_at)` 复合索引、`hot_keyword_cache` 的 MEMORY HASH 索引；`book.idx_book_title` 在 CREATE TABLE 中声明。
- 完成 `db/03_views.sql`：可更新视图 `v_available_listing`、公开视图 `v_public_listing`、课程成色价格统计 `v_course_price_stats`、只读样本视图 `v_ai_price_sample`。
- 完成 `db/07_seed.sql` 与 `scripts/import_csv.py`：导入 D 阶段一生成的 10 个 CSV、把手机号十六进制密文转为二进制、解析角色码、校验导入计数。
- 完成 `db/08_queries.sql`：查询、汇总、索引使用、完整性核对和数据查询样例。
- 按阶段二任务要求先交付 `db/04_procedures.sql`、`db/05_triggers.sql` 的 SQL 层（正式棒次仍为 B；B 负责 FastAPI 接口、认证、并发实验和应用层验收）。
- 验证通过：16 张表、4 个视图、3 个存储过程、4 个触发器、20 个外键、5 个 CHECK 约束；S2 导入计数与 CSV 一致；S7 视图更新/回滚、S9—S14 的索引与完整性测试均有证据。

## 如何启动 / 运行

- 环境要求：Windows 本机 MySQL 8.0.35，已配置 `mysql --login-path=local`；Python 3.12。阶段二导入只需 Python 标准库；D 的数据生成还需要 `argon2-cffi`、`cryptography`。
- 启动步骤：无需启动 Web 服务；本棒只交付数据库层。
- 数据库重建或导入命令（从仓库根目录执行）：

```powershell
mysql --login-path=local --default-character-set=utf8mb4 < db/01_tables.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/02_indexes.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/03_views.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/04_procedures.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/05_triggers.sql
python scripts/import_csv.py --login-path local
```

- 01 只 `CREATE DATABASE IF NOT EXISTS`，不会 DROP 已有库；需要从空库重演时由操作者先确认本地库没有需要保留的数据。共享库的操作由全组另行安排。
- `import_csv.py` 使用 `LOAD DATA LOCAL`，会自动把服务端 `local_infile` 临时打开并在结束时恢复（本机为 OFF）；如果使用非 root 账号，需具备设置该全局变量或预先由管理员配置的权限。
- 访问地址：不适用（无后端/前端）。

## 验证命令

```text
python scripts/import_csv.py --login-path local
mysql --login-path=local --default-character-set=utf8mb4 --table < db/08_queries.sql
.\scripts\check_env.ps1
git status --short --ignored
```

完整测试记录见 [verification.md](verification.md) 与 [docs/evidence/phase2/](evidence/phase2/)；不需要重新运行会改数据的测试时，只做上面的导入、查询和环境检查即可。

## 已通过测试

- S1：16 张 BASE TABLE、4 个 VIEW、20 个外键、5 个 CHECK，`active_listing_id` 仅存在于数据库生成列。
- S2：`category` 10、`course` 25、`student_user` 240、`user_role` 243、`book` 320、`listing` 900、`listing_photo` 525、`favorite` 1100、`trade_order` 725、`review` 240；订单事件 725。
- S4/S5：4 个视图创建成功；`v_public_listing` 不包含敏感列；统计视图可按课程和成色聚合。
- S7：通过 `v_available_listing` 更新售价成功且事务回滚；通过视图把状态改为 OFFLINE 被 `WITH CHECK OPTION` 拒绝。
- S8—S12：显式唯一索引、复合索引、`idx_book_title`、MEMORY HASH 索引均有 `SHOW INDEX`/`EXPLAIN` 证据，查询计划选中复合索引。
- S13：重复主键/学号/手机号指纹/评价被拒；`chk_listing_sale_price`、`chk_order_parties`、`chk_review_rating` 均拒绝非法数据。
- S14：不存在父键的子表插入失败；删除被引用父记录失败；`user_role`、`listing_photo`、`favorite` 的级联删除探针通过并回滚。
- S15/S16 SQL 层：预约、幂等重试、冲突、状态流转、取消释放、超时调用、订单事件、评价触发器和改价审计均在本机通过；双买家竞争只有 1 个成功，同一幂等键并发返回同一订单。

## 证据位置

- 踩分点总表：[docs/verification.md](verification.md) 第 2 节。
- 阶段一预检与生成验证：[docs/preflight.md](preflight.md)、[docs/evidence/phase1/](evidence/phase1/)。
- 阶段二证据：[docs/evidence/phase2/](evidence/phase2/)
  - S1/对象清单：`schema_inventory.txt`
  - S2：`s2_import.txt`、`s2_import_validation.txt`
  - S4—S7：`views.txt`
  - S8—S12：`indexes.txt`
  - S13：`entity_integrity.txt`、`constraints_transactions.txt`
  - S14：`referential_integrity.txt`
  - S15/S16：`procedures_triggers.txt`
  - 查询样例：`queries_output.txt`
  - 最终状态：`final_state.txt`
- 报告章节：A 提供数据库设计、约束、索引、视图、存储过程/触发器的 SQL 解释和上述证据；报告统稿由 D 完成。截图/录屏待 C 页面端及最终展示阶段补齐。

## 未解决问题

- S15、S16、S21 的正式验收仍由 B 完成：FastAPI 认证与业务接口、Argon2id 登录校验、AES-GCM 手机号解密、HMAC 查重、HTTP 幂等/并发实验、乐观锁与隔离级别脚本等尚未实现。阶段二仅验证了 SQL 层过程和触发器。
- S3、S6：C 的查询/统计/AI/验收页面尚未接入；`db/08_queries.sql` 是基础 SQL 证据，不等于前端验收。
- S2 管理端上传接口尚未实现；当前完成的是 CSV 校验、CLI 导入和数据库核对。
- S17—S20 未实现：`db/06_dac.sql`、`db/09_backup_restore.sql`、`scripts/backup_db.*`、`scripts/restore_db.*`、正式客户端备份/恢复脚本和权限实验均待 D；没有把预检当成正式验收。
- 演示密钥只在 D 本机未跟踪的 `backend/.env`，需通过组内安全渠道同步给 B 才能用同一套密钥解密/验签；不得提交到仓库。
- `mysql`/`mysqldump`/`mysqlimport` 未加入 PATH；脚本已回退到默认安装路径，其他成员仍需在自己的机器配置 login path 和路径。
- `backup_record`、`operation_audit`、`ai_advice` 等支撑/审计表已建表，但管理端和 AI/备份功能尚未接入。

## 下一棒从哪里开始

- 接手前必须复跑的验证命令：`python scripts/import_csv.py --login-path local`，以及 `mysql --login-path=local --default-character-set=utf8mb4 --table < db/08_queries.sql`（确认 Q9 三项违规均为 0、关键计数仍为 725 订单/900 挂牌）。
- 下一步优先任务：B 实现后端空壳、登录与演示账号校验、CSV 管理员导入接口，并在 FastAPI 中调用 `sp_claim_listing`、`sp_change_order_status` 复验 S15/S16；联调使用与 D 相同的演示 `PHONE_ENC_KEY`、`PHONE_HMAC_KEY`。
- 需要先确认或补齐的事项：D 同步本地演示密钥（不进 Git）、确认本机 login path、B/C 约定接口字段与演示账号；C 开始查询/统计/验收页面时直接复用 `v_public_listing`、`v_course_price_stats`，不要写死数据。

## 交棒确认

- [x] 本棒验证命令已在当前电脑运行并通过（2026-12-26）
- [x] 交棒物可运行、可复查
- [x] 已知问题已写明，未用“口头说明”代替证据
- [x] `.env`、密钥和未脱敏个人信息未进入仓库
- [ ] 在任务板或报告中记录本次交接（待全组/报告统稿时勾选）
