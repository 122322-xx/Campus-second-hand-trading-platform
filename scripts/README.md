# 运维与实验脚本

> 状态：待实现。脚本应能在 Windows 和 Linux 上按说明运行，并在 README 中写清前置条件和验收输出。

## 计划脚本

| 脚本 | 用途 | 对应验收点 |
|---|---|---|
| `check_env.ps1` / `check_env.sh` | 检查 MySQL 版本、字符集、隔离级别、`secure_file_priv` | 第一周预检 |
| `init_db.ps1` / `init_db.sh` | 从空库按顺序执行 `db/` 脚本 | S1、S4、S8 |
| `backup_db.ps1` / `backup_db.sh` | `mysqldump --single-transaction --routines --triggers --events` 整库备份 | S17、S19 |
| `backup_tables.ps1` / `backup_tables.sh` | 调用管理端或 SQL `SELECT ... INTO OUTFILE` | S17、S18 |
| `restore_db.ps1` / `restore_db.sh` | 用 `mysql` 或 `mysqlimport --replace` 恢复并比对行数 | S17、S19 |
| `concurrency_claim.py` | 两个独立连接并发调用 `sp_claim_listing`，记录事务、等待与结果 | S21 |
| `optimistic_lock_demo.py` | 两个连接使用同一版本号更新售价，验证只有一个成功 | S21 |
| `isolation_demo.py` | 在 `READ COMMITTED` 下复现脏读、不可重复读、幻读等 | S21 |
| `constraint_tests.sql` | 测试实体完整性（重复学号、非法价格、买家等于卖家等）和参照完整性（父记录删除失败、级联删除等） | S13、S14 |
| `dac_demo.sql` | 展示 GRANT、WITH GRANT OPTION、REVOKE 和越权失败 | S20 |
| `export_evidence.py` | 收集查询结果、索引、备份记录，生成可提交的验收证据 | 报告与答辩 |

## 计划目录

```text
scripts/
├── check_env.ps1
├── init_db.ps1
├── backup_db.ps1
├── restore_db.ps1
├── backup_tables.ps1
├── concurrency_claim.py
├── optimistic_lock_demo.py
├── isolation_demo.py
└── ...
```

实现时优先提供 PowerShell 版本，再补 Bash 版本；所有脚本禁止硬编码密码，使用环境变量或交互输入。

## 当前状态

- [ ] 环境预检脚本
- [ ] 初始化脚本
- [ ] 客户端备份与恢复脚本
- [ ] 表级备份与恢复脚本
- [ ] 双连接并发预约脚本
- [ ] 乐观锁冲突脚本
- [ ] 隔离级别实验脚本
- [ ] DAC 演示与证据收集
