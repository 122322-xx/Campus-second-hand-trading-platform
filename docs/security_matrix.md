# 自主存取控制矩阵（D / S20）

> MySQL 8.0.35 · 数据库 `bookcycle` · 实测日期 2026-12-26
> 脚本入口：`scripts/setup_dac.ps1` → `db/06_dac.sql`；实时授权链验证：`scripts/dac_demo.ps1`（对应 `scripts/dac_demo.sql`）。
> 原始输出：[evidence/phase5/dac.txt](evidence/phase5/dac.txt)。

## 1. 长期数据库账号

| 账号（均仅 localhost） | 定位 | 最终授权 | 允许的代表操作 | 拒绝的代表操作 |
|---|---|---|---|---|
| `cx_app` | FastAPI 运行账号 | `bookcycle.*`：`SELECT, INSERT, UPDATE, DELETE, EXECUTE` | 查询业务表、调用存储过程、测试夹具清理 | `CREATE TABLE`（1142）、读 `mysql.user`（1142）、`GRANT`（1142） |
| `cx_ai_reader` | AI 估价取数 | 仅 `SELECT bookcycle.v_ai_price_sample` | 读取脱敏样本视图（实测 820 行） | 读 `student_user`（1142） |
| `cx_report_reader` | 报表取数 | 仅 `SELECT v_public_listing, v_course_price_stats` | 读取公开挂牌与课程聚合视图（101 组） | `UPDATE listing`（1142） |
| `cx_backup` | 客户端备份 | `bookcycle.*`：`SELECT, LOCK TABLES, SHOW VIEW, TRIGGER, EVENT`；全局 `SHOW_ROUTINE` | `mysqldump --single-transaction --routines --triggers --events` 成功（约 586 KB） | `DELETE favorite`（1142） |

- root 只通过本机 `mysql_config_editor` 的 `--login-path=local` 用于建库、授权、SQL 备份与验收；不写入 `.env`，不作为 FastAPI/前端连接账号。
- `db/06_dac.sql` 不包含明文口令。`setup_dac.ps1` 在本机被忽略的 `backend/.env` 中生成/保留随机强口令，并以会话变量传给 DCL SQL。
- 四个账号均没有 `FILE`、`GRANT OPTION`、建表/删表等权限。`cx_app` 对业务 schema 有较宽的 DML 权限以兼容既有接口与测试清理；生产上线时可进一步按表收窄 `DELETE`。

## 2. `WITH GRANT OPTION` 与 `REVOKE` 实时验证

`dac_demo.ps1` 每次生成两个随机命名的临时委托账号，验证后立即删除：

1. 管理员仅对非敏感表 `hot_keyword_cache` 授予 `SELECT ... WITH GRANT OPTION`。
2. 委托账号登录后执行 `GRANT SELECT ON bookcycle.hot_keyword_cache TO <临时被授账号>`，成功。
3. 被授账号查询热词缓存，成功（当时为 0 行）。
4. 管理员执行 `REVOKE SELECT ... FROM <临时被授账号>`，成功。
5. 被授账号再次查询失败：`ERROR 1044 ... Access denied ... to database 'bookcycle'`。

证据中的临时账号名带随机后缀，不含口令；长期账号的权限未被该演示修改。

## 3. 应用层角色与数据库账号分层

- 应用层：JWT + `ADMIN / AUDITOR / STUDENT` 角色校验；验收中心写操作仅管理员，审计员只读。
- 数据库层：前端/后端进程只持 `cx_app`；AI 取样与报表分别使用只读账号；备份员使用 `cx_backup` 或本机管理员 login-path 运行受控脚本。
- 文件位置：DCL 证据 `docs/evidence/phase5/dac.txt`，后端 RBAC 用例在 `backend/tests/test_backend.py`（D 复跑 10 项通过）。
