# 数据库脚本（MySQL 8.0）

> 状态：阶段二已实现并本机验证 01—05、07、08；06 DAC 与 09 备份恢复仍待 D。表结构以 [数据字典](../docs/data_dictionary.md) 为准。
> 数据库名统一为 `bookcycle`；本地、共享和最终演示环境约定见 [environment.md](../docs/environment.md)。

## 计划文件

| 顺序 | 文件 | 职责 | 主责 | 主要验收点 |
|---|---|---|---|---|
| 01 | `01_tables.sql` | 建库、建表、主键、外键、检查约束、生成列、建表时索引 | A | S1、S4、S11、S13、S14 |
| 02 | `02_indexes.sql` | 唯一索引、复合索引、MEMORY 表 HASH 索引 | A | S8—S12 |
| 03 | `03_views.sql` | 可更新视图和公开统计视图 | A | S4—S7 |
| 04 | `04_procedures.sql` | 预约、状态流转、超时处理存储过程 | B（阶段二先交付 SQL 层） | S15 |
| 05 | `05_triggers.sql` | 订单事件、评价校验、改价审计触发器 | B（阶段二先交付 SQL 层） | S16 |
| 06 | `06_dac.sql` | 应用、AI、报表、备份账号及 GRANT/REVOKE 演示 | D | S20 |
| 07 | `07_seed.sql` | 角色、课程、分类等基础数据 | A（D 提供种子 CSV） | S1、S2 |
| 08 | `08_queries.sql` | 多表查询、聚合、子查询、窗口函数示例 | A（页面由 C 接入） | S3、S6 |
| 09 | `09_backup_restore.sql` | 表级导出、影子表与 `LOAD DATA ... REPLACE` 示例 | D | S17、S18 |

第 1 棒 A 负责 01—03、07、08；第 2 棒 B 负责 04、05 的接口接入和并发实验；第 4 棒 D 负责 06、09、备份恢复和最终证据。阶段二按本次任务要求先交付了 04、05 的 SQL 层并做了 SQL 层验证，S15/S16 的正式验收仍待 B 接入接口。若后续脚本实际归属调整，以 [project_order.md](../docs/project_order.md) 为准。

> 后续若调整表结构，必须同时修改 `01_tables.sql`、数据字典和验收文档，再通过评审合入。`06_dac.sql`、`09_backup_restore.sql` 当前不存在，不属于阶段二交付。

## 当前执行方式（本机已验证）

从空库按顺序执行。阶段二脚本已在本机 MySQL 8.0.35 上验证；需要持久化登录路径，不在命令行写数据库密码：

```powershell
mysql --login-path=local --default-character-set=utf8mb4 < db/01_tables.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/02_indexes.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/03_views.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/04_procedures.sql
mysql --login-path=local --default-character-set=utf8mb4 < db/05_triggers.sql
python scripts/import_csv.py --login-path local
mysql --login-path=local --default-character-set=utf8mb4 --table < db/08_queries.sql
```

`01_tables.sql` 只创建缺失的数据库/对象，不会 DROP 已有 `bookcycle`；需要从空库重演时由操作者先确认本地库没有需要保留的数据。`import_csv.py` 使用 `LOAD DATA LOCAL`，会临时把服务端 `local_infile` 设为 ON，结束后恢复原值；当前本机值为 OFF。`07_seed.sql` 以仓库根目录为当前目录，使用 `data/*.csv` 相对路径。`06`、`09` 尚未实现，不包含在当前执行链中。

本机应用配置后续使用 `backend/.env` 中的 `cx_app`，不要用 root 运行应用；第一次建库和授权使用 root，具体见 [environment.md](../docs/environment.md)。阶段二数据库管理工作使用本机 `mysql --login-path=local`，当前未跟踪的 `backend/.env` 仅保存演示密钥，不保存数据库密码。

## 关键约束提醒

- 业务表使用 InnoDB 和 utf8mb4；只有 `hot_keyword_cache` 使用 MEMORY。
- 同一挂牌只有一个有效订单：`trade_order` 生成列 `active_listing_id` + 唯一索引。
- 活跃订单状态为 `RESERVED`、`CONFIRMED`、`COMPLETED`；取消或超时后订单生成列为 `NULL`，释放挂牌。
- 价格使用 `DECIMAL(10,2)`，禁止浮点类型。
- 历史交易相关外键使用 `RESTRICT`；图片、收藏、用户角色可使用 `CASCADE`。
- 应用运行时不使用 root；DCL 脚本单独执行并保留越权失败证据。
- `secure_file_priv` 路径必须在启动阶段预检，备份目录不得随意使用系统目录。

## 当前状态

- [x] 01 建表脚本（第 1 棒 A；阶段二）
- [x] 02 索引脚本（第 1 棒 A；阶段二）
- [x] 03 视图脚本（第 1 棒 A；阶段二）
- [x] 04 存储过程脚本（B 主责；阶段二先交付 SQL 层并验证）
- [x] 05 触发器脚本（B 主责；阶段二先交付 SQL 层并验证）
- [ ] 06 DAC 脚本（第 4 棒 D）
- [x] 07 种子数据脚本（第 1 棒 A，D 提供 CSV；阶段二已导入验证）
- [x] 08 查询示例脚本（第 1 棒 A；阶段二已执行，第 3 棒 C 已接入首页与数据洞察页）
- [ ] 09 备份与恢复示例脚本（第 4 棒 D）
- [ ] 空库初始化脚本与自动化校验

验证说明与证据见 [docs/verification.md](../docs/verification.md)；阶段二完整结果和未完成项见 [docs/handoff-1.md](../docs/handoff-1.md)。
