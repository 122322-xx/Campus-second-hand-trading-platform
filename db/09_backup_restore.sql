-- 书循环 · 第 4 棒 D：SQL 语句级表备份与影子表恢复实验（S17）
--
-- MySQL 8.0 不允许 LOAD DATA 出现在 PREPARE 动态语句中，因此本文件是受控模板：
-- 由 scripts/run_sql_backup_demo.ps1 把 __BOOKCYCLE_LISTING_OUTFILE__ 替换为
-- @@secure_file_priv 下的唯一 .tsv 绝对路径后执行。请勿把未经替换的模板直接送入 mysql。
--
-- 实验流程：
--   1. SELECT ... INTO OUTFILE 导出 listing 的 12 个数据列；
--   2. CREATE TABLE ... LIKE 创建影子表 listing_shadow；
--   3. LOAD DATA INFILE ... REPLACE 恢复到影子表；
--   4. 对比行数与 CHECKSUM TABLE，随后删除影子表；
--   5. 导出文件保留在 secure_file_priv 目录，文件名以 bookcycle_demo_listing_ 开头。
-- 正式备份入口是 scripts/backup_tables.ps1；它写入 backup_record 和 SHA-256，文件名由脚本生成。

SELECT listing_id,book_id,seller_id,condition_grade,original_price,sale_price,campus,description,status,version,created_at,updated_at
FROM bookcycle.listing
INTO OUTFILE '__BOOKCYCLE_LISTING_OUTFILE__'
CHARACTER SET utf8mb4
FIELDS TERMINATED BY '\t' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '\\'
LINES TERMINATED BY '\n';

DROP TABLE IF EXISTS bookcycle.listing_shadow;
CREATE TABLE bookcycle.listing_shadow LIKE bookcycle.listing;

LOAD DATA INFILE '__BOOKCYCLE_LISTING_OUTFILE__'
REPLACE INTO TABLE bookcycle.listing_shadow
CHARACTER SET utf8mb4
FIELDS TERMINATED BY '\t' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '\\'
LINES TERMINATED BY '\n'
(listing_id,book_id,seller_id,condition_grade,original_price,sale_price,campus,description,status,version,created_at,updated_at);

SELECT 'row_counts' AS check_name, 'source' AS side, COUNT(*) AS row_count FROM bookcycle.listing
UNION ALL
SELECT 'row_counts', 'shadow', COUNT(*) FROM bookcycle.listing_shadow;

CHECKSUM TABLE bookcycle.listing, bookcycle.listing_shadow;

DROP TABLE bookcycle.listing_shadow;
SELECT '__BOOKCYCLE_LISTING_OUTFILE__' AS exported_file;
