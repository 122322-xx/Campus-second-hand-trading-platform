-- Views for S4-S7, public display, reporting and AI pricing context.

USE bookcycle;

-- S7: single-table updatable view with a check option.
CREATE OR REPLACE VIEW v_available_listing AS
SELECT
  listing_id,
  book_id,
  seller_id,
  condition_grade,
  original_price,
  sale_price,
  campus,
  description,
  status,
  version,
  created_at,
  updated_at
FROM listing
WHERE status = 'AVAILABLE'
WITH CHECK OPTION;

-- Public listing view: deliberately excludes phone ciphertext, fingerprint,
-- password hash, student number and internal seller identifiers.
CREATE OR REPLACE VIEW v_public_listing AS
SELECT
  l.listing_id,
  b.isbn,
  b.title,
  b.author,
  c.category_name,
  co.course_code,
  co.course_name,
  su.nickname AS seller_nickname,
  l.condition_grade,
  l.original_price,
  l.sale_price,
  l.campus,
  l.description,
  l.status,
  l.created_at
FROM listing AS l
JOIN book AS b ON b.book_id = l.book_id
JOIN category AS c ON c.category_id = b.category_id
JOIN course AS co ON co.course_id = b.course_id
JOIN student_user AS su ON su.user_id = l.seller_id
WHERE su.status = 'ACTIVE';

-- Aggregated completed-order statistics by course and condition.
CREATE OR REPLACE VIEW v_course_price_stats AS
SELECT
  co.course_id,
  co.course_code,
  co.course_name,
  l.condition_grade,
  COUNT(*) AS sample_count,
  ROUND(AVG(o.amount), 2) AS avg_price,
  MIN(o.amount) AS min_price,
  MAX(o.amount) AS max_price
FROM trade_order AS o
JOIN listing AS l ON l.listing_id = o.listing_id
JOIN book AS b ON b.book_id = l.book_id
JOIN course AS co ON co.course_id = b.course_id
WHERE o.status = 'COMPLETED'
GROUP BY co.course_id, co.course_code, co.course_name, l.condition_grade;

-- Read-only sample view used by the AI price helper and the future cx_ai_reader.
-- It contains book/listing context and aggregate-friendly price samples only.
CREATE OR REPLACE VIEW v_ai_price_sample AS
SELECT
  b.isbn,
  b.title,
  co.course_code,
  co.course_name,
  ca.category_name,
  l.condition_grade,
  l.campus,
  o.amount AS sample_price,
  'COMPLETED' AS sample_source,
  o.updated_at AS sample_time
FROM trade_order AS o
JOIN listing AS l ON l.listing_id = o.listing_id
JOIN book AS b ON b.book_id = l.book_id
JOIN category AS ca ON ca.category_id = b.category_id
JOIN course AS co ON co.course_id = b.course_id
WHERE o.status = 'COMPLETED'
UNION ALL
SELECT
  b.isbn,
  b.title,
  co.course_code,
  co.course_name,
  ca.category_name,
  l.condition_grade,
  l.campus,
  l.sale_price AS sample_price,
  l.status AS sample_source,
  l.created_at AS sample_time
FROM listing AS l
JOIN book AS b ON b.book_id = l.book_id
JOIN category AS ca ON ca.category_id = b.category_id
JOIN course AS co ON co.course_id = b.course_id
WHERE l.status IN ('AVAILABLE', 'RESERVED', 'CONFIRMED');
