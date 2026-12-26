# 演示数据（CSV）

> 状态：阶段一已生成并校验；阶段二已通过 `scripts/import_csv.py` 导入本机 `bookcycle` 并完成 S2 计数核对。另有 `demo_manifest.json` 记录计数和 SHA-256。
> 分工：阶段一准备由 D 生成种子 CSV，阶段二由 A 负责导入、验收 S2。
> 环境约定见 [environment.md](../docs/environment.md)，预检记录见 [docs/preflight.md](../docs/preflight.md)。

## 生成方式

先安装依赖：

```powershell
python -m pip install argon2-cffi
```

在本机准备未跟踪的 `backend/.env`（从 `backend/.env.example` 复制），填写自己的：

```env
PHONE_ENC_KEY=<Base64 编码的 32 字节随机数>
PHONE_HMAC_KEY=<至少 32 字节的随机字符串>
```

然后在仓库根目录执行：

```powershell
python scripts/generate_demo_data.py
```

也可以显式指定输出目录和本地密钥文件：

```powershell
python scripts/generate_demo_data.py --output-dir data --env-file backend/.env
```

`PHONE_ENC_KEY` 必须是 32 字节 AES-256 密钥的 Base64；`PHONE_HMAC_KEY` 按 UTF-8 字节作为 HMAC-SHA256 密钥。密钥只保存在本机 `.env` 或进程环境变量中，不得写入 CSV、清单、报告或 Git。当前本地生成所用密钥只保存在未跟踪的 `backend/.env`，需要交给 B 在联调时使用同一套演示密钥。

## 固定生成参数

- 随机种子：`20261226`
- 参考时间：`2026-12-31 20:00:00`
- 统一演示密码：`BookCycle@2026`（只适用于合成演示账号）
- 密码哈希：Argon2id，`m=19456 KiB, t=2, p=1, hash_len=32, salt_len=16`
- 手机号密文：`hex(12 字节 nonce || AES-GCM ciphertext+tag)`，不包含明文手机号
- 手机号指纹：`hex(HMAC-SHA256(PHONE_HMAC_KEY 的 UTF-8 字节, 规范化合成手机号))`
- 手机号尾号：独立保存 4 位脱敏展示值
- 所有姓名、手机号、学号、ISBN、订单和评价均为合成数据，不对应真实个人

## 生成结果

| 文件 | 行数（不含表头） | 说明 |
|---|---:|---|
| `categories.csv` | 10 | 教材分类 |
| `courses.csv` | 25 | 课程，覆盖全部 10 个分类 |
| `students.csv` | 240 | 合成学生；236 个 ACTIVE、3 个 SUSPENDED、1 个 DELETED |
| `user_roles.csv` | 243 | 所有人有 STUDENT；用户 1、2 还有 ADMIN；用户 3 还有 AUDITOR |
| `books.csv` | 320 | 合成书目，每个分类和课程都有覆盖 |
| `listings.csv` | 900 | 覆盖 3 个校区、5 种成色与 5 种状态 |
| `listing_photos.csv` | 525 | 合成图片地址（不包含真实图片文件） |
| `favorites.csv` | 1100 | 用户收藏关系 |
| `orders.csv` | 725 | 订单覆盖 5 种状态；不包含生成列 `active_listing_id` |
| `reviews.csv` | 240 | 只评价 COMPLETED 订单，评价人是买家、被评价人是卖家 |

另生成 `demo_manifest.json`，记录总数、状态分布、CSV SHA-256、哈希/加密格式和生成参数；不包含任何密钥或明文手机号。

## CSV 列约定

CSV 使用 UTF-8 编码、英文逗号分隔、首行字段名、Python CSV 标准转义（包含逗号或引号的字段用双引号包裹，字段内双引号写成两个双引号）。

| 文件 | 目标表 | 列（按顺序） |
|---|---|---|
| `categories.csv` | `category` | `category_id, category_name, description, sort_order` |
| `courses.csv` | `course` | `course_id, course_code, course_name` |
| `students.csv` | `student_user` | `user_id, student_no, nickname, password_hash, phone_cipher, phone_fingerprint, phone_tail, campus, status` |
| `user_roles.csv` | `user_role` | `user_id, role_code` |
| `books.csv` | `book` | `book_id, isbn, title, author, category_id, course_id` |
| `listings.csv` | `listing` | `listing_id, book_id, seller_id, condition_grade, original_price, sale_price, campus, description, status, version, created_at, updated_at` |
| `listing_photos.csv` | `listing_photo` | `photo_id, listing_id, photo_url, sort_order` |
| `favorites.csv` | `favorite` | `user_id, listing_id` |
| `orders.csv` | `trade_order` | `order_id, order_no, listing_id, buyer_id, seller_id, amount, status, idempotency_key, expires_at, version, created_at, updated_at` |
| `reviews.csv` | `review` | `review_id, order_id, reviewer_id, reviewee_id, rating, content, created_at` |

## 数据规则与导入说明

- CSV 使用显式主键（`user_id`、`book_id`、`listing_id`、`order_id` 等），`user_roles.csv` 用 `role_code` 关联角色字典。
- `students.csv` 中 `phone_cipher` 是十六进制文本；导入 `VARBINARY` 字段时必须用 `UNHEX()` 或等价转换。不要把十六进制文本直接当明文或普通字符串存入二进制列。
- 导入依赖顺序建议：`sys_role` → `category` → `course` → `student_user` → `user_role` → `book` → `listing` → `listing_photo` → `favorite` → `trade_order` → `review`。
- `trade_order.active_listing_id` 是数据库生成列，CSV 不提供该列。
- 订单状态与挂牌状态对应：`RESERVED`/`CONFIRMED`/`COMPLETED` 分别对应挂牌的同名状态；`CANCELLED`/`EXPIRED` 只出现在 `AVAILABLE` 或 `OFFLINE` 挂牌的历史中；同一挂牌最多一条有效订单。
- 有效的 `RESERVED`/`CONFIRMED` 订单到期时间晚于参考时间；历史完成、取消、过期订单的更新时间不晚于参考时间或被约束在时间范围内。
- 测试账号：用户 1、2 为 ADMIN，用户 3 为 AUDITOR；用户 237—239 为 SUSPENDED，用户 240 为 DELETED。所有合成账号统一密码 `BookCycle@2026`，只用于本课程演示。
- 评价只对应 `COMPLETED` 订单；`reviewer_id` 是订单买家，`reviewee_id` 是订单卖家，`order_id` 唯一。
- 图片地址为 `/uploads/demo/...` 形式的占位 URL，不包含真实图片文件；上传功能为后续 P2。
- 不包含真实学生个人信息，不包含任何密钥。密钥只存储在未跟踪的 `backend/.env` 或环境变量中。

## 配套脚本

- [scripts/generate_demo_data.py](../scripts/generate_demo_data.py)（D）：固定随机种子生成 10 个 CSV、Argon2id 哈希、AES-GCM 手机号密文和 HMAC 指纹。
- [scripts/import_csv.py](../scripts/import_csv.py)（A）：阶段二实现，按依赖顺序把 CSV 导入本地 `bookcycle`。
- [db/07_seed.sql](../db/07_seed.sql)（A）：阶段二实现，与 CSV 口径一致的数据导入 SQL。
- [scripts/check_env.ps1](../scripts/check_env.ps1)（D）：环境与 `mysqldump` 预检脚本。

## 当前状态

- [x] 数据生成脚本（D）
- [x] CSV 样例与完整数据（D）
- [x] `demo_manifest.json` 与生成验证记录（D）
- [x] 种子 SQL 与导入脚本（A，阶段二）
- [x] 导入脚本和数据校验报告（A 导入，D 检查证据）
- [x] 与 `LOAD DATA` 脚本对齐
