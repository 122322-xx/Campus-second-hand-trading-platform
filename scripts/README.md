# 运维与实验脚本

> 环境预检、数据生成、导入及 B 的并发实验可用。新电脑先按 [后端说明](../backend/README.md) 配置本机演示库。复跑方法与结果见 [交接记录](../docs/handoff-2.md)。
> 数据库名统一为 `bookcycle`；后端本地配置为 `backend/.env`，不提交真实值。实验环境约定见 [environment.md](../docs/environment.md)。

## 计划脚本

| 脚本 | 用途 | 主责 | 对应验收点/阶段 |
|---|---|---|---|
| `check_env.ps1` / `check_env.sh` | 检查 MySQL 版本、字符集、隔离级别、`secure_file_priv`、`mysqldump` | D（A/B 协助） | 启动预检 |
| `generate_demo_data.py` | 固定随机种子生成 CSV、密码哈希和手机号密文字段 | D | 第 1 棒准备 |
| `import_csv.py` | 按依赖顺序把种子 CSV 导入本地 `bookcycle` | A | S2 |
| `init_db.ps1` / `init_db.sh` | 从空库按顺序执行 `db/` 脚本并导入种子数据 | A | S1、S2、S4、S8 |
| `backup_db.ps1` / `backup_db.sh` | `mysqldump --single-transaction --routines --triggers --events` 整库备份 | D | S17、S19 |
| `backup_tables.ps1` / `backup_tables.sh` | 调用管理端或 SQL `SELECT ... INTO OUTFILE` | D | S17、S18 |
| `restore_db.ps1` / `restore_db.sh` | 用 `mysql` 或 `mysqlimport --replace` 恢复并比对行数 | D | S17、S19 |
| `prepare_backend.py` | 补齐本机密钥，可选 `--align-demo` 对齐本机演示账号的手机号密文和指纹 | B | 后端准备 |
| `concurrency_claim.py` | 两个独立 HTTP 请求调用预约过程，比较不同买家和同键重试的结果 | B | S21 |
| `optimistic_lock_demo.py` | 两个连接使用同一版本号更新售价，验证只有一个成功 | B | S21 |
| `isolation_demo.py` | 在 `READ COMMITTED` 下复现脏读、不可重复读、幻读等 | B | S21 |
| `constraint_tests.sql` | 测试实体完整性（重复学号、非法价格、买家等于卖家等）和参照完整性（父记录删除失败、级联删除等） | A | S13、S14 |
| `dac_demo.sql` | 展示 GRANT、WITH GRANT OPTION、REVOKE 和越权失败 | D | S20 |
| `export_evidence.py` | 收集查询结果、索引、备份记录，生成可提交的验收证据 | D | 第 4 棒收口 |

## 计划目录

```text
scripts/
├── check_env.ps1
├── generate_demo_data.py
├── import_csv.py
├── init_db.ps1
├── backup_db.ps1
├── restore_db.ps1
├── backup_tables.ps1
├── concurrency_claim.py
├── optimistic_lock_demo.py
├── isolation_demo.py
├── constraint_tests.sql
├── dac_demo.sql
└── ...
```

实现时优先提供 PowerShell 版本，再补 Bash 版本；所有脚本禁止硬编码密码，使用环境变量或交互输入。并发脚本需使用两条独立数据库连接，并输出可复查的事务号、等待结果和最终订单数。

## 已实现脚本用法

### 环境预检

```powershell
.\scripts\check_env.ps1
```

- 默认读取 `mysql --login-path=local`；不保存数据库密码。
- 依次检查 MySQL 8.0.35、服务状态、三个客户端工具、`secure_file_priv`、字符集/排序规则、事务隔离级别、`bookcycle` 是否存在、临时 MEMORY 表 HASH 索引和 `mysqldump` 导出。
- `bookcycle` 尚未建库时该项记为 WARN，其余关键项应为 PASS。
- 阶段一记录见 [环境预检](../docs/preflight.md)。B 使用便携版 MySQL 的[复核输出](../docs/evidence/phase3/handoff-1-recheck.txt)中，Windows 服务检查失败的原因见[交接说明](../docs/handoff-2.md)。

### 初始数据生成

```powershell
python -m pip install argon2-cffi
python scripts/generate_demo_data.py
```

- 默认读取仓库根目录的 `data/` 为输出目录，读取未跟踪的 `backend/.env` 中的 `PHONE_ENC_KEY`、`PHONE_HMAC_KEY`；也可通过同名进程环境变量提供。
- 固定种子 `20261226`，生成 10 个 CSV 和 `data/demo_manifest.json`；不连接 MySQL，不包含真实学生信息。
- 同一密钥和种子下重复生成的 CSV SHA-256 一致；字段验证和复现记录见 [docs/preflight.md](../docs/preflight.md)。

### CSV 校验与导入（阶段二）

```powershell
python scripts/import_csv.py --login-path local
```

- 先校验 10 个 CSV 的表头、行数、唯一键、订单/挂牌状态对应关系和评价约束，再通过 `LOAD DATA LOCAL` 执行 `db/07_seed.sql`。
- 使用已配置的 MySQL login path，不保存数据库密码；导入前需已经执行 `db/01`—`db/05`。
- 脚本会临时开启服务端 `local_infile`，完成后恢复原值；本机为 OFF。
- 输入/输出计数、日志和失败的测试场景见 [docs/verification.md](../docs/verification.md) 和 [docs/evidence/phase2/](../docs/evidence/phase2/)。

## 当前状态

- [x] 环境预检脚本（D，阶段一）
- [x] 数据生成脚本（D，阶段一）
- [x] CSV 导入脚本（A，阶段二）
- [ ] 初始化脚本（A）
- [ ] 客户端备份与恢复脚本（D）
- [ ] 表级备份与恢复脚本（D）
- [x] 双连接并发预约脚本（B）
- [x] 乐观锁冲突脚本（B）
- [x] 隔离级别实验脚本（B）
- [ ] 约束测试脚本（A）
- [ ] DAC 演示与证据收集（D）
