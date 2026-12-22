# 数据库脚本（MySQL 8.0）

> 状态：脚本尚未实现。这里是执行顺序、文件职责、主责和验收点规划，表结构以 [数据字典](../docs/data_dictionary.md) 为准。  
> 数据库名统一为 `bookcycle`；本地、共享和最终演示环境约定见 [environment.md](../docs/environment.md)。

## 计划文件

| 顺序 | 文件 | 职责 | 主责 | 主要验收点 |
|---|---|---|---|---|
| 01 | `01_tables.sql` | 建库、建表、主键、外键、检查约束、生成列、建表时索引 | A | S1、S4、S11、S13、S14 |
| 02 | `02_indexes.sql` | 唯一索引、复合索引、MEMORY 表 HASH 索引 | A | S8—S12 |
| 03 | `03_views.sql` | 可更新视图和公开统计视图 | A | S4—S7 |
| 04 | `04_procedures.sql` | 预约、状态流转、超时处理存储过程 | B | S15 |
| 05 | `05_triggers.sql` | 订单事件、评价校验、改价审计触发器 | B | S16 |
| 06 | `06_dac.sql` | 应用、AI、报表、备份账号及 GRANT/REVOKE 演示 | D | S20 |
| 07 | `07_seed.sql` | 角色、课程、分类等基础数据 | A（D 提供种子 CSV） | S1、S2 |
| 08 | `08_queries.sql` | 多表查询、聚合、子查询、窗口函数示例 | A（C 接入页面） | S3、S6 |
| 09 | `09_backup_restore.sql` | 表级导出、影子表与 `LOAD DATA ... REPLACE` 示例 | D | S17、S18 |

第 1 棒 A 负责 01—03、07、08；第 2 棒 B 负责 04、05 和并发实验；第 4 棒 D 负责 06、09、备份恢复和最终证据。若后续脚本实际归属调整，以 [project_order.md](../docs/project_order.md) 为准。

> 脚本尚未创建。后续若调整表结构，必须同时修改 `01_tables.sql`、数据字典和验收文档，再通过评审合入。

## 计划执行方式

从空库按顺序执行。实现后应提供统一的初始化入口并保证可一键重建，示例：

```powershell
mysql -u root -p --default-character-set=utf8mb4 -e "CREATE DATABASE IF NOT EXISTS bookcycle DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_0900_ai_ci;"
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/01_tables.sql
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/02_indexes.sql
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/03_views.sql
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/04_procedures.sql
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/05_triggers.sql
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/06_dac.sql
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/07_seed.sql
mysql -u root -p --default-character-set=utf8mb4 bookcycle < db/08_queries.sql
```

本机应用配置使用 `backend/.env` 中的 `cx_app`，不要用 root 运行应用；第一次建库和授权使用 root，具体见 [environment.md](../docs/environment.md)。

## 关键约束提醒

- 业务表使用 InnoDB 和 utf8mb4；只有 `hot_keyword_cache` 使用 MEMORY。
- 同一挂牌只有一个有效订单：`trade_order` 生成列 `active_listing_id` + 唯一索引。
- 活跃订单状态为 `RESERVED`、`CONFIRMED`、`COMPLETED`；取消或超时后订单生成列为 `NULL`，释放挂牌。
- 价格使用 `DECIMAL(10,2)`，禁止浮点类型。
- 历史交易相关外键使用 `RESTRICT`；图片、收藏、用户角色可使用 `CASCADE`。
- 应用运行时不使用 root；DCL 脚本单独执行并保留越权失败证据。
- `secure_file_priv` 路径必须在启动阶段预检，备份目录不得随意使用系统目录。

## 当前状态

- [ ] 01 建表脚本（第 1 棒 A）
- [ ] 02 索引脚本（第 1 棒 A）
- [ ] 03 视图脚本（第 1 棒 A）
- [ ] 04 存储过程脚本（第 2 棒 B）
- [ ] 05 触发器脚本（第 2 棒 B）
- [ ] 06 DAC 脚本（第 4 棒 D）
- [ ] 07 种子数据脚本（第 1 棒 A，D 提供 CSV）
- [ ] 08 查询示例脚本（第 1 棒 A，第 3 棒 C 接入页面）
- [ ] 09 备份与恢复示例脚本（第 4 棒 D）
- [ ] 空库初始化脚本与自动化校验
