# 阶段二：数据库地基验证记录

> 执行日期：2026-12-26
> 环境：本机 MySQL 8.0.35，`bookcycle`，`mysql --login-path=local` 连接；未使用共享库
> 代码版本：阶段二分支 `feat/core-database-A`
> 状态：A 负责的 SQL 层已完成并通过本机验证，正式验收仍需 B/C/D 复核；未实现 S17—S20。

> 后续状态（D 最终收口）：本文件保留阶段二 A 的时点证据；“未实现 S17—S20”已由 [handoff-4.md](handoff-4.md)、[phase5 证据](evidence/phase5/) 和正式 DCL/备份恢复补齐，最终 21 项状态见 [acceptance.md](acceptance.md)。

## 1. 如何重建本机库

以下命令从仓库根目录执行。`01_tables.sql` 会创建 `bookcycle`，但不会 DROP 已有数据库；需要从空库复现时，先在本机确认该库没有需要保留的数据，再自行清理本地库。

```powershell
mysql --login-path=local --default-character-set=utf8mb4 < db/01_tables.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/02_indexes.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/03_views.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/04_procedures.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/05_triggers.sql
python scripts/import_csv.py --login-path local
mysql --login-path=local --default-character-set=utf8mb4 --table < db/08_queries.sql
```

`scripts/import_csv.py` 先校验 CSV，再临时打开服务端 `local_infile` 执行 `07_seed.sql`，最后恢复原值（本机为 OFF）。它不读取数据库密码；需事先配置 MySQL login path。D 的 `.env` 只用于生成 CSV 的手机号和密码字段，阶段二导入不读取 `.env`。

## 2. 验证结果摘要

| 踩分点/对象 | 结果 | 证据 |
|---|---|---|
| S1 基本表 | 16 张 BASE TABLE（13 业务/权限 + 3 支撑）；20 个外键；5 个 CHECK；`trade_order.active_listing_id` 为 `STORED GENERATED` | [schema_inventory.txt](evidence/phase2/schema_inventory.txt) |
| S2 导入数据 | CSV 导入成功，10 类对象计数与 CSV 逐项一致；订单事件 725 条 | [s2_import.txt](evidence/phase2/s2_import.txt)、[s2_import_validation.txt](evidence/phase2/s2_import_validation.txt) |
| S4/S5 创建/查询视图 | 4 个视图；`v_available_listing` 300 行、`v_public_listing` 900 行、`v_course_price_stats` 101 个课程×成色分组、`v_ai_price_sample` 820 行 | [views.txt](evidence/phase2/views.txt) |
| S7 更新视图 | 通过 `v_available_listing` 改售价 1 行成功，事务内审计 1 行；回滚恢复；`CHECK OPTION` 拒绝改状态 | [views.txt](evidence/phase2/views.txt) |
| S8—S12 索引 | 显式唯一索引、复合索引、建表内索引、MEMORY HASH 索引均存在；`EXPLAIN` 使用 `ix_listing_status_campus_created` | [indexes.txt](evidence/phase2/indexes.txt) |
| S13 实体完整性 | 重复主键、重复学号、重复手机号指纹、重复评价均被拒；非法售价、买家=卖家、非法评分被 CHECK 拒绝 | [entity_integrity.txt](evidence/phase2/entity_integrity.txt)、[constraints_transactions.txt](evidence/phase2/constraints_transactions.txt) |
| S14 参照完整性 | 不存在父记录的子表插入失败；删除被引用父记录失败；`user_role`、`listing_photo`、`favorite` 的级联删除探针通过并回滚 | [referential_integrity.txt](evidence/phase2/referential_integrity.txt) |
| S15 存储过程（SQL 层） | 3 个过程已创建；预约、幂等重试、冲突、角色校验、状态流转、取消释放、超时过程均可调用 | [schema_inventory.txt](evidence/phase2/schema_inventory.txt)、[procedures_triggers.txt](evidence/phase2/procedures_triggers.txt) |
| S16 触发器（SQL 层） | 4 个触发器已创建；订单事件、评价校验、改价审计均实际触发 | [procedures_triggers.txt](evidence/phase2/procedures_triggers.txt) |
| 环境复检 | `bookcycle` 存在后，`check_env.ps1` 为 PASS=11 WARN=0 FAIL=0 | [第 1 棒交接](handoff-1.md)（D 最终链接复核时未找到单独的 phase2 复检文本，保留原说明） |

## 3. S2 导入核对

导入脚本：[scripts/import_csv.py](../scripts/import_csv.py)；SQL：[db/07_seed.sql](../db/07_seed.sql)。

本次导入的实际计数：

| 表 | 行数 | 来源 |
|---|---:|---|
| `category` | 10 | `categories.csv` |
| `course` | 25 | `courses.csv` |
| `student_user` | 240 | `students.csv` |
| `user_role` | 243 | `user_roles.csv` 经 `role_code` 关联 `sys_role` |
| `book` | 320 | `books.csv` |
| `listing` | 900 | `listings.csv` |
| `listing_photo` | 525 | `listing_photos.csv` |
| `favorite` | 1100 | `favorites.csv` |
| `trade_order` | 725 | `orders.csv` |
| `review` | 240 | `reviews.csv` |
| `order_event` | 725 | 导入订单时由插入触发器生成 |

核对结果：

- 全部导入行数与 CSV 一致；`import_csv.py` 在导入后再次逐表查询并断言。
- 挂牌状态：AVAILABLE 300、RESERVED 80、CONFIRMED 75、COMPLETED 365、OFFLINE 80。
- 订单状态：RESERVED 80、CONFIRMED 75、COMPLETED 365、CANCELLED 119、EXPIRED 86。
- 有效订单冲突 0 条，挂牌状态不匹配 0 条，评价与订单不匹配 0 条（[queries_output.txt](evidence/phase2/queries_output.txt) Q9）。
- 240 条密码哈希均为 Argon2id；手机号密文长度均为 39 字节（12 字节 nonce + 16 字节 tag + 11 字节合成号码）；课程名和用户状态无残留 `\r`。
- `trade_order.active_listing_id` 只在数据库中生成，CSV 未包含该列。

**兼容性说明**：Windows Git 曾把 CSV 工作区转换成 CRLF，导致按 `role_code` 关联为 0。已增加 `.gitattributes` 固定 CSV 为 LF，并在导入 SQL 中对课程名、角色码、用户状态去除尾随 `\r`；重新导入后 243 条角色关联成功。详见 [data/README.md](../data/README.md)。

## 4. 视图、索引、实体与参照完整性细节

### 视图

- `v_available_listing`：单表可更新视图，`WITH CHECK OPTION`；实际通过它修改 `sale_price` 成功，回滚后恢复原价 11.03。
- 试图执行 `UPDATE v_available_listing SET status='OFFLINE' WHERE listing_id=26` 返回 `ERROR 1369`，证明 CHECK OPTION 生效。
- `v_public_listing` 不包含 `password_hash`、`phone_cipher`、`phone_fingerprint`、`student_no`、`user_id`、`seller_id`（扫描列结果 0）。
- `v_course_price_stats` 按课程×成色聚合；`v_ai_price_sample` 的样本来源分布为 AVAILABLE 300、COMPLETED 365、CONFIRMED 75、RESERVED 80。

### 索引

- 显式 `CREATE UNIQUE INDEX`：`uq_order_no`、`uq_order_idempotency`、`uq_review_order`；另有建表内唯一索引 `uq_user_student_no`、`uq_user_phone_fingerprint`、`uq_active_order_listing` 等。
- 复合索引：`ix_listing_status_campus_created (status, campus, created_at)`。
- 建表内索引：`book.idx_book_title (title)`，以及 `listing`、订单等的其他索引。
- `hot_keyword_cache` 为 MEMORY，`ix_hot_keyword` 的 `Index_type=HASH`；没有把 InnoDB 普通索引声称为 HASH。
- 筛选/排序查询的 `EXPLAIN` 实际选用 `ix_listing_status_campus_created`，且显示 `Backward index scan`。

### S13 / S14

- 重复主键：`Duplicate entry '1' for key 'category.PRIMARY'`。
- 重复学号：`Duplicate entry ... for key 'student_user.uq_user_student_no'`。
- 重复手机号 HMAC：被 `uq_user_phone_fingerprint` 拒绝。
- 重复评价：被 `uq_review_order` 拒绝。
- `chk_listing_sale_price`、`chk_order_parties`、`chk_review_rating` 均产生 `ERROR 3819 ... Check constraint ... is violated`。
- 插入不存在的 `listing_id=999999` 到 `listing_photo` 被 `fk_listing_photo_listing` 拒绝（ERROR 1452）；删除被引用的 `category_id=1` 或 `listing_id=2` 被外键限制（ERROR 1451）。
- 事务内删除用户 240 后 `user_role` 从 1 变 0，回滚恢复；事务内删除新建挂牌后 `listing_photo`、`favorite` 均为 0，回滚后探针挂牌 0 行。级联删除探针没有留下数据。

## 5. 存储过程与触发器验证

脚本：[db/04_procedures.sql](../db/04_procedures.sql)、[db/05_triggers.sql](../db/05_triggers.sql)。SQL 层验证记录：[procedures_triggers.txt](evidence/phase2/procedures_triggers.txt)。

- `sp_claim_listing`：创建预约订单并锁定挂牌；同买家、同挂牌、同幂等键重试返回同一订单，`replayed=1`，订单总数不增加；同键不同买家得到 `IDEMPOTENCY_KEY_CONFLICT`；不同键再次预约已占用挂牌得到 `LISTING_NOT_AVAILABLE`。
- 买家尝试自行确认得到 `ONLY_SELLER_CAN_CONFIRM`；卖家确认后挂牌 `CONFIRMED`；卖家完成后挂牌和订单均为 `COMPLETED`；终态再次完成得到 `INVALID_ORDER_TRANSITION`。
- 取消路径：买家取消后挂牌恢复 `AVAILABLE`，另一买家可用新幂等键重新预约。
- 两个并发连接争抢同一 AVAILABLE 挂牌：一个成功，另一个 `LISTING_NOT_AVAILABLE`，最终只有 1 条有效订单（测试挂牌 21）。
- 两个并发连接使用同一幂等键：都返回同一订单号，数据库中该键只有 1 行（测试挂牌 22）。
- `sp_expire_reservations('2000-01-01 00:00:00')` 返回 0，说明过程可调用且过去时间不会误释放。
- `order_event`：新订单产生 INSERT 事件；确认、完成、取消各产生状态变化事件，事件包含 old/new status、operator_id 和 time。
- `trg_review_before_insert`：未完成订单评价得到 `REVIEW_REQUIRES_COMPLETED_ORDER`；评价人/被评价人与订单不符得到 `REVIEW_PARTICIPANTS_MUST_MATCH_ORDER`；合法评价可插入。
- `trg_listing_price_audit`：在 AVAILABLE 挂牌上改价生成 `PRICE_CHANGE` 审计且旧值/新值可见；在非 AVAILABLE 挂牌上改价得到 `PRICE_CHANGE_ONLY_AVAILABLE`；事务回滚后审计行消失。

测试后已重新运行 `scripts/import_csv.py` 还原种子数据；最终状态见 [final_state.txt](evidence/phase2/final_state.txt)：订单 725、事件 725、评价 240、审计 0、测试订单 0、测试探针挂牌 0、`local_infile=0`。

## 6. 明确未做 / 依赖其他成员

> 以下为阶段二结束时的状态；B、C 的后续交付与验证见 [handoff-2](handoff-2.md) 和 [handoff-3](handoff-3.md)。

- **S17—S20 仍为待实现**：本阶段未创建 `db/06_dac.sql`、`db/09_backup_restore.sql`、`scripts/backup_db.ps1`、`scripts/restore_db.ps1`；阶段一预检和本文件不替代 D 的正式权限、备份、恢复验收。阶段一仅运行过一次性、临时库的预检实验。
- **S2 的管理端上传接口**：CSV 校验与 CLI 导入已完成；浏览器上传、事务回滚提示等 API/页面由 B/C 接入。
- **S3、S6**：`db/08_queries.sql` 已提供连接、分组、子查询、`EXISTS`、窗口函数、分页排序样例并执行通过；C 仍需把它接入查询、统计、AI/验收页面，C 的页面与验收中心未实现。
- **S15、S16、S21**：SQL 层过程/触发器及 SQL 层双连接烟测已完成；B 仍需实现 FastAPI 认证、Argon2id 验证、AES-GCM 解密、HMAC 比对、REST 接口、完整乐观锁/隔离级别实验，并以应用接口复验 S15/S16/S21。
- **手机号/密码联调**：生成 CSV 使用本机未跟踪的 `backend/.env` 中的演示密钥；B 需使用同一套演示密钥验证解密/验签。本次没有把密钥写入 CSV、清单、报告或 Git。
- 本机 `mysql` 等客户端不在 PATH，脚本使用默认安装路径回退；其他成员需配置自己的 MySQL login path 或环境变量。

## 7. 相关提交和分支

阶段一分支 `feat/initial-data-D` 已合并到 `main`；阶段二在 `feat/core-database-A` 开发。最终提交和合并结果见仓库 `git log` 与交付说明。
