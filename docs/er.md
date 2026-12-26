# 概念结构设计（ER 图）

> 版本：v1.0  
> 状态：概念模型设计完成，物理建表已由 `db/01_tables.sql` 实现并完成本机验证（阶段二）
> 主责：A（数据库地基，第 1 棒）；执行顺序见 [四棒接力顺序表](project_order.md)  
> 配套文档：[数据字典](data_dictionary.md)、[需求规格说明](requirements.md)

## 1. 设计范围

本模型覆盖账户与权限、教材与挂牌、交易与评价、AI 估价、审计和备份支撑，共 16 个实体：

- 账户与权限：`student_user`、`sys_role`、`user_role`
- 教材与挂牌：`category`、`course`、`book`、`listing`、`listing_photo`、`favorite`
- 交易与评价：`trade_order`、`order_event`、`review`
- 扩展与支撑：`ai_advice`、`operation_audit`、`backup_record`、`hot_keyword_cache`

图例：`||` 表示恰好一个，`|o` 表示零或一个，`o{` 表示零或多个；`PK` 为主码，`UK` 为业务唯一键，`FK` 为外码。为保持图面可读，时间戳和部分辅助字段省略，完整字段以 [数据字典](data_dictionary.md) 为准。

## 2. ER 图

```mermaid
erDiagram
    STUDENT_USER ||--o{ USER_ROLE : "拥有角色"
    SYS_ROLE ||--o{ USER_ROLE : "授予角色"
    CATEGORY ||--o{ BOOK : "分类"
    COURSE ||--o{ BOOK : "使用"
    STUDENT_USER ||--o{ LISTING : "发布"
    BOOK ||--o{ LISTING : "被挂牌"
    LISTING ||--o{ LISTING_PHOTO : "包含图片"
    STUDENT_USER ||--o{ FAVORITE : "收藏"
    LISTING ||--o{ FAVORITE : "被收藏"
    LISTING ||--o{ TRADE_ORDER : "产生历史订单"
    STUDENT_USER ||--o{ TRADE_ORDER : "作为买家"
    STUDENT_USER ||--o{ TRADE_ORDER : "作为卖家"
    TRADE_ORDER ||--o{ ORDER_EVENT : "记录状态事件"
    STUDENT_USER |o--o{ ORDER_EVENT : "作为操作人"
    TRADE_ORDER ||--o| REVIEW : "最多一条评价"
    STUDENT_USER ||--o{ REVIEW : "作为评价人"
    STUDENT_USER ||--o{ REVIEW : "作为被评价人"
    LISTING ||--o{ AI_ADVICE : "产生估价建议"
    STUDENT_USER |o--o{ OPERATION_AUDIT : "执行敏感操作"
    STUDENT_USER |o--o{ BACKUP_RECORD : "执行备份"

    STUDENT_USER {
        bigint user_id PK "用户主码"
        char student_no UK "学号"
        varchar nickname "昵称"
        varchar password_hash "Argon2id 密码哈希"
        varbinary phone_cipher "AES-GCM 手机号密文"
        char phone_fingerprint UK "HMAC 手机号指纹"
        char phone_tail "手机号后四位"
        varchar campus "校区"
        enum status "ACTIVE/SUSPENDED/DELETED"
    }

    SYS_ROLE {
        smallint role_id PK "角色主码"
        varchar role_code UK "STUDENT/ADMIN/AUDITOR"
        varchar role_name "角色名称"
    }

    USER_ROLE {
        bigint user_id PK,FK "用户外码"
        smallint role_id PK,FK "角色外码"
        datetime granted_at "授予时间"
    }

    CATEGORY {
        smallint category_id PK "分类主码"
        varchar category_name UK "分类名称"
        int sort_order "排序号"
    }

    COURSE {
        int course_id PK "课程主码"
        varchar course_code UK "课程代码"
        varchar course_name "课程名称"
    }

    BOOK {
        bigint book_id PK "书目主码"
        char isbn UK "ISBN-13"
        varchar title "书名"
        varchar author "作者"
        smallint category_id FK "分类外码"
        int course_id FK "课程外码"
    }

    LISTING {
        bigint listing_id PK "挂牌主码"
        bigint book_id FK "书目外码"
        bigint seller_id FK "卖家外码"
        enum condition_grade "成色"
        decimal original_price "原价"
        decimal sale_price "售价"
        varchar campus "校区"
        enum status "挂牌状态"
        int version "乐观锁版本号"
    }

    LISTING_PHOTO {
        bigint photo_id PK "图片主码"
        bigint listing_id FK "挂牌外码"
        varchar photo_url "图片地址"
        smallint sort_order "展示顺序"
    }

    FAVORITE {
        bigint user_id PK,FK "用户外码"
        bigint listing_id PK,FK "挂牌外码"
        datetime created_at "收藏时间"
    }

    TRADE_ORDER {
        bigint order_id PK "订单主码"
        varchar order_no UK "订单号"
        bigint listing_id FK "挂牌外码"
        bigint buyer_id FK "买家外码"
        bigint seller_id FK "卖家外码"
        decimal amount "订单金额快照"
        enum status "订单状态"
        varchar idempotency_key UK "幂等键"
        datetime expires_at "预约过期时间"
        int version "乐观锁版本号"
        bigint active_listing_id UK "有效订单生成列"
    }

    ORDER_EVENT {
        bigint event_id PK "事件主码"
        bigint order_id FK "订单外码"
        enum old_status "原状态"
        enum new_status "新状态"
        bigint operator_id FK "操作人，系统可为空"
        datetime event_time "发生时间"
    }

    REVIEW {
        bigint review_id PK "评价主码"
        bigint order_id UK,FK "订单外码"
        bigint reviewer_id FK "评价人（买家）"
        bigint reviewee_id FK "被评价人（卖家）"
        tinyint rating "1—5 分"
        varchar content "评价内容"
    }

    AI_ADVICE {
        bigint advice_id PK "建议主码"
        bigint listing_id FK "挂牌外码"
        varchar model_name "模型名称"
        varchar prompt_version "提示词版本"
        char input_digest "输入摘要"
        json output_json "结构化建议结果"
        int latency_ms "调用耗时"
    }

    OPERATION_AUDIT {
        bigint audit_id PK "审计主码"
        bigint user_id FK "操作人，可为空"
        varchar action "动作"
        varchar object_type "对象类型"
        bigint object_id "对象编号"
        json detail_json "操作详情"
    }

    BACKUP_RECORD {
        bigint backup_id PK "备份主码"
        varchar file_name "备份文件名"
        enum backup_mode "SQL_EXPORT/MYSQLDUMP/CLIENT_TOOL"
        char checksum_sha256 "SHA-256 校验和"
        enum status "RUNNING/SUCCESS/FAILED"
        bigint operator_id FK "操作人，可为空"
        datetime started_at "开始时间"
    }

    HOT_KEYWORD_CACHE {
        bigint cache_id PK "缓存主码"
        varchar keyword "关键词"
        int hit_count "命中次数"
        datetime last_hit "最近命中时间"
    }
```

> `HOT_KEYWORD_CACHE` 是独立的 MEMORY 表，业务上不与用户或挂牌建立外码；因此图中没有连线。其关键词列使用 HASH 索引。

静态渲染文件：[ER 图 PNG](assets/er.png) ｜ [ER 图 SVG](assets/er.svg)。两份文件均由上方 Mermaid 源码生成，便于插入报告和 PPT；修改源码后需要重新导出。

## 3. 联系说明与基数

| 联系 | 基数 | 说明 |
|---|---|---|
| 用户—角色 | M:N（通过 `user_role`） | 一个用户可拥有多个角色，一个角色可授予多个用户；用户角色是附属关系 |
| 分类—书目 | 1:N | 一个分类对应多个书目，一个书目属于一个分类 |
| 课程—书目 | 1:N | 一个课程对应多个书目，一个书目归属一个课程 |
| 用户—挂牌 | 1:N | 一个卖家可发布多条挂牌，一条挂牌只属于一个卖家 |
| 书目—挂牌 | 1:N | 同一 ISBN 的教材可被不同卖家重复挂牌 |
| 挂牌—图片 | 1:N | 一条挂牌可有多张图片和顺序 |
| 用户—挂牌（收藏） | M:N（通过 `favorite`） | 一个用户可收藏多条挂牌，一条挂牌可被多个用户收藏 |
| 挂牌—订单 | 1:N（历史） | 取消/超时后可以重新预约，因此一条挂牌可以有多条历史订单 |
| 用户—订单 | 1:N（买家/卖家各一） | 买家与卖家分别通过外码关联同一用户实体，双方不能相同 |
| 订单—订单事件 | 1:N | 一条订单有多个状态事件；初始事件由插入触发器/存储过程记录 |
| 订单—评价 | 1:0..1 | 一条订单最多一条评价；评价必须关联已完成订单 |
| 用户—评价 | 1:N（两种角色） | 评价人和被评价人分别关联用户；本项目约定评价人必须是买家 |
| 挂牌—AI 建议 | 1:N | 一条挂牌可以多次估价，保留每次模型和输入输出 |
| 用户—审计 | 1:N（可选） | 用户可执行多条审计记录；系统触发的操作操作人可为空 |
| 用户—备份记录 | 1:N（可选） | 备份可以由管理员发起，也可以由系统任务发起 |

## 4. 关键完整性约束

### 4.1 同一挂牌最多一个有效订单

`trade_order` 保存一个生成列，状态为 `RESERVED`、`CONFIRMED`、`COMPLETED` 时写入 `listing_id`，取消或过期后为 `NULL`：

```sql
active_listing_id BIGINT UNSIGNED GENERATED ALWAYS AS (
  CASE WHEN status IN ('RESERVED', 'CONFIRMED', 'COMPLETED')
       THEN listing_id END
) STORED,
UNIQUE KEY uq_active_order_listing (active_listing_id)
```

MySQL 唯一索引允许多个 `NULL`，因此历史取消/超时订单可以重复存在，但同一挂牌的有效订单至多一条。该约束与预约时的 `SELECT ... FOR UPDATE` 和事务共同构成并发控制。

### 4.2 订单金额与状态

- 订单金额是预约时挂牌售价的快照，使用 `DECIMAL(10,2)`。
- 订单状态只允许需求中的状态机流转；完成和取消会同步更新挂牌。
- `buyer_id` 与 `seller_id` 必须不同，买家不能预约自己的挂牌。
- 订单号、幂等键唯一；重试同一幂等键返回已有订单，不复用其他请求的参数。

### 4.3 敏感数据

- 密码只存 Argon2id 哈希，不建可逆字段。
- 手机号不存明文：`phone_cipher` 为 AES-256-GCM 密文，`phone_fingerprint` 为 HMAC-SHA256 查重指纹，`phone_tail` 用于展示。
- 学号、手机号指纹等业务键唯一。
- 公开视图只暴露昵称、校区、教材与价格，不暴露学号、手机号字段。

### 4.4 价格与状态

- `original_price > 0`、`sale_price > 0`、`sale_price <= original_price`。
- 挂牌状态建议为 `AVAILABLE`、`RESERVED`、`CONFIRMED`、`COMPLETED`、`OFFLINE`。
- 用户删除使用 `status = 'DELETED'` 软删除，不删除历史订单和评价。
- 改价需要版本号匹配，并写入 `operation_audit`。

### 4.5 评价约束

- `review.order_id` 唯一，保证一单最多一条评价。
- 评分约束为 1—5。
- 触发器在插入前校验订单状态为 `COMPLETED`、评价人是该订单买家，且被评价人与订单卖家一致。

## 5. 删除与更新策略

| 父表 → 子表 | 策略 | 原因 |
|---|---|---|
| `student_user` → `user_role` | `ON DELETE CASCADE` | 用户角色是附属关系 |
| `listing` → `listing_photo`、`favorite` | `ON DELETE CASCADE` | 图片、收藏随挂牌清理 |
| `user_role.role_id` → `sys_role` | `ON DELETE RESTRICT` | 有用户使用的角色不能删除 |
| `category`、`course` → `book` | `ON DELETE RESTRICT` | 保护书目与课程/分类归属关系 |
| `book` → `listing` | `ON DELETE RESTRICT` | 有挂牌的书目不能删除 |
| `listing` → `trade_order` | `ON DELETE RESTRICT` | 历史订单不能因删除挂牌丢失 |
| `student_user` → `trade_order`、`review` | `ON DELETE RESTRICT` | 保护交易与评价历史；用户实际采用软删除 |
| `trade_order` → `order_event`、`review` | `ON DELETE RESTRICT` | 审计与评价历史不可丢失 |
| `order_event.operator_id`、`operation_audit.user_id`、`backup_record.operator_id` | `ON DELETE SET NULL` | 操作人可空，系统/任务操作没有具体用户；审计对象仍保留 |
| `listing` → `ai_advice` | `ON DELETE RESTRICT` | 保留估价留痕 |

用户、角色等结构变更会影响历史数据，因此删除被引用父记录、插入不存在外码、级联删除附属记录都需要专门的实验验证。

## 6. 由概念模型到逻辑模型

- 所有实体转换为主码明确的基本表；多对多联系转换为 `user_role` 和 `favorite` 两张联合主码表。
- 1:N 联系通过在 N 端增加外码实现；订单独有 `buyer_id` 与 `seller_id` 两个用户外码。
- 订单的“有效订单唯一”通过生成列 + 唯一索引表达，而不是普通业务查询。
- 用户角色属于附属关系，可级联删除；交易历史外键使用限制删除。
- `hot_keyword_cache` 使用 MEMORY 表并声明 HASH 索引；它作为缓存不参与业务一致性保证。
- 完整的字段、约束和索引规划见 [数据字典](data_dictionary.md)；物理实现脚本将放在 `db/` 目录。

## 7. 后续产出

1. 在 MySQL Workbench 中建立模型并与本文核对；如字段或关系调整，同步重新导出 ER 图。
2. 由第 1 棒 A 通过 `db/01_tables.sql` 实现本文表结构，B/C/D 复核业务约束，并按 [project_order.md](project_order.md) 提交 `handoff-1.md`。
3. 用双连接预约、重复学号、负价格、非法评价等测试验证关键约束。
4. 答辩前检查静态 ER 图、数据字典和实际数据库三者一致。
