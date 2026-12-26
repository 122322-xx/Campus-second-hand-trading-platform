-- 书循环 · 第 4 棒 D：正式自主存取控制（MySQL 8.0）
--
-- 本文件不保存任何数据库密码。请从仓库根目录运行：
--   pwsh -NoProfile -File scripts/setup_dac.ps1
-- 该脚本在 backend/.env（未跟踪）中生成/保留本地强密码，再以会话变量方式执行本文件：
--   @cx_app_password, @cx_ai_password, @cx_report_password, @cx_backup_password
--
-- 账号与最小权限：
--   cx_app           业务应用：仅 bookcycle 内 SELECT/INSERT/UPDATE/DELETE 与存储过程 EXECUTE
--   cx_ai_reader     仅能 SELECT v_ai_price_sample
--   cx_report_reader 仅能 SELECT v_public_listing / v_course_price_stats
--   cx_backup        仅用于客户端备份：SELECT/LOCK TABLES/SHOW VIEW/TRIGGER/EVENT/SHOW_ROUTINE
--
-- GRANT ... WITH GRANT OPTION 与 REVOKE 的实时双账号验证由 scripts/dac_demo.ps1 完成，
-- 对应 SQL 见 scripts/dac_demo.sql；本文件只收敛四个长期账号的最终状态。

SET @dcl_guard_sql = IF(
  COALESCE(@cx_app_password, '') = ''
  OR COALESCE(@cx_ai_password, '') = ''
  OR COALESCE(@cx_report_password, '') = ''
  OR COALESCE(@cx_backup_password, '') = '',
  'SELECT * FROM `__DCL_PASSWORD_VARIABLES_REQUIRED__`',
  'SELECT 1'
);
PREPARE dcl_guard FROM @dcl_guard_sql;
EXECUTE dcl_guard;
DEALLOCATE PREPARE dcl_guard;

DROP USER IF EXISTS 'cx_app'@'localhost';
DROP USER IF EXISTS 'cx_ai_reader'@'localhost';
DROP USER IF EXISTS 'cx_report_reader'@'localhost';
DROP USER IF EXISTS 'cx_backup'@'localhost';

SET @sql = CONCAT("CREATE USER 'cx_app'@'localhost' IDENTIFIED BY ", QUOTE(@cx_app_password));
PREPARE dcl_stmt FROM @sql;
EXECUTE dcl_stmt;
DEALLOCATE PREPARE dcl_stmt;

SET @sql = CONCAT("CREATE USER 'cx_ai_reader'@'localhost' IDENTIFIED BY ", QUOTE(@cx_ai_password));
PREPARE dcl_stmt FROM @sql;
EXECUTE dcl_stmt;
DEALLOCATE PREPARE dcl_stmt;

SET @sql = CONCAT("CREATE USER 'cx_report_reader'@'localhost' IDENTIFIED BY ", QUOTE(@cx_report_password));
PREPARE dcl_stmt FROM @sql;
EXECUTE dcl_stmt;
DEALLOCATE PREPARE dcl_stmt;

SET @sql = CONCAT("CREATE USER 'cx_backup'@'localhost' IDENTIFIED BY ", QUOTE(@cx_backup_password));
PREPARE dcl_stmt FROM @sql;
EXECUTE dcl_stmt;
DEALLOCATE PREPARE dcl_stmt;

-- 应用账号不是 root，也不授予 DDL、FILE、全局权限或 GRANT OPTION。
GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE
  ON bookcycle.* TO 'cx_app'@'localhost';

-- AI 账号只读脱敏估价样本，不能读取完整用户表或业务表。
GRANT SELECT
  ON bookcycle.v_ai_price_sample TO 'cx_ai_reader'@'localhost';

-- 报表账号只读公开/聚合视图，不能修改业务数据。
GRANT SELECT
  ON bookcycle.v_public_listing TO 'cx_report_reader'@'localhost';
GRANT SELECT
  ON bookcycle.v_course_price_stats TO 'cx_report_reader'@'localhost';

-- 备份账号只保留 mysqldump 所需权限，不授予 INSERT/UPDATE/DELETE。
GRANT SELECT, LOCK TABLES, SHOW VIEW, TRIGGER, EVENT
  ON bookcycle.* TO 'cx_backup'@'localhost';
GRANT SHOW_ROUTINE ON *.* TO 'cx_backup'@'localhost';

FLUSH PRIVILEGES;
