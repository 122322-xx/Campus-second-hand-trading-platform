# 数据库脚本（MySQL 8.0）

> 状态：脚本尚未实现。这里是执行顺序、文件职责和验收点规划，表结构以 [数据字典](../docs/data_dictionary.md) 为准。

## 计划文件

| 顺序 | 文件 | 职责 | 主要验收点 |
|---|---|---|---|
| 01 | `01_tables.sql` | 建库、建表、主键、外键、检查约束、生成列、建表时索引 | S1、S4、S11、S13、S14 |
| 02 | `02_indexes.sql` | 唯一索引、复合索引、MEMORY 表 HASH 索引 | S8—S12 |
| 03 | `03_views.sql` | 可更新视图和公开统计视图 | S4—S7 |
| 04 | `04_procedures.sql` | 预约、状态流转、超时处理存储过程 | S15 |
| 05 | `05_triggers.sql` | 订单事件、评价校验、改价审计触发器 | S16 |
| 06 | `06_dac.sql` | 应用、AI、报表、备份账号及 GRANT/REVOKE 演示 | S20 |
| 07 | `07_seed.sql` | 角色、课程、分类等基础数据 | S1、S2 |
| 08 | `08_queries.sql` | 多表查询、聚合、子查询、窗口函数示例 | S3、S6 |
| 09 | `09_backup_restore.sql` | 表级导出、影子表与 `LOAD DATA ... REPLACE` 示例 | S17、S18 |

> 脚本尚未创建。后续若调整表结构，必须同时修改 `01_tables.sql`、数据字典和验收文档，再通过评审合入。

## 计划执行方式

从空库按顺序执行，示例：

```powershell
mysql -u root -p --default-character-set=utf8mb4 < db/01_tables.sql
mysql -u root -p --default-character-set=utf8mb4 < db/02_indexes.sql
mysql -u root -p --default-character-set=utf8mb4 < db/03_views.sql
mysql -u root -p --default-character-set=utf8mb4 < db/04_procedures.sql
mysql -u root -p --default-character-set=utf8mb4 < db/05_triggers.sql
mysql -u root -p --default-character-set=utf8mb4 < db/06_dac.sql
mysql -u root -p --default-character-set=utf8mb4 < db/07_seed.sql
```

实现时应提供统一的初始化入口，并保证空库可一键重建。

## 关键约束提醒

- 业务表使用 InnoDB 和 utf8mb4；只有 `hot_keyword_cache` 使用 MEMORY。
- 同一挂牌只有一个有效订单：`trade_order` 生成列 `active_listing_id` + 唯一索引。
- 活跃订单状态为 `RESERVED`、`CONFIRMED`、`COMPLETED`；取消或超时后订单生成列为 `NULL`，释放挂牌。
- 价格使用 `DECIMAL(10,2)`，禁止浮点类型。
- 历史交易相关外键使用 `RESTRICT`；图片、收藏、用户角色可使用 `CASCADE`。
- 应用运行时不使用 root；DCL 脚本单独执行并保留越权失败证据。
- `secure_file_priv` 路径必须在第一周预检，备份目录不得随意使用系统目录。

## 当前状态

- [ ] 01 建表脚本
- [ ] 02 索引脚本
- [ ] 03 视图脚本
- [ ] 04 存储过程脚本
- [ ] 05 触发器脚本
- [ ] 06 DAC 脚本
- [ ] 07 种子数据脚本
- [ ] 08 查询示例脚本
- [ ] 09 备份与恢复示例脚本
- [ ] 空库初始化脚本与自动化校验
