# 阶段一：环境与初始数据预检记录

> 执行日期：2026-12-26  
> 执行人：D（初始数据与运维方向）  
> 环境：Windows 本机 MySQL 8.0.35，`mysql --login-path=local`（密码不进入仓库）  
> 范围：只使用本机临时库；未使用共享库，未编写或执行 `db/06_dac.sql`、`db/09_backup_restore.sql`、`scripts/backup_db.ps1`、`scripts/restore_db.ps1`。

## 1. 本机环境结论

| 项目 | 结果 |
|---|---|
| MySQL 服务 | `MySQL80` 正在运行 |
| MySQL 版本 | `8.0.35` |
| 客户端工具 | `mysql.exe`、`mysqldump.exe`、`mysqlimport.exe` 均为 8.0.35 |
| 工具路径 | 不在 PATH 中；脚本自动使用 `C:\Program Files\MySQL\MySQL Server 8.0\bin` 作为回退路径 |
| `secure_file_priv` | `C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/`，目录存在 |
| 服务端字符集 / 排序规则 | `utf8mb4` / `utf8mb4_0900_ai_ci` |
| 事务隔离级别 | `REPEATABLE-READ` |
| `bookcycle` 数据库 | 阶段一执行时尚未建库，脚本记为 WARN；阶段二由 A 的脚本创建 |
| Python | 3.12.10；已安装 `argon2-cffi`；`cryptography` 可用 |
| MySQL Workbench | 已安装（预检通过命令行客户端完成） |

`python -m pip install argon2-cffi` 已执行，安装结果为 `argon2-cffi 25.1.0`、`argon2-cffi-bindings 26.2.0`。

环境预检脚本为 [scripts/check_env.ps1](../scripts/check_env.ps1)，执行结果：

```text
Summary: PASS=10 WARN=1 FAIL=0
```

完整输出：[docs/evidence/phase1/check_env.txt](evidence/phase1/check_env.txt)。

说明：脚本默认使用无密码的 `--login-path=local`，也支持在已配置的 MySQL 登录路径下运行。若其他成员的本机还提示没有登录路径，需要先用自己的 root 账号建立 MySQL login path；不要把密码写进脚本或 `.env.example`。

## 2. 四项实际预检

### 2.1 临时 MEMORY 表与 HASH 索引

- 在本机临时库中创建 `ENGINE=MEMORY` 临时表。
- `keyword` 列显式建立 `KEY ix_preflight_keyword USING HASH (keyword)`。
- `SHOW CREATE TABLE` 显示 `USING HASH`，`SHOW INDEX` 的 `Index_type` 为 `HASH`。
- 证据：[hash_index.txt](evidence/phase1/hash_index.txt)。

### 2.2 `SELECT ... INTO OUTFILE`

- 导出目标位于 `secure_file_priv` 允许目录：
  `C:/ProgramData/MySQL/MySQL Server 8.0/Uploads/bookcycle_preflight/select_into_outfile_probe.tsv`。
- 临时表写入两条测试数据，包含中文和金额，导出文件实际生成并读取成功。
- 证据：[select_into_outfile.txt](evidence/phase1/select_into_outfile.txt)。
- 实际导出文件保留在本机 `secure_file_priv` 目录中，不提交 Git。

### 2.3 `mysqldump` 导出后再恢复

- 使用临时库 `bookcycle_preflight_dump`，创建 `restore_probe` 并插入 3 行，金额合计 61.25。
- 导出命令参数包含：
  `--single-transaction --routines --triggers --events --no-tablespaces --skip-comments --set-gtid-purged=OFF`。
- 备份文件生成在 `backups/preflight/bookcycle_preflight_dump.sql`（该目录已被 `.gitignore` 忽略），文件字节数 1722，SHA-256 已记录。
- 删除 `restore_probe` 表后，从备份恢复；恢复后行数仍为 3，金额合计仍为 61.25，逐行数据一致。
- 证据：[mysqldump_restore.txt](evidence/phase1/mysqldump_restore.txt)。
- 恢复时把备份复制到 ASCII 临时路径供 `mysql` 客户端 `source` 使用，避免 Windows 下客户端读取中文路径的兼容问题；备份原件仍保留在 `backups/preflight/`，该目录不进入 Git。

### 2.4 `LOAD DATA` 导入示例

- 把阶段一生成的 `data/categories.csv` 复制到 `secure_file_priv` 下的 `bookcycle_preflight/categories.csv`。
- 在临时库中建立 `categories_load_probe`，使用服务端 `LOAD DATA INFILE` 导入。
- 导入行数为 10，首尾分类和中文名称读取正确。
- 证据：[load_data_import.txt](evidence/phase1/load_data_import.txt)。
- 说明：服务端 `local_infile` 当前为 OFF，因此预检采用服务器端 `LOAD DATA INFILE`；该路径要求文件位于 `secure_file_priv` 下。

## 3. 初始数据生成验证

生成器：[scripts/generate_demo_data.py](../scripts/generate_demo_data.py)

本次生成计数：

| 文件 | 行数（不含表头） |
|---|---:|
| `categories.csv` | 10 |
| `courses.csv` | 25 |
| `students.csv` | 240 |
| `user_roles.csv` | 243 |
| `books.csv` | 320 |
| `listings.csv` | 900 |
| `listing_photos.csv` | 512 |
| `favorites.csv` | 1100 |
| `orders.csv` | 725 |
| `reviews.csv` | 240 |

其他验证：

- 固定随机种子 `20261226`，参考时间 `2026-12-31 20:00:00`。
- 生成 240 名学生（≥200）、900 条挂牌（≥800）、320 条书目，覆盖 3 个校区、25 门课程、10 个分类、5 种成色、5 种挂牌状态和 5 种订单状态。
- 订单状态：`RESERVED` 80、`CONFIRMED` 75、`COMPLETED` 365、`CANCELLED` 119、`EXPIRED` 86。
- 挂牌状态：`AVAILABLE` 300、`RESERVED` 80、`CONFIRMED` 75、`COMPLETED` 365、`OFFLINE` 80。
- 同一挂牌最多一个有效订单；有效状态与挂牌状态一致；`CANCELLED`/`EXPIRED` 只出现在无有效订单的挂牌上。
- `orders.csv` 不包含数据库生成列 `active_listing_id`。
- 使用同一套本地密钥和同一随机种子重新生成到临时目录，10 个 CSV 的 SHA-256 与首次生成全部一致。
- 全量校验 240 条记录：Argon2id 校验通过、AES-GCM 可解密并匹配合成测试号、HMAC 指纹匹配；CSV 中未出现明文测试手机号，也未出现密钥值。
- 证据：[generator_reproducibility.txt](evidence/phase1/generator_reproducibility.txt)、[generator_field_validation.txt](evidence/phase1/generator_field_validation.txt)、`data/demo_manifest.json`。

## 4. 密钥与数据边界

- 本地密钥仅保存在未跟踪的 `backend/.env` 中；该文件已被 `.gitignore` 忽略，未提交。
- 生成器需要 `PHONE_ENC_KEY`（Base64 编码的 32 字节 AES-256 密钥）和 `PHONE_HMAC_KEY`（至少 32 字节 UTF-8 值），两者也可通过进程环境变量提供。
- CSV 只保存手机号密文十六进制、HMAC-SHA256 指纹和尾号，以及 Argon2id 密码哈希；不保存明文手机号或密钥。
- 生成的短信/手机号都是合成测试号，不包含真实学生个人信息。
- `data/demo_manifest.json` 不包含密钥或明文手机号。
- 本阶段提交前已确认 `.env` 被忽略；证据文本和 CSV 中没有本地密钥内容。

## 5. 阶段一边界与遗留

- 阶段一只完成 D 的初始数据与预检；`bookcycle` 业务库和 `db/01` 之后的对象由阶段二继续。
- 未编写、未执行 DCL、备份恢复正式脚本，未将 S17—S20 标为完成。
- 备份原件和 `secure_file_priv` 下的探针文件位于本机，不进入 Git；仓库只保存脱敏的执行记录和 SHA-256。
