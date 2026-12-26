# 数据字典

> 项目：书循环——校园二手教材预约与循环平台  
> 版本：v1.1（逻辑设计稿，对齐四棒接力）  
> 状态：表结构由阶段二 `db/` 脚本在 MySQL 8.0.35 建立并验证；B/C/D 已分别补齐应用层、前端与 DAC/备份。最终验收见 [acceptance.md](acceptance.md) 与 [handoff-4.md](handoff-4.md)。
> 设计主责：A；实现协作：B（存储过程、触发器、并发）、D（DCL、备份）；复核：B、C、D  
> 配套文档：[ER 图](er.md)、[需求规格说明](requirements.md)、[验收对照](acceptance.md)、[四棒接力顺序表](project_order.md)

## 1. 数据库与命名约定

| 项目 | 约定 |
|---|---|
| 数据库名 | `bookcycle` |
| 字符集 / 排序规则 | `utf8mb4` / `utf8mb4_0900_ai_ci` |
| 存储引擎 | 除 `hot_keyword_cache` 使用 MEMORY 外，其余表使用 InnoDB |
| 主码 | 单列自增整数为主；联合主码仅用于用户角色和收藏等附属表 |
| 编号类型 | 大多数业务编号使用 `BIGINT UNSIGNED`；分类/角色使用 `SMALLINT UNSIGNED`，课程使用 `INT UNSIGNED` |
| 金额 | 统一 `DECIMAL(10,2)`，不使用 FLOAT/DOUBLE |
| 时间 | `DATETIME`，由应用或数据库当前时间写入；审计时间保留数据库默认值 |
| 状态 | 使用 ENUM 限定取值；应用层仍需校验状态转换权限 |
| 布尔值 | 当前设计不单独设置布尔字段，优先使用状态和关联表表达 |
| 外码 | 历史数据 `ON DELETE RESTRICT`；附属数据可 `CASCADE`；可选操作人 `SET NULL` |
| 命名 | 表名、字段名用 snake_case；唯一约束 `uq_`，普通索引 `ix_`，检查约束 `chk_`，触发器 `trg_`，存储过程 `sp_` |
| 敏感信息 | 密码、手机号明文、密钥不进入任何业务表；公开视图不暴露敏感字段 |

**表数量：** 13 张业务与权限表（`student_user`、`sys_role`、`user_role`、`category`、`course`、`book`、`listing`、`listing_photo`、`favorite`、`trade_order`、`order_event`、`review`、`ai_advice`）+ 3 张支撑表（`operation_audit`、`backup_record`、`hot_keyword_cache`）。

## 2. 表清单

| 序号 | 表名 | 类别 | 用途 | 主码 | 关键约束 |
|---|---|---|---|---|---|
| 1 | `student_user` | 业务/账户 | 学生用户、登录和隐私字段 | `user_id` | 学号唯一、手机号指纹唯一、软删除 |
| 2 | `sys_role` | 业务/权限 | 角色字典 | `role_id` | 角色编码唯一 |
| 3 | `user_role` | 业务/权限 | 用户—角色多对多 | `user_id, role_id` | 联合主码，用户级联、角色受限 |
| 4 | `category` | 业务/教材 | 教材分类 | `category_id` | 分类名称唯一 |
| 5 | `course` | 业务/教材 | 课程 | `course_id` | 课程代码唯一 |
| 6 | `book` | 业务/教材 | 书目 | `book_id` | ISBN 唯一；建表时创建书名索引 |
| 7 | `listing` | 业务/交易 | 卖家发布的教材挂牌 | `listing_id` | 价格检查、状态、版本号、复合筛选索引 |
| 8 | `listing_photo` | 业务/教材 | 挂牌图片 | `photo_id` | 随挂牌级联删除 |
| 9 | `favorite` | 业务/交易 | 用户收藏挂牌 | `user_id, listing_id` | 联合主码，防重复收藏，可级联 |
| 10 | `trade_order` | 业务/交易 | 预约与订单历史 | `order_id` | 订单号/幂等键唯一；有效订单唯一；金额快照 |
| 11 | `order_event` | 业务/交易 | 订单状态审计事件 | `event_id` | 订单限制删除，操作人可空 |
| 12 | `review` | 业务/交易 | 订单评价 | `review_id` | 订单唯一、评分 1—5、仅买家对已完成订单评价 |
| 13 | `ai_advice` | 业务/扩展 | AI 估价结果留痕 | `advice_id` | 关联挂牌，输入摘要和输出 JSON |
| 14 | `operation_audit` | 支撑/审计 | 改价等敏感操作审计 | `audit_id` | 操作人可空，保留对象类型和详情 |
| 15 | `backup_record` | 支撑/运维 | 备份任务记录 | `backup_id` | 文件名、模式、校验和、状态和时间 |
| 16 | `hot_keyword_cache` | 支撑/缓存 | 热门搜索词计数 | `cache_id` | MEMORY 表，关键词 HASH 索引 |

---

## 3. 业务与权限表

### 3.1 `student_user` — 学生用户

保存账户、身份展示和隐私保护后的联系方式；用户采用软删除。

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `user_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 用户主码 |
| `student_no` | VARCHAR(20) | 否 | — | UK | 学号，唯一；软删除后不复用 |
| `nickname` | VARCHAR(50) | 否 | — | — | 公开昵称 |
| `password_hash` | VARCHAR(255) | 否 | — | — | Argon2id 编码哈希，禁止存明文 |
| `phone_cipher` | VARBINARY(255) | 否 | — | — | AES-256-GCM 密文，建议含 12 字节 nonce 和 16 字节 tag |
| `phone_fingerprint` | CHAR(64) | 否 | — | UK | HMAC-SHA256 查重指纹，小写十六进制 |
| `phone_tail` | CHAR(4) | 否 | — | — | 手机号后 4 位，用于脱敏展示 |
| `campus` | VARCHAR(50) | 否 | — | — | 常用校区 |
| `status` | ENUM('ACTIVE','SUSPENDED','DELETED') | 否 | `'ACTIVE'` | — | 账户状态；`DELETED` 为软删除 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 创建时间 |
| `updated_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 更新时间，自动更新 |

索引与约束：

- `uq_user_student_no (student_no)`、`uq_user_phone_fingerprint (phone_fingerprint)`：业务唯一键。
- `ix_user_campus_status (campus, status)`：按校区和状态筛选。
- 不保存密码明文、手机号明文、身份证件、密钥或恢复码。
- 用户被软删除后，交易与评价历史继续保留；应用层禁止其登录和发布。

### 3.2 `sys_role` — 角色字典

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `role_id` | SMALLINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 角色主码 |
| `role_code` | VARCHAR(20) | 否 | — | UK | 角色编码 |
| `role_name` | VARCHAR(50) | 否 | — | — | 角色名称 |
| `description` | VARCHAR(255) | 是 | NULL | — | 角色说明 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 创建时间 |

索引与约束：

- `uq_role_code (role_code)`。
- 计划种子角色：`STUDENT`（学生）、`ADMIN`（管理员）、`AUDITOR`（只读审计员）。

### 3.3 `user_role` — 用户角色关联

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `user_id` | BIGINT UNSIGNED | 否 | — | PK, FK | 用户外码 |
| `role_id` | SMALLINT UNSIGNED | 否 | — | PK, FK | 角色外码 |
| `granted_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 授予时间 |

索引与约束：

- 联合主码 `(user_id, role_id)`，防止重复授权。
- `FK user_id → student_user(user_id) ON DELETE CASCADE`；`FK role_id → sys_role(role_id) ON DELETE RESTRICT`。
- `ix_user_role_role (role_id)` 支撑按角色查询。

### 3.4 `category` — 教材分类

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `category_id` | SMALLINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 分类主码 |
| `category_name` | VARCHAR(50) | 否 | — | UK | 分类名称 |
| `description` | VARCHAR(255) | 是 | NULL | — | 分类说明 |
| `sort_order` | INT | 否 | 0 | — | 展示顺序 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 创建时间 |

索引与约束：`uq_category_name (category_name)`。

### 3.5 `course` — 课程

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `course_id` | INT UNSIGNED | 否 | AUTO_INCREMENT | PK | 课程主码 |
| `course_code` | VARCHAR(20) | 否 | — | UK | 课程代码 |
| `course_name` | VARCHAR(100) | 否 | — | — | 课程名称 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 创建时间 |

索引与约束：

- `uq_course_code (course_code)`。
- 课程被书目引用后不能直接删除，由外码 `RESTRICT` 保护。

### 3.6 `book` — 书目

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `book_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 书目主码 |
| `isbn` | CHAR(13) | 否 | — | UK | 规范化后的 ISBN-13，去掉分隔符，不含 X |
| `title` | VARCHAR(200) | 否 | — | — | 书名；建表时声明 `idx_book_title` |
| `author` | VARCHAR(150) | 否 | — | — | 作者 |
| `category_id` | SMALLINT UNSIGNED | 否 | — | FK | 分类外码 |
| `course_id` | INT UNSIGNED | 否 | — | FK | 课程外码 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 创建时间 |
| `updated_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 更新时间，自动更新 |

索引与约束：

- `uq_book_isbn (isbn)`。
- 建表时直接声明 `idx_book_title (title)`，对应 S11“创建表时创建索引”。
- `FK category_id → category(category_id) ON DELETE RESTRICT`；`FK course_id → course(course_id) ON DELETE RESTRICT`。
- 为两个外码声明索引，方便按课程或分类查询。
- ISBN 由应用在写入前去除空格与连字符；本课程项目按 ISBN-13 处理。

### 3.7 `listing` — 教材挂牌

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `listing_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 挂牌主码 |
| `book_id` | BIGINT UNSIGNED | 否 | — | FK | 书目外码 |
| `seller_id` | BIGINT UNSIGNED | 否 | — | FK | 卖家外码 |
| `condition_grade` | ENUM('NEW','LIKE_NEW','GOOD','FAIR','POOR') | 否 | — | — | 成色：全新/近新/良好/一般/较差 |
| `original_price` | DECIMAL(10,2) | 否 | — | — | 原价，必须大于 0 |
| `sale_price` | DECIMAL(10,2) | 否 | — | — | 售价，必须大于 0 且不大于原价 |
| `campus` | VARCHAR(50) | 否 | — | — | 交易校区 |
| `description` | TEXT | 是 | NULL | — | 教材成色和交易补充说明 |
| `status` | ENUM('AVAILABLE','RESERVED','CONFIRMED','COMPLETED','OFFLINE') | 否 | `'AVAILABLE'` | — | 挂牌状态 |
| `version` | INT UNSIGNED | 否 | 0 | — | 乐观锁版本号，每次成功改价递增 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 发布时间 |
| `updated_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 更新时间，自动更新 |

索引与约束：

- `chk_listing_original_price (original_price > 0)`。
- `chk_listing_sale_price (sale_price > 0 AND sale_price <= original_price)`。
- `ix_listing_status_campus_created (status, campus, created_at)`：首页筛选和排序的复合索引，对应 S10。
- `ix_listing_seller_status (seller_id, status)`：我的挂牌查询；`ix_listing_book (book_id)`：按书目查挂牌。
- `FK book_id → book(book_id) ON DELETE RESTRICT`；`FK seller_id → student_user(user_id) ON DELETE RESTRICT`。
- 改价仅允许在 `AVAILABLE` 状态进行，并校验版本号；成功改价后写审计。
- 状态对应关系：`AVAILABLE` 可预约；预约成功 → `RESERVED`；卖家确认 → `CONFIRMED`；订单完成 → `COMPLETED`；卖家下架 → `OFFLINE`；取消/超时由存储过程恢复为 `AVAILABLE`。

### 3.8 `listing_photo` — 挂牌图片

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `photo_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 图片主码 |
| `listing_id` | BIGINT UNSIGNED | 否 | — | FK | 挂牌外码 |
| `photo_url` | VARCHAR(500) | 否 | — | — | 图片访问地址或相对路径 |
| `sort_order` | SMALLINT UNSIGNED | 否 | 0 | — | 展示顺序 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 创建时间 |

索引与约束：

- `FK listing_id → listing(listing_id) ON DELETE CASCADE`；图片随挂牌删除。
- `ix_listing_photo_listing (listing_id, sort_order)`。
- 图片上传可后置到 P2，但表结构和外码在 S14 级联实验中可先验证。

### 3.9 `favorite` — 收藏

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `user_id` | BIGINT UNSIGNED | 否 | — | PK, FK | 收藏用户 |
| `listing_id` | BIGINT UNSIGNED | 否 | — | PK, FK | 被收藏挂牌 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 收藏时间 |

索引与约束：

- 联合主码 `(user_id, listing_id)`，同一用户对同一挂牌最多收藏一次。
- `FK user_id → student_user(user_id) ON DELETE CASCADE`，`FK listing_id → listing(listing_id) ON DELETE CASCADE`：附属数据随用户/挂牌删除。
- `ix_favorite_listing (listing_id)` 支撑查看某挂牌的收藏数。

### 3.10 `trade_order` — 交易订单

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `order_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 订单主码 |
| `order_no` | VARCHAR(32) | 否 | — | UK | 对外订单号，唯一 |
| `listing_id` | BIGINT UNSIGNED | 否 | — | FK | 被预约挂牌 |
| `buyer_id` | BIGINT UNSIGNED | 否 | — | FK | 买家 |
| `seller_id` | BIGINT UNSIGNED | 否 | — | FK | 卖家 |
| `amount` | DECIMAL(10,2) | 否 | — | — | 预约时售价快照 |
| `status` | ENUM('RESERVED','CONFIRMED','COMPLETED','CANCELLED','EXPIRED') | 否 | `'RESERVED'` | — | 订单状态 |
| `idempotency_key` | VARCHAR(64) | 否 | — | UK | 创建订单的幂等键 |
| `expires_at` | DATETIME | 否 | — | — | 预约确认截止时间 |
| `version` | INT UNSIGNED | 否 | 0 | — | 乐观锁版本号 |
| `active_listing_id` | BIGINT UNSIGNED GENERATED ALWAYS AS (...) STORED | 是 | — | UK(生成列) | 有效订单唯一约束载体；取消/过期后为 NULL |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 创建时间 |
| `updated_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 更新时间，自动更新 |

索引与约束：

- 生成列定义（实现时与数据字典保持一致）：

  ```sql
  active_listing_id BIGINT UNSIGNED GENERATED ALWAYS AS (
    CASE WHEN status IN ('RESERVED', 'CONFIRMED', 'COMPLETED')
         THEN listing_id END
  ) STORED,
  UNIQUE KEY uq_active_order_listing (active_listing_id)
  ```

- `uq_order_no (order_no)`、`uq_order_idempotency (idempotency_key)`、`uq_active_order_listing (active_listing_id)`。
- `chk_order_amount (amount > 0)`、`chk_order_parties (buyer_id <> seller_id)`。
- 历史订单查询索引：`ix_order_listing (listing_id)`、`ix_order_buyer (buyer_id)`、`ix_order_seller (seller_id)`。
- 超时处理索引：`ix_order_status_expires (status, expires_at)`。
- `FK listing_id → listing(listing_id) ON DELETE RESTRICT`；`FK buyer_id / seller_id → student_user(user_id) ON DELETE RESTRICT`。
- 订单为有效状态时，`active_listing_id = listing_id`；取消或过期后生成列为 NULL，允许重新预约。唯一索引允许多个 NULL。
- 金额是预约时的快照，后续挂牌改价不得修改历史订单金额。

### 3.11 `order_event` — 订单状态事件

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `event_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 事件主码 |
| `order_id` | BIGINT UNSIGNED | 否 | — | FK | 订单外码 |
| `old_status` | ENUM('RESERVED','CONFIRMED','COMPLETED','CANCELLED','EXPIRED') | 是 | NULL | — | 原状态；插入事件为 NULL |
| `new_status` | ENUM('RESERVED','CONFIRMED','COMPLETED','CANCELLED','EXPIRED') | 否 | — | — | 新状态 |
| `operator_id` | BIGINT UNSIGNED | 是 | NULL | FK | 操作人；系统任务为 NULL |
| `event_time` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 事件时间 |
| `reason` | VARCHAR(255) | 是 | NULL | — | 事件原因或备注 |

索引与约束：

- `FK order_id → trade_order(order_id) ON DELETE RESTRICT`；`FK operator_id → student_user(user_id) ON DELETE SET NULL`。
- `ix_order_event_order_time (order_id, event_time)`：按订单查看时间线；`ix_order_event_operator (operator_id)`。
- 由订单触发器和存储过程写入，应用不直接伪造状态历史。
- 触发器可从会话变量 `@app_user_id` 读取操作人；系统跟踪任务显式置 NULL 或任务账号。

### 3.12 `review` — 订单评价

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `review_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 评价主码 |
| `order_id` | BIGINT UNSIGNED | 否 | — | UK, FK | 被评价订单；最多一条评价 |
| `reviewer_id` | BIGINT UNSIGNED | 否 | — | FK | 评价人，必须是买家 |
| `reviewee_id` | BIGINT UNSIGNED | 否 | — | FK | 被评价人，必须是卖家 |
| `rating` | TINYINT UNSIGNED | 否 | — | — | 评分 1—5 |
| `content` | VARCHAR(1000) | 是 | NULL | — | 评价文字 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 评价时间 |

索引与约束：

- `uq_review_order (order_id)`、`chk_review_rating (rating BETWEEN 1 AND 5)`。
- `FK order_id → trade_order(order_id) ON DELETE RESTRICT`；`FK reviewer_id / reviewee_id → student_user(user_id) ON DELETE RESTRICT`。
- `ix_review_reviewee (reviewee_id, created_at)`：查看某用户收到的评价。
- 触发器在插入前校验：订单已完成、评价人是订单买家、被评价人是订单卖家。
- 不在完成订单前允许评价；订单取消/过期后不可评价。

### 3.13 `ai_advice` — AI 估价留痕

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `advice_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 建议主码 |
| `listing_id` | BIGINT UNSIGNED | 否 | — | FK | 关联挂牌 |
| `model_name` | VARCHAR(100) | 否 | — | — | 实际使用的模型名 |
| `prompt_version` | VARCHAR(32) | 否 | — | — | 提示词模板版本 |
| `input_digest` | CHAR(64) | 否 | — | — | 发送给模型的脱敏输入摘要（SHA-256） |
| `output_json` | JSON | 否 | — | — | 通过校验的结构化输出（建议价区间、理由、置信度） |
| `latency_ms` | INT UNSIGNED | 否 | — | — | 调用耗时（毫秒） |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 记录时间 |

索引与约束：

- `FK listing_id → listing(listing_id) ON DELETE RESTRICT`。
- `ix_ai_advice_listing_time (listing_id, created_at)`：查看某挂牌历史建议。
- `output_json` 只接受服务端 Pydantic 校验后的结果；模型原始异常文本不直接进入业务字段。
- 不保存手机号、学号等个人信息；输入摘要用于复查，不保存完整提示词中的敏感内容。

---

## 4. 支撑表

### 4.1 `operation_audit` — 操作审计

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `audit_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 审计主码 |
| `user_id` | BIGINT UNSIGNED | 是 | NULL | FK | 操作人；系统操作可为空 |
| `action` | VARCHAR(64) | 否 | — | — | 动作，如 `PRICE_CHANGE`、`IMPORT_CSV` |
| `object_type` | VARCHAR(32) | 否 | — | — | 对象类型，如 `LISTING`、`TRADE_ORDER` |
| `object_id` | BIGINT UNSIGNED | 是 | NULL | — | 对象编号；批量操作可为空 |
| `detail_json` | JSON | 是 | NULL | — | 操作详情，建议记录旧值/新值、来源和请求号 |
| `created_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 记录时间 |

索引与约束：

- `FK user_id → student_user(user_id) ON DELETE SET NULL`。
- `ix_audit_object_time (object_type, object_id, created_at)`、`ix_audit_user_time (user_id, created_at)`。
- 只追加，不提供应用层修改或删除接口；审计对象不设跨表外码，避免多态对象被误删。
- 改价触发器自动写入；导入和备份等管理操作由服务层写入。

### 4.2 `backup_record` — 备份记录

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `backup_id` | BIGINT UNSIGNED | 否 | AUTO_INCREMENT | PK | 备份主码 |
| `file_name` | VARCHAR(255) | 否 | — | — | 备份文件名，不含系统根路径 |
| `backup_mode` | ENUM('SQL_EXPORT','MYSQLDUMP','CLIENT_TOOL') | 否 | — | — | 表级导出、客户端导出或界面工具 |
| `checksum_sha256` | CHAR(64) | 是 | NULL | — | 备份文件 SHA-256，完成后写入 |
| `started_at` | DATETIME | 否 | CURRENT_TIMESTAMP | — | 开始时间 |
| `finished_at` | DATETIME | 是 | NULL | — | 结束时间 |
| `status` | ENUM('RUNNING','SUCCESS','FAILED') | 否 | `'RUNNING'` | — | 备份状态 |
| `operator_id` | BIGINT UNSIGNED | 是 | NULL | FK | 操作人/任务账号，系统任务可为空 |
| `error_message` | VARCHAR(500) | 是 | NULL | — | 失败原因，注意脱敏 |

索引与约束：

- `FK operator_id → student_user(user_id) ON DELETE SET NULL`。
- `ix_backup_started (started_at)`、`ix_backup_status (status)`。
- 每次备份开始即插入 `RUNNING` 记录，成功/失败后更新；文件名和校验和用于恢复核对。
- 备份任务只由受控接口或脚本触发，应用用户不能任意指定备份路径。

### 4.3 `hot_keyword_cache` — 热词缓存

| 字段 | 类型 | 可空 | 默认 | 键/约束 | 说明 |
|---|---|---|---|---|---|
| `cache_id` | BIGINT UNSIGNED | 否 | — | PK | 缓存主码，由应用生成 |
| `keyword` | VARCHAR(64) | 否 | — | HASH 索引 | 搜索关键词 |
| `hit_count` | INT UNSIGNED | 否 | 0 | — | 命中次数 |
| `last_hit` | DATETIME | 否 | — | — | 最近命中时间 |

索引与约束：

- 表属性：`ENGINE=MEMORY DEFAULT CHARSET=utf8mb4`。
- `KEY ix_hot_keyword USING HASH (keyword)`，对应 S12。
- 缓存仅用于统计展示，重启丢失不会影响业务；不保存用户搜索历史明细。
- 不使用 InnoDB 的 `USING HASH` 伪装哈希索引；若需持久化热词统计，另行扩展持久表。

---

## 5. 视图设计

| 视图 | 类型 | 用途 | 关键字段/说明 |
|---|---|---|---|
| `v_available_listing` | 单表、可更新 | 查询可售挂牌，供 S7 练习更新视图 | 来自 `listing`，过滤 `status = 'AVAILABLE'`；带 `WITH CHECK OPTION`；不能通过更新把状态改成非可售 |
| `v_public_listing` | 只读联接视图 | 前台公开列表、搜索 | 联接 `listing`、`book`、`category`、`course`、`student_user`；只展示昵称、校区和教材信息，不暴露学号/手机号/密码哈希 |
| `v_course_price_stats` | 只读聚合视图 | 课程、成色维度的成交统计 | 基于已完成订单，按课程和成色统计样本数、均价、最低价、最高价 |
| `v_ai_price_sample` | 只读联接/联合视图（P1） | 给 AI 估价提供脱敏样本 | 合并已完成订单与挂牌样本；仅含 ISBN、课程、分类、成色、样本价、样本时间；授予 `cx_ai_reader` |
| `v_user_trade_summary` | 可选只读聚合视图（P1） | 用户成交与评分汇总 | 按用户统计完成订单数、成交金额、收到评价的平均分；用于报表和个人页面 |

设计说明：

- `v_public_listing` 不返回 `user_id`、`student_no`、`phone_cipher`、`phone_fingerprint`、`password_hash` 等字段；后台需要用户信息时使用受控接口。
- `v_course_price_stats` 的均价、最低价和最高价使用成交订单的 `amount`，不将挂牌价与成交价混在一起。
- `v_available_listing` 的可更新列仅限可安全修改的挂牌字段；审核和并发校验仍由 API 完成。
- 视图脚本实行前先在 Workbench 中检查依赖，不通过 `SELECT *` 固定列顺序。

---

## 6. 存储过程与事务设计

| 存储过程 | 参数 | 职责 |
|---|---|---|
| `sp_claim_listing` | `p_listing_id`、`p_buyer_id`、`p_idempotency_key` | 锁定挂牌、校验可售与身份、处理幂等重试、创建 `RESERVED` 订单并把挂牌改为 `RESERVED`；通过结果集返回订单信息 |
| `sp_change_order_status` | `p_order_id`、`p_action`、`p_actor_id` | 校验参与人和状态，执行 `CONFIRM`、`COMPLETE`、`CANCEL` 并同步挂牌。到达预约截止时间后拒绝确认，失败回滚 |
| `sp_expire_reservations` | `p_now`（传 NULL 取数据库当前时间） | 将 `expires_at <= p_now` 的 `RESERVED` 订单改为 `EXPIRED` 并释放对应挂牌。返回 `expired_orders`，按订单笔数计 |

实现要求：

- 存储过程使用 `START TRANSACTION` / `COMMIT`，异常路径必须 `ROLLBACK`；示例签名和细节将在 `db/04_procedures.sql` 中固化。
- `sp_claim_listing` 必须先 `SELECT ... FOR UPDATE` 锁定挂牌行，再检查状态和已有有效订单；通过插入订单和更新挂牌，让生成列唯一索引作为最后防线。
- 仅允许预约有效卖家的可售挂牌。幂等重试返回已有订单并标记为重放，同一键对应不同买家或挂牌时拒绝。价格取预约时数据库中的挂牌售价，客户端不传金额。
- `sp_change_order_status` 必须校验订单参与方和动作权限，例如只有卖家可以确认，取消应记录操作人；系统超时任务可使用专用账号或显式系统标记。
- 失败的预约不应改变挂牌状态；失败的状态变化不应留下孤立事件。
- 触发器只负责审计和规则校验；多表业务写入集中在存储过程或同等的服务层事务中，避免两处重复写。

## 7. 触发器设计

| 触发器 | 时机 | 动作 |
|---|---|---|
| `trg_order_event_after_insert` | `trade_order` AFTER INSERT | 写入初始 `order_event`，`old_status = NULL`，`new_status = NEW.status`，记录 `@app_user_id`（若存在） |
| `trg_order_event_after_update` | `trade_order` AFTER UPDATE | 仅当状态变化时写入 `order_event`，同时保留原状态与新状态；不得重复记录同一事件 |
| `trg_review_before_insert` | `review` BEFORE INSERT | 检查订单状态为 `COMPLETED`、评价人是买家、被评价人是卖家、评分在允许范围 |
| `trg_listing_price_audit` | `listing` BEFORE UPDATE | 当 `sale_price` 发生变化时写入 `operation_audit`，记录旧值、新值、操作对象和 `@app_user_id` |

约束：

- 触发器不使用用户输入拼接 SQL，不连接外部服务。
- 使用会话变量 `@app_user_id` 时，API 必须在同一连接和事务中设置；定时任务必须显式清除或设置系统标识。
- 触发器失败应让原语句失败并回滚，不应吞掉错误。
- 使用 `DELIMITER` 定义触发器，脚本中可重复执行的建触发器语句必须带 `DROP TRIGGER IF EXISTS`。

## 8. 权限账号规划（DCL）

| 账号 | 计划权限 | 用途 |
|---|---|---|
| `cx_app` | 业务表的 `SELECT`、`INSERT`、`UPDATE`；`favorite` 等必要附属表的 `DELETE`；视图 `SELECT`；存储过程 `EXECUTE` | 应用运行时账号，不使用 root |
| `cx_ai_reader` | 仅 `v_ai_price_sample` 的 `SELECT`（如后续拆出其他 AI 专用视图，按其授权） | AI 估价读样本，不能访问完整用户表 |
| `cx_report_reader` | `v_course_price_stats`、`v_public_listing`、可选的 `v_user_trade_summary` 的 `SELECT` | 报表只读 |
| `cx_backup` | 按 `mysqldump`、表级导出和恢复演练需要授予最小权限（例如 `SELECT`、`LOCK TABLES`、`SHOW VIEW`、`TRIGGER`、`EVENT`，以实际预检为准） | 备份专用，不用于日常业务 |
| root/管理员 | 建库、建表、授权、DCL 演示和恢复演练 | 不用于日常应用连接 |

- 权限演示需包含 `GRANT`、`WITH GRANT OPTION`、`REVOKE` 和越权访问失败记录，对应 S20。
- 应用账号对 `student_user` 等表的权限只覆盖 API 必需操作；如果业务需要更强的隔离，进一步使用列级权限或专用视图。
- 密码、AI 密钥和数据库口令不写入脚本；连接时使用环境变量或交互式提示。
- 本地开发阶段可按 [environment.md](environment.md) 使用简化授权（`cx_app` 可临时授予 `SELECT`、`INSERT`、`UPDATE`、`DELETE`、`EXECUTE`）；最终验收和 S20 以本表的最小权限方案为准。

## 9. 数据导入、备份与恢复接口

- 数据导入由管理员按依赖顺序校验 CSV：分类/课程 → 书目 → 学生/角色 → 挂牌 → 订单 → 评价。导入事务失败时全部回滚，遇到错误行时返回行号和原因。
- 表级 SQL 导出使用 `SELECT ... INTO OUTFILE`，备份目录必须位于 `@@secure_file_priv` 允许的范围，操作入口仅管理员可用。
- 恢复时先导入影子表，核对行数、关键字段和校验和，再在受控窗口中替换；完整演练方案在 `scripts/README.md` 中规划。
- 每次备份的开始、结束、文件名、SHA-256、状态和操作人写入 `backup_record`。
- `mysqldump --single-transaction --routines --triggers --events` 与 `mysql`/`mysqlimport` 作为客户端工具备份恢复的验收路径，对应 S17、S19。

## 10. 待确认与实现检查

- [ ] 向任课教师确认四人组人数要求。
- [ ] 在目标 MySQL 8.0.35 环境确认 `CHECK` 约束、生成列和 `MEMORY` HASH 索引的行为。
- [ ] 预检 `@@secure_file_priv`、`mysqldump` 账号权限和恢复目录。
- [ ] 确认是否保留 P1 视图 `v_ai_price_sample`、`v_user_trade_summary`。
- [ ] 用 `db/` 脚本执行空库重建，并复核数据字典中的字段、索引和约束无误。
- [ ] 实现后由 B/C/D 分别复核认证、挂牌、订单和备份相关字段。
