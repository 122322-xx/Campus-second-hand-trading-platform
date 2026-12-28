# 书循环：启动、调库与增删改查入门

本文面向没有学过数据库的同学，按“先启动系统、再直接查库、最后看懂项目代码”的顺序说明。读完应能完成：

- 打开书循环页面并走通一次预约流程；
- 用 MySQL 命令行查看 `bookcycle` 数据库；
- 自己写 `SELECT`、`INSERT`、`UPDATE`、`DELETE`；
- 看懂项目里页面 → 接口 → SQL 的调用链。

> 本文以本机已验证的 Windows 环境为例：MySQL 8.0.46 隔离实例在 `127.0.0.1:3307`，后端 `8000`，前端 `5173`。换电脑或换目录时，需要同步调整仓库路径、数据库端口和 MySQL 登录配置。

## 1. 先理解三层关系

可以把数据库想成一个 Excel 文件：

- **数据库**：整个 `bookcycle` 库；
- **表**：像工作表，例如 `student_user`、`listing`、`trade_order`；
- **行**：一条记录，例如一本挂牌；
- **列**：记录里的字段，例如 `listing_id`、`sale_price`、`status`；
- **主键**：每一行的唯一编号，例如 `listing_id`；
- **SQL**：向数据库发出查询和修改的指令。

本项目的调用关系：

```text
Vue 页面（http://127.0.0.1:5173）
        ↓ Axios 发送 HTTP 请求
FastAPI 后端（http://127.0.0.1:8000/api）
        ↓ Python mysql-connector-python 执行 SQL
MySQL 数据库 bookcycle（本机 127.0.0.1:3307）
```

**浏览器不直接连接 MySQL。** 点“收藏”“预约”“改价”时，先请求后端接口，再由后端在一个数据库事务里执行 SQL。数据库密码和 AI key 只留在后端本机配置。

## 2. 启动系统

在仓库根目录打开三个 PowerShell 窗口，依次启动数据库、后端和前端。

```powershell
Set-Location 'D:\deepseek工作区\数据库实验校园平台'
```

### 2.1 启动本机 MySQL 隔离实例（3307）

```powershell
$base = Join-Path $env:LOCALAPPDATA 'BookCycleTest\mysql'
$exe = 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe'
$secure = ($base.Replace('\','/') + '/uploads')
& $exe --datadir="$base\data" --port=3307 --bind-address=127.0.0.1 --secure-file-priv="$secure" --local-infile=1 --console --log-error="$base\server.err" --pid-file="$base\server.pid"
```

这个窗口会被 MySQL 占用，保持运行。`--secure-file-priv` 和 `--local-infile=1` 是备份恢复、CSV 演练需要的设置。

> 本机 `3306` 上还有系统自带的 MySQL 服务；本文和当前项目的 `backend/.env` 使用 `3307`，不要混淆。其他电脑如果只有一个 MySQL 实例，按自己的 `DB_PORT` 为准。

### 2.2 启动后端

```powershell
$env:DEEPSEEK_API_KEY = [Environment]::GetEnvironmentVariable('DEEPSEEK_API_KEY','User')
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

- 第一行把本机用户环境变量中的 DeepSeek key 交给后端进程，不会把 key 写进文件。即使不调用 AI，后端也靠本地 `.env` 连接数据库。
- 检查数据库连接：打开 <http://127.0.0.1:8000/health/db>，应返回 `{"database":"ok"}`。
- 接口文档：<http://127.0.0.1:8000/docs>。

### 2.3 启动前端

```powershell
$node = Join-Path $env:LOCALAPPDATA 'Programs\node-v22.24.0-win-x64'
$env:Path = "$node;$env:Path"
Set-Location frontend
npm.cmd run dev
```

打开 <http://127.0.0.1:5173>。默认请求 `http://127.0.0.1:8000/api`；如需改接口地址，复制 `frontend/.env.example` 为 `frontend/.env.local` 后修改 `VITE_API_BASE_URL`。

### 2.4 演示账号

| 用途 | 学号 |
|---|---|
| 买家 | `2026000005` |
| 卖家 | `2026000004` |
| 管理员 | `2026000001` |
| 审计员（只读） | `2026000003` |

统一演示密码为 `BookCycle@2026`。登录页点击演示账号按钮会自动填学号和密码。

### 2.5 页面演示顺序

1. 用买家 `2026000005` 登录，在首页搜索教材，进入详情，收藏并预约。
2. 换卖家 `2026000004`，在我的订单中确认、完成。
3. 换回买家，在订单详情中评分、评价。
4. 在 `/insights` 看数据洞察，在 `/ai` 看 AI 估价。
5. 用管理员 `2026000001` 登录 `/admin`，查看验收中心、备份与恢复。
6. 用审计员 `2026000003` 登录，可以看到只读的验收中心。

页面没有任意 SQL 输入框；要自己写 SQL，使用下文的 MySQL 命令行。

## 3. 直接进入数据库

### 3.1 登录 MySQL 命令行

再打开一个 PowerShell 窗口：

```powershell
Set-Location 'D:\deepseek工作区\数据库实验校园平台'

$mysql = 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'
& $mysql --login-path=bookcycle-test --default-character-set=utf8mb4 bookcycle
```

说明：

- `--login-path=bookcycle-test` 是这台电脑预先保存的 MySQL 登录配置，代表 `root@127.0.0.1:3307`。这是本机学习、排查用账号；
- 后端应用使用的是限制权限的 `cx_app`，连接参数来自未提交的本地配置（字段见 [backend/.env.example](../backend/.env.example)）；
- 不要在其他电脑照搬本机专用登录配置，也不要把真实密码写进 SQL 或文档；
- 出现 `mysql>` 提示符就表示接上了 `bookcycle` 库。

### 3.2 认识提示符

```text
mysql> SHOW TABLES;
```

- `mysql>`：可以输入一条新 SQL；
- 每条 SQL 以英文分号 `;` 加回车结束并执行；
- 如果看到 `->`：上一条语句还没有结束，MySQL 在等你继续输入；
- 如果误输入了 `->`：输入 `\c` 回车取消当前语句，或按 Ctrl+C；
- 退出：`exit;`。

截图里曾出现这样的错误：

```text
mysql> show tables
    ->
    -> SHOW TABLES
    -> SHOW TABLES;
ERROR 1064 ... near 'SHOW TABLES SHOW TABLES SHOW TABLES'
```

原因不是数据库坏了，而是第一条 SQL 没加分号，后面几次输入被拼成了一条语句。正确做法是只输入一次 `SHOW TABLES;`。

### 3.3 查看表和数据

```sql
SHOW TABLES;
```

`SHOW TABLES;` 会把基础表和视图一起列出来。本库有 16 张基础表：`student_user`、`sys_role`、`user_role`、`category`、`course`、`book`、`listing`、`listing_photo`、`favorite`、`trade_order`、`order_event`、`review`、`ai_advice`、`operation_audit`、`backup_record`、`hot_keyword_cache`；另有 4 个视图：`v_available_listing`、`v_public_listing`、`v_course_price_stats`、`v_ai_price_sample`。

看一张表的结构：

```sql
DESCRIBE category;
```

看前 10 条分类：

```sql
SELECT category_id, category_name, description
FROM category
LIMIT 10;
```

查当前在售教材：

```sql
SELECT listing_id, title, sale_price, condition_grade
FROM v_public_listing
ORDER BY sale_price ASC
LIMIT 10;
```

条件查询：

```sql
SELECT listing_id, title, sale_price
FROM v_public_listing
WHERE course_code = 'CS101'
ORDER BY sale_price ASC;
```

字段含义：

- `SELECT` 后写要看的列，`*` 表示所有列；
- `FROM` 后写表或视图；
- `WHERE` 过滤条件；
- `ORDER BY` 排序，`ASC` 升序、`DESC` 降序；
- `LIMIT` 限制返回行数；
- `v_public_listing` 是视图而不是基础表。视图可以理解为数据库里保存的一段 `SELECT` 查询，首页和详情读它，避免把敏感字段暴露给页面。

## 4. 增删改查基础

| 操作 | SQL 指令 | 作用 |
|---|---|---|
| 增 | `INSERT` | 插入新行 |
| 查 | `SELECT` | 查询数据 |
| 改 | `UPDATE` | 修改已有行 |
| 删 | `DELETE` | 删除行 |

### 4.1 查 SELECT

```sql
SELECT category_id, category_name
FROM category
WHERE category_name = '计算机';
```

### 4.2 增 INSERT

向分类表插入一个临时分类：`category_id` 是自增主键，所以不用手填。

```sql
INSERT INTO category(category_name, description, sort_order)
VALUES ('数据库入门练习', '用于练习增删改查', 999);
```

### 4.3 改 UPDATE

```sql
UPDATE category
SET description = '我已经学会 UPDATE'
WHERE category_name = '数据库入门练习';
```

**`WHERE` 不能漏。** 不写 `WHERE` 会改整张表。

### 4.4 删 DELETE

```sql
DELETE FROM category
WHERE category_name = '数据库入门练习';
```

**同样不要不带 `WHERE` 执行 `DELETE`。** 还要注意外键：如果分类下面已有书目，数据库会拒绝删除，避免留下没有分类的书。

### 4.5 新手安全练习

下面的操作放在事务里，最后 `ROLLBACK` 撤销，不改动原有数据。请在 MySQL 中输入：

```sql
START TRANSACTION;

INSERT INTO category(category_name, description, sort_order)
VALUES ('数据库入门练习_2026', '临时练习数据', 999);

SELECT category_id, category_name, description
FROM category
WHERE category_name = '数据库入门练习_2026';

UPDATE category
SET description = '修改后的说明'
WHERE category_name = '数据库入门练习_2026';

SELECT category_id, category_name, description
FROM category
WHERE category_name = '数据库入门练习_2026';

DELETE FROM category
WHERE category_name = '数据库入门练习_2026';

SELECT *
FROM category
WHERE category_name = '数据库入门练习_2026';

ROLLBACK;
```

预期：插入后能查到 1 行，更新后 `description` 变化，删除后查不到，`ROLLBACK` 后恢复练习前状态。

- `START TRANSACTION`：开始事务，把一组 SQL 暂存；
- `COMMIT`：确认保存；
- `ROLLBACK`：撤销事务中的全部修改。

如果以后要真正保存修改，把最后的 `ROLLBACK` 改为 `COMMIT`。练习名称如果已存在，会触发唯一的 `Duplicate entry` 错误；换一个名称即可。

### 4.6 常见报错

- `Duplicate entry`：唯一约束冲突，例如分类名重复；
- `foreign key constraint fails`：其他表引用了这条数据，不能直接删除；
- `You have an error in your SQL syntax`：常见原因是缺分号、拼错表名或字段名；
- 忘记写 `WHERE`：`UPDATE` / `DELETE` 会影响整表。

## 5. 项目里怎样调用数据库

### 5.1 后端连接与封装

数据库连接参数由 [backend/app/config.py](../backend/app/config.py) 从本地 `.env` 读取。每个请求通过 [backend/app/db.py](../backend/app/db.py) 的 `DB` 依赖拿到短连接；`transaction()` 自动提交或回滚，并把隔离级别设为 READ COMMITTED。

| 方法 | 用途 |
|---|---|
| `db.all(sql, params)` | 查询多行，返回列表 |
| `db.one(sql, params)` | 查询一行，返回字典或 `None` |
| `db.insert(sql, params)` | 执行 INSERT，返回自增主键 |
| `db.execute(sql, params)` | 执行 UPDATE / DELETE，返回影响行数 |
| `db.call(sql, params)` | 调用存储过程 |

后端路由里的用法示例：

```python
rows = db.all(
    "SELECT listing_id, title, sale_price FROM v_public_listing "
    "WHERE course_code=%s LIMIT %s",
    ("CS101", 10),
)
```

- 用 `%s` 占位并把值放在元组里，不要把用户输入直接拼进 SQL；
- 成功退出 `transaction()` 自动提交，抛异常自动回滚；
- 公开查询、下单等业务流程都遵循同一个 DB 封装，不使用 ORM。

### 5.2 用项目自己的 Python 环境查一条数据

先启动 3307 数据库，并在仓库根目录运行：

```powershell
@'
import sys
sys.path.insert(0, "backend")
from app.db import transaction

with transaction() as db:
    rows = db.all(
        "SELECT listing_id, title, sale_price FROM v_public_listing "
        "ORDER BY listing_id LIMIT 5"
    )
    for row in rows:
        print(row)
'@ | .\backend\.venv\Scripts\python.exe -
```

这是只读查询；它会走 FastAPI 后端同一套配置与数据库封装。

### 5.3 用 Swagger 调接口

启动后端后打开 <http://127.0.0.1:8000/docs>：

1. 找 `POST /api/auth/login`，填入演示学号和密码，执行后复制返回的 `access_token`；
2. 点右上角 `Authorize`，粘贴 token 本身，不需要加 `Bearer `；
3. 再调 `/api/listings`、`/api/favorites/832`、`/api/orders` 等接口。

也可以用 PowerShell：

```powershell
$login = Invoke-RestMethod -Method Post `
  -Uri 'http://127.0.0.1:8000/api/auth/login' `
  -ContentType 'application/json' `
  -Body '{"student_no":"2026000005","password":"BookCycle@2026"}'

$headers = @{ Authorization = "Bearer $($login.access_token)" }

Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/favorites' -Headers $headers |
  ConvertTo-Json -Depth 5
```

接口的字段、错误码和分页约定见 [api.md](api.md)。

### 5.4 一次前端请求经过哪些文件

```text
Vue 组件（如 views/AiPricingView.vue 或 views/ListingDetailView.vue）
  ↓ 调用
frontend/src/api/index.js 中的 listingApi / orderApi / ...
  ↓ Axios 实例
frontend/src/api/http.js 自动加 Authorization，解包响应
  ↓ HTTP JSON
backend/app/main.py 挂载 /api 路由
  ↓
backend/app/listings.py、orders.py 等路由，注入 db: DB
  ↓
backend/app/db.py 执行参数化 SQL
  ↓
MySQL bookcycle
```

核心文件：

- 前端接口封装：[frontend/src/api/index.js](../frontend/src/api/index.js)
- Axios 配置：[frontend/src/api/http.js](../frontend/src/api/http.js)
- 挂牌、收藏：[backend/app/listings.py](../backend/app/listings.py)
- 订单、评价、存储过程：[backend/app/orders.py](../backend/app/orders.py)
- 数据库封装：[backend/app/db.py](../backend/app/db.py)

## 6. 项目里的增删改查

| 操作 | 页面 / 接口 | 后端实际执行的 SQL |
|---|---|---|
| 查 | `GET /api/listings`，首页搜索 | `SELECT ... FROM v_public_listing` |
| 查 | `GET /api/orders`，我的订单 | 查询 `trade_order`、`order_event`、`review` |
| 增 | `POST /api/listings`，发布教材 | `INSERT INTO listing(...)`，再插入 `listing_photo` |
| 增 | `PUT /api/favorites/{listing_id}`，收藏 | `INSERT INTO favorite(...) ON DUPLICATE KEY UPDATE ...` |
| 增 | 管理员 `POST /api/categories` 等 | `INSERT INTO category` / `course` / `book` |
| 改 | `PATCH /api/listings/{id}`，改价或上下架 | 带 `version` 的 `UPDATE v_available_listing`；版本不对返回 409 |
| 改 | `PATCH /api/auth/me`，改资料 | `UPDATE student_user` |
| 删 | `DELETE /api/favorites/{listing_id}`，取消收藏 | `DELETE FROM favorite WHERE user_id=%s AND listing_id=%s` |
| 删 | 编辑挂牌时替换图片 | `DELETE FROM listing_photo` 后再插入新图片 |
| 预约 | `POST /api/orders` | `CALL sp_claim_listing(...)` |

### 6.1 完整例子：收藏一本教材

1. 页面点击收藏，前端调用 `listingApi.addFavorite(832)`。
2. 实际发出 `PUT /api/favorites/832`，带 `Authorization: Bearer ...`。
3. 后端校验登录身份和挂牌存在，然后执行：

```sql
INSERT INTO favorite(user_id, listing_id)
VALUES (%s, %s)
ON DUPLICATE KEY UPDATE created_at = created_at;
```

`%s` 由后端绑定为当前用户 ID 和挂牌 ID。`ON DUPLICATE KEY UPDATE` 配合唯一约束，使重复收藏不新增第二行。

4. 成功返回 HTTP 204，页面显示“已收藏”。
5. 取消收藏执行：

```sql
DELETE FROM favorite
WHERE user_id = %s AND listing_id = %s;
```

### 6.2 改价为什么要版本号

卖家改价走 `PATCH /api/listings/{id}`，后端执行：

```sql
UPDATE v_available_listing
SET sale_price = ...,
    description = ...,
    version = version + 1
WHERE listing_id = %s AND seller_id = %s AND version = %s;
```

如果影响行数不是 1，说明状态或版本已被别处修改，返回 `409 VERSION_CONFLICT`。这就是乐观锁：不让两个页面互相覆盖。

### 6.3 预约为什么不能直接写表

预约走 `POST /api/orders` 并携带 `Idempotency-Key` 请求头，后端调用存储过程：

```sql
CALL sp_claim_listing(%s, %s, %s);
```

存储过程负责行锁、检查挂牌是否在售、检查幂等键、生成订单和订单事件。直接 `INSERT INTO trade_order` 会绕过这些规则，容易超卖或留下脏数据。

### 6.4 项目里的“删”是有限制的

- 取消收藏：`DELETE FROM favorite`。
- 挂牌不硬删除。页面上的“下架”是把 `listing.status` 改成 `OFFLINE`，保留历史订单、评价和审计。
- 分类、课程、书目属于基础数据，没有任意删除入口；删除被引用的记录会被外键约束拒绝。这是正常保护，不是 bug。

### 6.5 数据库对象和业务规则

- **约束**：主键、唯一约束、外键、CHECK 由 MySQL 强制执行，例如重复收藏、买家等于卖家、非法价格会被拒绝。
- **视图**：`v_public_listing` 用于公开搜索；`v_course_price_stats` 用于统计；`v_ai_price_sample` 是 AI 取样视图。
- **存储过程**：预约和订单状态流转在 `db/04_procedures.sql`。
- **触发器**：订单事件、改价审计、评价校验在 `db/05_triggers.sql`。

这些对象的定义在 [data_dictionary.md](data_dictionary.md)、[db/03_views.sql](../db/03_views.sql)、[db/04_procedures.sql](../db/04_procedures.sql)、[db/05_triggers.sql](../db/05_triggers.sql)。

## 7. 记忆卡片

| 目标 | MySQL 里写 | 项目里对应的接口/文件 |
|---|---|---|
| 看表 | `SHOW TABLES;` | — |
| 看字段 | `DESCRIBE category;` | 数据字典 `data_dictionary.md` |
| 查 | `SELECT ... FROM ... WHERE ...;` | `GET /api/listings` |
| 增 | `INSERT INTO 表(列...) VALUES (...);` | `POST /api/listings`、`PUT /api/favorites/{id}` |
| 改 | `UPDATE 表 SET 列=值 WHERE 条件;` | `PATCH /api/listings/{id}` |
| 删 | `DELETE FROM 表 WHERE 条件;` | `DELETE /api/favorites/{id}` |
| 调用存储过程 | `CALL 过程名(...);` | `POST /api/orders` |
| 提交/撤销 | `COMMIT;` / `ROLLBACK;` | `transaction()` 自动处理 |

## 8. 新手容易踩的坑

- 每条 SQL 末尾要有英文分号；看到 `->` 说明上一条还没结束，输入 `\c` 可取消。
- 修改和删除一定先写 `WHERE`；可用 `SELECT` 先预览要影响哪些数据。
- 不要直接改 `trade_order`，应调用预约/状态接口。
- 不要改本地 `.env`、`backend/.env` 里的密码或提交这些文件；截图、日志、文档里都不要出现真实密钥。
- 学习练习只在本机合成测试库操作，不要执行 `DROP DATABASE`、`TRUNCATE` 或整表 `DELETE`。
- 如果后端报数据库连接失败，先确认 3307 的 MySQL 已启动，再访问 <http://127.0.0.1:8000/health/db>。
- 如果端口被占用，通常说明对应的 MySQL、后端或 Vite 已在运行，不必重复启动。

## 9. 继续阅读

- [接口手册](api.md)：所有 HTTP 接口的字段与错误处理。
- [数据字典](data_dictionary.md)：16 张表的字段和关系。
- [第 3 棒交接](handoff-3.md)：完整的页面 demo 步骤和截图。
- [README](../README.md)：项目总览与启动入口。
- [db/01_tables.sql](../db/01_tables.sql) 至 [db/05_triggers.sql](../db/05_triggers.sql)：建表、索引、视图、存储过程和触发器。
