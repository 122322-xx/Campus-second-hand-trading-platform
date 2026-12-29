# 书循环：答辩演示与数据库操作速查

> 整理日期：2026-12-29
>
> 用途：把这次连接数据库、查表、发布、删除、备份恢复以及答辩需要的知识点整理成一份可照着演示的清单。
>
> 基础操作另见 [启动、调库与增删改查入门](database-crud-guide.md)，完整设计见 [最终报告](report.md)。

## 0. 先记住三件事

1. **书循环是三层结构**：Vue 前端 → FastAPI 后端 → MySQL 数据库。浏览器只调 HTTP API，不直接连接 MySQL。
2. **DataGrip 是外部数据库客户端**，不是书循环项目的一部分，也不是数据库服务本身。它只是用来连 MySQL、执行 SQL、查看结果。使用 DataGrip、DBeaver 或 MySQL 命令行，最终修改的都是同一个 `bookcycle` 数据库。
3. **本机项目使用的数据库是 `127.0.0.1:3307` 上的 `bookcycle`**。`3306` 上还有系统自带的 MySQL，里面有 `sakila`、`world` 等示例库，不是本项目使用的库。

### DataGrip 连接参数

| 字段 | 值 |
|---|---|
| 主机 | `127.0.0.1` |
| 端口 | `3307` |
| 数据库 | `bookcycle` |
| 应用用户 | `cx_app` |
| 密码 | 本机项目 `backend/.env` 中 `DB_PASSWORD` 的值，不写入本文档 |

查看触发器定义等元数据时，`cx_app` 可能没有足够权限。改用本机 MySQL 命令行登录：

```powershell
$mysql = 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'
& $mysql --login-path=bookcycle-test --default-character-set=utf8mb4 bookcycle
```

其中 `bookcycle-test` 是本机保存的 `root@127.0.0.1:3307` 登录配置。正式应用仍使用权限更小的 `cx_app`。

> 在 DataGrip 里，如果 Auto-commit 被关闭，执行 INSERT、UPDATE、DELETE 后要 Commit；否则后端和网页读不到修改。执行 DDL 后可在左侧按 F5 刷新。网页改了数据，数据库客户端也要刷新才看得到最新结果。

---

## 1. 本次实际操作复盘

下面记录 2026-12-29 本机操作中出现的真实情况，ID 和数据是当时查询到的，后续继续操作后数量可能变化。

### 1.1 一开始为什么看不到项目数据库

第一次连接 `@localhost` 时，只看到了：

```text
information_schema
mysql
performance_schema
sys
sakila
world
```

这些都不是项目数据库。原因是该连接指向 `3306`，而项目数据在 `3307`。

正确处理：

- 在 DataGrip 新建或修改数据源，端口改 `3307`；
- 用户填 `cx_app`，密码取 `backend/.env` 的 `DB_PASSWORD`；
- 数据库填 `bookcycle`；
- 连接成功后在数据库树中应看到 `bookcycle`，其中有 16 张基础表和 4 个视图。

快速确认：

```sql
SELECT @@port AS 当前端口, DATABASE() AS 当前数据库;
SHOW FULL TABLES FROM bookcycle;
```

### 1.2 在 `category` 表新增“数据库入门练习”

执行的 SQL：

```sql
INSERT INTO category(category_name, description, sort_order)
VALUES ('数据库入门练习', '试用', 999);

SELECT *
FROM category
WHERE category_name = '数据库入门练习';
```

数据库结果：

```text
category_id = 12
category_name = 数据库入门练习
description = 试用
sort_order = 999
```

后端接口 `GET /api/categories` 也能查到它，说明插入已经提交，并且后端连接的是同一个库。

但前端一开始看不到，原因是：

1. 页面已经打开，分类选项只在页面加载时读取一次，需要 `Ctrl+F5` 刷新；
2. `sort_order=999` 最大，这个分类排在“分类”下拉列表最后，可以直接输入“数据库”搜索；
3. **新增一个分类不会自动产生教材挂牌**。`category` 只是分类字典，必须再新增 `book`（`category_id=12`）和 `listing` 后，首页才可能有教材卡片。

结论：分类数据已经成功写入，只是没有关联书目/挂牌，且前端没有刷新。

### 1.3 在页面发布教材后，怎么找到 `listing_id`

页面“发布教材”调用 `POST /api/listings`。成功后会自动跳到：

```text
http://127.0.0.1:5173/listings/{listing_id}
```

地址栏最后一段数字就是 `listing_id`，也就是 `listing.listing_id` 主键。

当时查到最新一条是：

```text
listing_id = 953
书名 = 英语四六级（第13版）
卖家学号 = 2026000005
售价 = 10.00
状态 = AVAILABLE
发布时间 = 2026-12-29 09:46:56
```

备注：这里的 `book_id` 指向 `book` 书目表；`listing` 表本身没有 `title` 列。要同时看到书名和卖家学号，需要连表：

```sql
SELECT l.listing_id, b.title, l.sale_price, l.status,
       l.seller_id, u.student_no, u.nickname, l.created_at
FROM listing l
JOIN book b ON b.book_id = l.book_id
JOIN student_user u ON u.user_id = l.seller_id
ORDER BY l.listing_id DESC
LIMIT 10;
```

按当前登录账号查自己的最新挂牌：

```sql
SELECT l.listing_id, b.title, l.sale_price, l.status, l.created_at
FROM listing l
JOIN book b ON b.book_id = l.book_id
JOIN student_user u ON u.user_id = l.seller_id
WHERE u.student_no = '你的学号'
ORDER BY l.listing_id DESC
LIMIT 5;
```

不要直接用 `SELECT MAX(listing_id)` 猜测是谁的挂牌；列表里可能同时有其他账号的数据，应该按卖家学号过滤并按 `listing_id` 倒序。

### 1.4 删除 #952 时为什么报 `Can not delete from join view`

当时在 DataGrip 执行了：

```sql
DELETE FROM v_public_listing WHERE listing_id = 952;
```

MySQL 返回错误：

```text
[HY000][1395] Can not delete from join view 'bookcycle.v_public_listing'
```

`v_public_listing` 是一个由 `listing`、`book`、`category`、`course`、`student_user` 多表 JOIN 出来的**只读视图**，不是物理表，不能直接删。

如果只是测试清理，而且确认没有订单等依赖，可以对基表 `listing` 操作：

```sql
START TRANSACTION;

SELECT l.listing_id, l.status,
       (SELECT COUNT(*) FROM trade_order WHERE listing_id = l.listing_id) AS order_count
FROM listing l
WHERE l.listing_id = 952;

DELETE FROM listing WHERE listing_id = 952;

COMMIT;
```

外键的删除规则：

- `listing_photo`、`favorite` 对 `listing` 是 `CASCADE`，会随挂牌删除；
- `trade_order`、`ai_advice` 对 `listing` 是 `RESTRICT`，存在订单或 AI 留痕时会阻止删除；
- #952 当时没有订单、图片、收藏或 AI 留痕，所以基表可以删除。

**正式业务不建议硬删除挂牌。** 页面「我的挂牌」只有“下架 / 上架”，下架是：

```sql
UPDATE listing
SET status = 'OFFLINE', version = version + 1
WHERE listing_id = %s AND seller_id = %s AND version = %s AND status = 'AVAILABLE';
```

后端接口是 `PATCH /api/listings/{listing_id}`，前端在 [MyListingsView.vue](../frontend/src/views/MyListingsView.vue) 调用。

### 1.5 删了 #952 后，为什么“恢复最近成功备份”没有把它带回来

这是本次操作中最容易误解的地方。系统当前提供的是**隔离恢复演练**，不是把备份直接覆盖回正在使用的 `bookcycle`。它把备份还原到临时库或影子表，核对行数、校验和、对象数量后，自动删除临时对象。

当时的备份记录：

| 备份 | 时间 | 类型 | 是否包含 #952 |
|---|---|---|---|
| #5 | 09:51:45 | MYSQLDUMP | 包含 #952 和 #953 |
| #6 | 09:55:52 | MYSQLDUMP | 不包含 #952，包含 #953 |
| #7 | 09:57:00 | SQL_EXPORT | 不包含 #952 |

所以：

- 点击“恢复最近成功备份”时，选中 #6 或 #7，这两份备份本身就没有 #952；
- 即使选中包含 #952 的 #5，演练也只会在临时库核对，不会改主库；
- 恢复审计成功，只说明备份可恢复，不代表主库被回滚。

恢复演练记录在 `operation_audit`：

```sql
SELECT audit_id, created_at, JSON_PRETTY(detail_json) AS detail
FROM operation_audit
WHERE action = 'RESTORE_DRILL'
ORDER BY audit_id DESC
LIMIT 5;
```

#5 当时仍保留 #952 的原始行，但恢复整份 #5 会回滚到 09:51 的整库状态，可能丢失之后的其他修改。只恢复 #952 需要从备份 #5 提取该行，或经确认后做一次正式的主库恢复。

### 1.6 正确的“删除后恢复”验证方法

不要用“删除主库数据后点恢复演练”来验证。使用项目自带的隔离副本删除恢复脚本：

```powershell
.\backend\.venv\Scripts\python.exe scripts\backup_tool.py drill-delete `
  --login-path bookcycle-test `
  --operator-id 1 `
  --backup-id 6 `
  --backup-dir 'C:\Users\LENOVO\AppData\Local\BookCycleTest\backups'
```

当时实际运行返回：

```json
{
  "ok": true,
  "audit_id": 63,
  "backup_id": 6,
  "deleted_table": "review",
  "deleted_rows": 3,
  "rows_before_delete": 240,
  "rows_after_delete": 237,
  "rows_after_restore": 240,
  "source_checksum": "1629226226",
  "checksum_after_delete": "2706054377",
  "checksum_after_restore": "1629226226",
  "row_counts_match": true,
  "checksums_match": true
}
```

它证明：备份可恢复；隔离副本中删除 3 条评价后，重新恢复回 240 行和原校验和；主库的 `review` 仍是 240 条，没有被演练修改。

### 1.7 视图、触发器的实际展示数据

当时查到的视图行数：

| 视图 | 行数 |
|---|---:|
| `v_available_listing` | 299 |
| `v_public_listing` | 902 |
| `v_course_price_stats` | 101 |
| `v_ai_price_sample` | 820 |

触发器效果可以直接看业务记录：

```sql
SELECT event_id, order_id, old_status, new_status, reason, event_time
FROM order_event
WHERE order_id = 753
ORDER BY event_id;
```

当时 order 753 有三条事件：

```text
NULL      → RESERVED    ORDER_CREATED
RESERVED  → CONFIRMED   STATUS_CHANGED
CONFIRMED → COMPLETED   STATUS_CHANGED
```

改价审计：

```sql
SELECT audit_id, object_id AS listing_id,
       JSON_EXTRACT(detail_json, '$.old_price') AS old_price,
       JSON_EXTRACT(detail_json, '$.new_price') AS new_price,
       created_at
FROM operation_audit
WHERE action = 'PRICE_CHANGE'
ORDER BY audit_id DESC;
```

当时能看到 `audit_id=70`、`listing_id=954`、旧价 35.00、新价 42.00。这分别证明订单事件触发器和改价审计触发器确实执行了。

### 1.8 操作复盘的结论

| 现象 | 原因 | 正确处理 |
|---|---|---|
| 新增分类网页看不到 | 页面未刷新；`sort_order=999` 排最后；分类没有关联书目 | `Ctrl+F5`；在“分类”下拉框中搜索；需要教材卡片则继续新增书和挂牌 |
| 发布后不知道 ID | `listing_id` 是数据库自增主键 | 看详情页地址 `/listings/{id}`；或按卖家学号 + `listing_id DESC` 查询 |
| 从视图删除报 1395 | 多表 JOIN 视图只读 | 操作基表 `listing`；正式业务用 `OFFLINE` 下架 |
| 恢复最近备份没有找回 #952 | 恢复是隔离演练；最新备份又是删除之后生成 | 用包含目标数据的旧备份做专门恢复；用 `drill-delete` 验证恢复能力 |
| 发布后看不到挂牌 | 可能没有刷新、发布失败或连接错库 | 先查 `SELECT * FROM listing ORDER BY listing_id DESC LIMIT 5;` 和 `SELECT @@port;` |

### 1.9 备份成功，但点恢复提示“备份或恢复脚本执行失败”

先看具体错误，再决定是否需要处理：

1. 若为 `表 listing 恢复行数不一致：905 != 904`：
   备份完成后又发布了挂牌、改了价或下了单，当前库已经不等同于备份时的快照。隔离恢复演练会比较“当前主库”和“备份恢复出的库”，所以会拒绝。
   处理：确认新数据无误后，**先重新点“整库备份”，中间不要再改业务数据，然后立刻点“恢复最近成功备份”**。这不是备份损坏。
2. 若为 `表 operation_audit CHECKSUM TABLE 不一致`：
   旧版备份工具把 `PRICE_CHANGE` 审计里的 JSON 数字 `42.00` 与 `mysqldump` 回读后的 `42.0` 当作二进制不同。`scripts/backup_tool.py` 已改为对 JSON 列按语义比较：`42.00` 和 `42.0` 视为相同，`LOGOUT`、`RESTORE_DRILL` 运行日志不参与比较，而 `PRICE_CHANGE` 等业务审计仍参与。
   验证：同一天修复后，备份 #12 连续两次恢复成功；通过后台接口新做备份 #13 后也立即恢复成功。

说明：恢复演练不会把备份覆盖回主库；要让“最新成功备份”与当前状态一致，必须在最后一次业务修改之后重新备份。

---

## 2. 增删改查：表、前端、后端

前端只通过 [frontend/src/api/index.js](../frontend/src/api/index.js) 发送 HTTP 请求；路由最终落到 `backend/app/` 的 Python 函数，再执行 SQL 或调用过程。

| 操作 | 前端入口 | 后端接口 / 代码 | 数据库表和动作 |
|---|---|---|---|
| 查教材 | 首页筛选、教材详情 | `GET /api/listings`、`GET /api/listings/{id}` | 从 `v_public_listing` 查询 |
| 查订单 | 我的订单、订单详情 | `GET /api/orders`、`GET /api/orders/{id}` | `trade_order`、`order_event`、`review` |
| 增：发布 | `PublishView.vue` 发布表单 | `POST /api/listings` → [publish()](../backend/app/listings.py#L111) | `listing` 插入一行，再写 `listing_photo` |
| 增：收藏 | 详情页收藏/取消收藏 | `PUT /api/favorites/{id}` → [add_favorite()](../backend/app/listings.py#L149) | `favorite` 插入；重复收藏不新增行 |
| 增：预约 | 详情页预约 | `POST /api/orders` → [reserve()](../backend/app/orders.py#L28) | `CALL sp_claim_listing(...)`：写订单、改挂牌状态、自动写订单事件 |
| 增：评价 | 订单详情页评价 | `POST /api/orders/{id}/review` | `review` 插入；触发器检查完成状态和买卖双方 |
| 改：改价、下架/上架 | 我的挂牌 | `PATCH /api/listings/{id}` → [edit()](../backend/app/listings.py#L122) | 更新 `listing.sale_price`、`status`、`version`，并触发审计 |
| 改：订单状态 | 订单详情确认/完成/取消 | `POST /api/orders/{id}/status` → [transition()](../backend/app/orders.py#L71) | `CALL sp_change_order_status(...)`，更新订单与挂牌 |
| 改：个人资料 | 个人资料页 | `PATCH /api/auth/me` | 更新 `student_user` |
| 删：取消收藏 | 收藏页、教材详情页 | `DELETE /api/favorites/{id}` → [remove_favorite()](../backend/app/listings.py#L156) | `DELETE FROM favorite` |
| 删：替换图片 | 编辑挂牌提交新的图片列表 | `PATCH /api/listings/{id}` | 先 `DELETE FROM listing_photo`，再插入新图片 |
| 管理：批量维护书目 | 管理员验收中心 CSV 导入 | `POST /api/admin/import/{resource}` | 写 `category`、`course` 或 `book`；校验失败整批回滚 |
| 软删除：挂牌下架 | 我的挂牌“下架” | `PATCH /api/listings/{id}` | 只改 `status='OFFLINE'`，保留历史和审计 |

前端关键页面：

- 发布：[PublishView.vue](../frontend/src/views/PublishView.vue)
- 我的挂牌：[MyListingsView.vue](../frontend/src/views/MyListingsView.vue)
- 教材详情：[ListingDetailView.vue](../frontend/src/views/ListingDetailView.vue)
- 订单详情：[OrderDetailView.vue](../frontend/src/views/OrderDetailView.vue)

### 2.1 收藏的“增”和“删”完整代码链

前端 [ListingDetailView.vue](../frontend/src/views/ListingDetailView.vue) 中的 `toggleFavorite()` 根据当前是否已收藏，决定调用：

```js
await listingApi.addFavorite(listingId.value)      // PUT /api/favorites/{id}
await listingApi.removeFavorite(listingId.value)   // DELETE /api/favorites/{id}
```

收藏页 [FavoritesView.vue](../frontend/src/views/FavoritesView.vue) 中的 `remove(item)` 调用 `listingApi.removeFavorite`，成功后提示并 `await load()` 重新加载列表。

后端 [remove_favorite()](../backend/app/listings.py#L155)：

```python
@router.delete("/favorites/{listing_id}", status_code=204, summary="取消收藏")
def remove_favorite(listing_id: ID, db: DB, user: Student):
    db.execute(
        "DELETE FROM favorite WHERE user_id=%s AND listing_id=%s",
        (user["user_id"], listing_id),
    )
```

要点：

- 删除的是 `favorite` 表；
- `user_id` 来自当前登录 token，用户只能取消自己的收藏；
- 成功返回 204；请求事务提交；
- 收藏用的是联合主键 `(user_id, listing_id)`，因此同一用户不能重复收藏同一挂牌。

### 2.2 为什么挂牌不提供硬删除

挂牌关联订单、评价、改价审计和 AI 建议；硬删除会破坏历史。因此：

- 页面只提供下架（`status='OFFLINE'`）；
- `DELETE /api/listings/{id}` 不存在；
- 清理测试数据时，要先查 `trade_order`、`ai_advice` 等引用，确认没有依赖后才能删基表。

---

## 3. 主键

16 张基础表都有主键。示例：

| 表 | 主键 |
|---|---|
| `student_user` | `user_id` |
| `listing` | `listing_id` |
| `listing_photo` | `photo_id` |
| `trade_order` | `order_id` |
| `order_event` | `event_id` |
| `review` | `review_id` |
| `ai_advice` | `advice_id` |
| `favorite` | 联合主键 `(user_id, listing_id)` |
| `user_role` | 联合主键 `(user_id, role_id)` |

`listing_id`、`order_id` 等是 `AUTO_INCREMENT` 自增主键；发布教材后详情页地址 `/listings/953` 最后的数字就是 `listing_id`。

查全部主键：

```sql
SELECT TABLE_NAME, COLUMN_NAME, ORDINAL_POSITION
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'bookcycle' AND CONSTRAINT_NAME = 'PRIMARY'
ORDER BY TABLE_NAME, ORDINAL_POSITION;
```

DataGrip：展开 `bookcycle → 表 → 选择表`，在“主键”或 DDL 中查看。

---

## 4. 外键

常用外键：

- `listing.book_id → book.book_id`
- `listing.seller_id → student_user.user_id`
- `trade_order.listing_id → listing.listing_id`
- `trade_order.buyer_id → student_user.user_id`
- `trade_order.seller_id → student_user.user_id`
- `review.order_id → trade_order.order_id`
- `listing_photo.listing_id → listing.listing_id`
- `ai_advice.listing_id → listing.listing_id`

查全部外键：

```sql
SELECT TABLE_NAME, COLUMN_NAME, CONSTRAINT_NAME,
       REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE TABLE_SCHEMA = 'bookcycle'
  AND REFERENCED_TABLE_NAME IS NOT NULL
ORDER BY TABLE_NAME;
```

或：

```sql
SHOW CREATE TABLE trade_order;
```

外键删除规则关键点：

- `listing_photo`、`favorite` 对 `listing` 为 `CASCADE`：挂牌删除时自动清理；
- `trade_order`、`ai_advice` 对 `listing` 为 `RESTRICT`：有订单或 AI 留痕时阻止删除挂牌；
- 插入不存在的 `book_id`、`seller_id`、`order_id` 会被 MySQL 拒绝（`foreign key constraint fails`）。

---

## 5. 索引

索引不是单独的表，而是数据库为表维护的数据结构；定义保存在 `db/` 脚本中，运行后由 MySQL 管理。

- [db/01_tables.sql](../db/01_tables.sql)：主键、唯一索引、建表内联索引
- [db/02_indexes.sql](../db/02_indexes.sql)：额外创建的复合索引、函数演示索引

DataGrip：选中表 → Indexes；或 SQL：

```sql
SHOW INDEX FROM listing;
```

常用索引：

| 索引 | 所在表 | 用途 |
|---|---|---|
| `uq_user_student_no` | `student_user` | 学号唯一 |
| `uq_user_phone_fingerprint` | `student_user` | 手机号 HMAC 指纹唯一 |
| `uq_book_isbn` | `book` | ISBN 唯一 |
| `uq_order_no` | `trade_order` | 订单号唯一 |
| `uq_order_idempotency` | `trade_order` | 幂等键唯一 |
| `uq_review_order` | `review` | 一单一评 |
| `uq_active_order_listing` | `trade_order` | `active_listing_id` 唯一，一条挂牌至多一个有效订单 |
| `ix_listing_status_campus_created` | `listing` | 首页按状态、校区筛选和排序 |
| `ix_order_status_expires` | `trade_order` | 超时预约扫描 |
| `idx_book_title` | `book` | 按书名查询 |
| `ix_hot_keyword` | `hot_keyword_cache` | MEMORY 表的 HASH 索引 |

验证索引被使用：

```sql
EXPLAIN SELECT listing_id, sale_price
FROM listing
WHERE status = 'AVAILABLE' AND campus = '东校区'
ORDER BY created_at DESC
LIMIT 10;
```

当前 `EXPLAIN` 结果显示使用了 `ix_listing_status_campus_created`（`type=ref`，`Extra=Using where; Backward index scan`）。

`uq_active_order_listing` 对应的关键结构：

```sql
active_listing_id BIGINT UNSIGNED GENERATED ALWAYS AS (
  CASE
    WHEN status IN ('RESERVED', 'CONFIRMED', 'COMPLETED')
    THEN listing_id
  END
) STORED,
UNIQUE KEY uq_active_order_listing (active_listing_id)
```

订单处于有效状态时该列等于 `listing_id`，取消或过期时变成 `NULL`。MySQL 唯一索引允许多个 `NULL`，所以历史关闭订单可以共存，但同一挂牌只能存在一个有效订单。

---

## 6. 视图

| 视图 | 特性 | 用途 |
|---|---|---|
| `v_available_listing` | 只选 `status='AVAILABLE'` 的挂牌，带 `WITH CHECK OPTION` 的可更新视图 | 卖家改价、修改描述等 |
| `v_public_listing` | 多表 JOIN 的只读公开视图 | 首页、教材详情、公开查询 |
| `v_course_price_stats` | 已完成订单按课程/成色聚合 | 数据洞察、课程成交价 |
| `v_ai_price_sample` | 已完成订单价格 + 有效挂牌价格，带书目/课程/分类/成色 | AI 估价取样，不暴露用户身份 |

展示：

```sql
SHOW FULL TABLES FROM bookcycle WHERE TABLE_TYPE = 'VIEW';
SELECT * FROM v_public_listing ORDER BY listing_id DESC LIMIT 10;
SELECT * FROM v_course_price_stats LIMIT 10;
SELECT * FROM v_ai_price_sample LIMIT 10;
SHOW CREATE VIEW v_public_listing;
```

注意：`v_public_listing` 是多表 JOIN 视图，不能 DELETE/UPDATE；要改数据去基表或走业务 API。

---

## 7. 存储过程、触发器与“调用”

### 7.1 存储过程和调用链

| 存储过程 | 作用 |
|---|---|
| `sp_claim_listing(p_listing_id, p_buyer_id, p_idempotency_key)` | 锁定挂牌、校验状态和买卖双方、处理幂等键、创建订单；同键重试返回原订单 |
| `sp_change_order_status(p_order_id, p_action, p_actor_id)` | 按 `CONFIRM` / `COMPLETE` / `CANCEL` 校验并推进订单状态 |
| `sp_expire_reservations(p_now)` | 批量把过期的 `RESERVED` 订单置为 `EXPIRED`，恢复挂牌 `AVAILABLE` |

预约的前后端调用链：

```text
ListingDetailView.vue 点击“预约”
  → orderApi.create() 发送 POST /api/orders，并带 Idempotency-Key
  → backend/app/orders.py 的 reserve()
  → db.call("CALL sp_claim_listing(%s,%s,%s)", ...)
  → MySQL 存储过程
```

[orders.py:28](../backend/app/orders.py#L28) 的关键代码：

```python
order = db.call(
    "CALL sp_claim_listing(%s,%s,%s)",
    (data.listing_id, user["user_id"], key),
)
```

其他调用：

```python
db.call("CALL sp_change_order_status(%s,%s,%s)", (order_id, data.action, user["user_id"]))
db.call("CALL sp_expire_reservations(NULL)")
```

过程定义在 [db/04_procedures.sql](../db/04_procedures.sql)。

### 7.2 触发器的展示

```sql
SHOW TRIGGERS FROM bookcycle;
SHOW CREATE TRIGGER trg_order_event_after_update;
```

四个触发器：

| 触发器 | 时机 | 作用 |
|---|---|---|
| `trg_order_event_after_insert` | 订单 INSERT 后 | 写第一条 `order_event`，记录 `ORDER_CREATED` |
| `trg_order_event_after_update` | 订单 UPDATE 后 | 状态变化时写 `order_event`，记录旧状态、新状态、操作者 |
| `trg_review_before_insert` | 评价 INSERT 前 | 校验订单必须完成、评价人必须是买家、被评价人必须是卖家 |
| `trg_listing_price_audit` | 挂牌 UPDATE 前 | 售价变化时要求挂牌为在售，并把旧价/新价写进 `operation_audit` |

展示触发器不要只念名字，展示效果更有说服力：

```sql
-- 订单事件：order 753 的自动时间线
SELECT event_id, order_id, old_status, new_status, reason, event_time
FROM order_event
WHERE order_id = 753
ORDER BY event_id;

-- 改价审计：listing 954 的旧价和新价
SELECT audit_id, object_id AS listing_id,
       JSON_EXTRACT(detail_json, '$.old_price') AS old_price,
       JSON_EXTRACT(detail_json, '$.new_price') AS new_price,
       created_at
FROM operation_audit
WHERE action = 'PRICE_CHANGE'
ORDER BY audit_id DESC;
```

`cx_app` 账号可能看不到触发器元数据；用 `--login-path=bookcycle-test` 的管理员连接或直接查看 `db/05_triggers.sql` 和 `information_schema.TRIGGERS`。

---

## 8. 并发控制对应代码

| 并发问题 | 机制 | 对应代码 / 对象 |
|---|---|---|
| 两个买家同时预约同一挂牌 | `sp_claim_listing` 对挂牌加锁（`SELECT ... FOR UPDATE`）；唯一索引兜底 | [db/04_procedures.sql:12](../db/04_procedures.sql#L12)、[db/01_tables.sql:160](../db/01_tables.sql#L160) |
| 同一个预约请求重复提交 | `Idempotency-Key` 请求头；`trade_order.idempotency_key` 唯一；重试返回同一订单 | [orders.py:28](../backend/app/orders.py#L28)、[db/02_indexes.sql](../db/02_indexes.sql) |
| 同一挂牌只能有一个有效订单 | `active_listing_id` 生成列 + `uq_active_order_listing` 唯一索引 | [db/01_tables.sql:160](../db/01_tables.sql#L160) |
| 两个页面同时改价 | `version` 乐观锁；`UPDATE ... WHERE version=%s`；影响行数不为 1 返回 409 `VERSION_CONFLICT` | [listings.py:122](../backend/app/listings.py#L122) |
| 事务失败产生半写入 | 请求级 `transaction()`，READ COMMITTED，异常自动 rollback | [db.py:47](../backend/app/db.py#L47) |
| 过期预约占用挂牌 | `sp_expire_reservations` 批量释放 | [orders.py:90](../backend/app/orders.py#L90)、[db/04_procedures.sql:248](../db/04_procedures.sql#L248) |
| 状态变化、改价没有留痕 | 触发器自动写入 `order_event`、`operation_audit` | [db/05_triggers.sql](../db/05_triggers.sql) |
| 重复收藏 | `favorite` 联合主键 + `ON DUPLICATE KEY UPDATE` | [listings.py:149](../backend/app/listings.py#L149) |

复跑并发实验：

```powershell
.\backend\.venv\Scripts\python.exe scripts\concurrency_claim.py
.\backend\.venv\Scripts\python.exe scripts\optimistic_lock_demo.py
.\backend\.venv\Scripts\python.exe scripts\isolation_demo.py
```

它们分别验证：

- 不同买家同时预约：一个成功，一个得到 `LISTING_NOT_AVAILABLE`；
- 同一幂等键重试：两次都成功但只有一个订单；
- 同版本并发改价：一个成功，另一个得到 `VERSION_CONFLICT`；
- READ COMMITTED 下的丢失更新、脏读、不可重复读、幻读实验，以及 READ UNCOMMITTED 对照。

---

## 9. 加密、身份与密钥

| 内容 | 方式 | 代码 |
|---|---|---|
| 登录密码 | Argon2id 哈希，不可逆；登录只验证，不保存明文 | [security.py](../backend/app/security.py#L18) |
| 手机号 | AES-256-GCM 加密后存 `phone_cipher`，密文包含 nonce | [security.py:25](../backend/app/security.py#L25) |
| 手机号查重 | HMAC-SHA256 指纹 `phone_fingerprint` | [security.py:25](../backend/app/security.py#L25) |
| 手机号展示 | 只保存尾号 `phone_tail` | `student_user.phone_tail` |
| 登录令牌 | JWT Bearer，后端验证签名和角色 | `backend/app/security.py`、`auth.py` |
| 密钥 | 从后端本机环境变量读取；前端不接触 | `backend/app/config.py`、未提交的 `.env` |

展示：

```sql
SELECT student_no,
       LEFT(password_hash, 16) AS password_hash_prefix,
       LENGTH(phone_cipher) AS cipher_length,
       LEFT(phone_fingerprint, 16) AS fingerprint_prefix,
       phone_tail
FROM student_user
LIMIT 5;
```

预期观察：

- `password_hash` 是以 `$argon2id$` 开头的哈希，不是明文；
- `phone_cipher` 是二进制密文；
- 另有长度 64 的十六进制 `phone_fingerprint` 和 4 位尾号；
- 没有 `phone` 明文字段。

---

## 10. 防 SQL 注入与非法输入

口语中的“反输入”，在答辩里建议表述为“输入校验与防 SQL 注入”。

### 10.1 参数化 SQL

后端用 `%s` 占位和参数元组，例如：

```python
db.one("SELECT user_id FROM student_user WHERE student_no=%s", (data.student_no,))
```

不要直接把用户输入拼进 SQL。登录时输入 `' OR 1=1 --` 也只会被当成学号字符串，无法改变查询结构。

### 10.2 Pydantic 校验

- 请求模型 `extra="forbid"`，禁止多余字段；
- 登录学号限 4—20 位数字，密码最小长度 8，使用 `SecretStr`；
- 发布价格必须大于 0，且 `sale_price <= original_price`；
- 校区、昵称、描述、图片 URL 等都有长度/格式限制；
- 见 [listings.py](../backend/app/listings.py) 和 [auth.py](../backend/app/auth.py)。

### 10.3 数据库约束兜底

- `CHECK`：售价、原价、订单金额、评分范围、买卖双方不同；
- `UNIQUE`：学号、ISBN、订单号、幂等键、一单一评、手机号指纹；
- `FOREIGN KEY`：必须引用存在的书目、用户和订单；
- `ENUM`：挂牌状态、订单状态、成色只能取允许值；
- 触发器：非法评价、非法改价会被 `SIGNAL` 拒绝。

### 10.4 身份、权限与错误处理

- JWT 验证用户身份；只能改自己的挂牌、取消自己的收藏；
- 管理员接口使用 `Admin` 依赖，普通学生不能调用；
- 应用 RBAC 与数据库账号 DAC 是两层；
- 错误统一映射为业务错误码，不把数据库异常或密钥原样返回前端。

---

## 11. 特色功能怎么讲

1. **一条挂牌至多一个有效订单**：
   用 `active_listing_id` STORED 生成列 + 唯一索引 + 存储过程行锁；不是只靠后端 if。

2. **交易全程留痕**：
   `order_event` 记录订单状态时间线，`operation_audit` 记录改价和恢复演练，`ai_advice` 记录模型、提示词版本、结果摘要和耗时。

3. **真实 AI 估价和可控回退**：
   后端按同 ISBN/课程/分类逐级取样本，调用 DeepSeek；提示词 `price-v2`，响应经服务端校验后写到 `ai_advice`。超时、HTTP 错误、截断或非法 JSON 会返回 `fallback_code` 并回退规则估价。真实 API 和浏览器都曾成功，密钥只来自环境变量。

4. **四个最小权限数据库账号**：
   `cx_app` 做日常读写；`cx_ai_reader` 只能读 `v_ai_price_sample`；`cx_report_reader` 只读报表视图；`cx_backup` 只做备份相关操作。可以用 `SHOW GRANTS FOR CURRENT_USER();` 和越权失败错误验证。

5. **真实备份恢复**：
   表级 SQL 导出与影子表恢复、mysqldump 隔离恢复、隔离副本中删除评价后的恢复演练、mysqlimport 导入、每天 23:30 的 Windows 计划任务；管理员页面三个按钮都调用真实后端。

6. **MEMORY + HASH 热词缓存**：
   `hot_keyword_cache` 使用 MEMORY 引擎和 HASH 索引；搜索时用 `INSERT ... ON DUPLICATE KEY UPDATE` 更新命中数。

---

## 12. 推荐答辩演示顺序

1. 用买家账号登录 → 首页搜索 → 打开教材详情，对应 `v_public_listing` 视图；
2. 点收藏/取消收藏 → 查 `favorite` 表，展示增/删；
3. 发布教材 → 查 `listing`、`listing_photo`，展示主键和详情 URL；
4. 预约 → 查 `trade_order`、`order_event`，展示存储过程调用和触发器；
5. 我的挂牌改价 → 查 `operation_audit` 的 `PRICE_CHANGE`，展示乐观锁和审计；
6. 运行并发脚本 → 展示抢单、幂等、版本冲突、隔离实验；
7. 管理员验收中心 → 整库备份 → 恢复最近成功备份 → 查 `backup_record` 和 `operation_audit` 的 `RESTORE_DRILL`；
8. 查 `information_schema`/`SHOW INDEX`/`SHOW CREATE TABLE` → 展示主键、外键、索引；
9. 查 `student_user` 的密码哈希、手机号密文/指纹/尾号 → 展示加密；
10. 最后总结四层：JWT/RBAC、数据库最小权限、参数化 SQL、密码和手机号加密。

---

## 13. 参考文件

- [启动、调库与增删改查入门](database-crud-guide.md)
- [最终报告](report.md)
- [接口说明](api.md)
- [数据字典](data_dictionary.md)
- [S1—S21 验收对照](acceptance.md)
- [后端数据库封装](../backend/app/db.py)
- [挂牌与收藏后端](../backend/app/listings.py)
- [订单与过程调用后端](../backend/app/orders.py)
- [安全与加密实现](../backend/app/security.py)
- [建表脚本](../db/01_tables.sql)、[索引脚本](../db/02_indexes.sql)、[视图脚本](../db/03_views.sql)、[过程脚本](../db/04_procedures.sql)、[触发器脚本](../db/05_triggers.sql)
- [并发与备份实验脚本说明](../scripts/README.md)
