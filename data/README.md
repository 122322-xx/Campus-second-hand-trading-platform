# 演示数据（CSV）

> 状态：待生成。数据中不得包含真实学生个人信息。  
> 分工：第 1 棒准备阶段由 D 生成种子 CSV，A 在第 1 棒导入并完成 S2 验收。  
> 环境约定见 [environment.md](../docs/environment.md)，数据库名统一为 `bookcycle`。

## 计划数据规模

- 学生账号：200 名以上
- 教材挂牌：800 条以上
- 覆盖多个校区、课程、分类、成色和订单状态
- 包含已成交订单、待确认预约、取消订单和评价，便于统计与并发实验

## 计划文件

| 文件 | 目标表 | 主要字段 |
|---|---|---|
| `categories.csv` | `category` | `category_name`、`description`、`sort_order` |
| `courses.csv` | `course` | `course_code`、`course_name` |
| `students.csv` | `student_user` | `student_no`、`nickname`、密码哈希、手机号密文、指纹、尾号、校区、状态 |
| `user_roles.csv` | `user_role` | 学号或用户编号、角色编码 |
| `books.csv` | `book` | `isbn`、`title`、`author`、`course_code`、`category_name` |
| `listings.csv` | `listing` | 书目、卖家、成色、原价、售价、校区、状态、版本号 |
| `listing_photos.csv` | `listing_photo` | 挂牌、图片地址、顺序 |
| `favorites.csv` | `favorite` | 用户、挂牌 |
| `orders.csv` | `trade_order` | 订单号、挂牌、买家、卖家、金额、状态、幂等键、过期时间 |
| `reviews.csv` | `review` | 订单、评价人、被评价人、评分、内容 |

## 数据规则

- 使用固定随机种子生成演示数据，便于复现。
- CSV 使用 UTF-8 编码、首行字段名、英文逗号分隔；文本中的逗号必须用双引号转义。
- 演示账号密码为统一测试密码，登录页和导入说明中明确标注；不要沿用为真实密码。
- 手机号使用测试号段，经 AES-GCM 加密后写入密文；HMAC 指纹用于去重，尾号用于展示；密钥不写入 CSV。
- 订单状态必须与挂牌状态和生成列约束一致。
- 生成脚本与导入接口应分别进行行级校验和事务导入，失败时能够报告具体行号。
- 每个人本地导入同一份种子数据，结果可复现；涉及真实密钥的生成参数只放本机环境，不提交。

## 配套脚本

- `scripts/generate_demo_data.py`（D）：可复现地生成 CSV、密码哈希和加密字段。
- `scripts/import_csv.py`（A）：连接本地 `bookcycle` 数据库并按依赖顺序导入。
- `db/07_seed.sql`（A）：种子数据 SQL，需要与 CSV 口径一致。
- `db/09_backup_restore.sql`（D）：`LOAD DATA` 导入示例。

## 当前状态

- [ ] 数据生成脚本（D）
- [ ] CSV 样例与完整数据（D）
- [ ] 种子 SQL 与导入脚本（A）
- [ ] 导入脚本和数据校验报告（A 导入，D 检查证据）
- [ ] 与 `LOAD DATA` 脚本对齐
