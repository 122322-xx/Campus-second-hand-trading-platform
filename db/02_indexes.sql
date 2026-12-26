-- Index objects that are intentionally created after CREATE TABLE.
-- Demonstrates S9 (unique index), S10 (composite index), S11 is in 01_tables.sql,
-- and S12 (HASH index on MEMORY).

USE bookcycle;

-- S9: unique indexes created explicitly with CREATE UNIQUE INDEX.
CREATE UNIQUE INDEX uq_order_no
  ON trade_order (order_no);
CREATE UNIQUE INDEX uq_order_idempotency
  ON trade_order (idempotency_key);
CREATE UNIQUE INDEX uq_review_order
  ON review (order_id);

-- S10: composite index for the public listing browse query.
CREATE INDEX ix_listing_status_campus_created
  ON listing (status, campus, created_at);

-- S12: a real HASH index is available on MEMORY. InnoDB uses B+Tree indexes.
CREATE INDEX ix_hot_keyword
  USING HASH ON hot_keyword_cache (keyword);
