-- Representative business queries for S3 and SQL-layer checks for S8-S14.
-- These are read-only examples except for the commented transaction example.

USE bookcycle;

-- Q1 / S3: browse available listings by course, campus and price.
SELECT listing_id, title, course_code, course_name, condition_grade,
       sale_price, campus, seller_nickname, created_at
FROM v_public_listing
WHERE status = 'AVAILABLE'
  AND campus = '东校区'
  AND course_code = 'CS101'
ORDER BY sale_price ASC, created_at DESC
LIMIT 20;

-- Q2 / S3: keyword search using the title index where the optimizer can use it.
SELECT listing_id, title, author, course_name, condition_grade, sale_price, campus
FROM v_public_listing
WHERE status = 'AVAILABLE'
  AND (title LIKE '数据库%' OR course_name LIKE '%数据库%')
ORDER BY sale_price ASC
LIMIT 20;

-- Q3 / S3: price range filter.
SELECT listing_id, title, condition_grade, original_price, sale_price, campus
FROM v_public_listing
WHERE status = 'AVAILABLE'
  AND sale_price BETWEEN 20.00 AND 80.00
ORDER BY sale_price, listing_id
LIMIT 30;

-- Q4 / S8: per-buyer completed-order summary with a LEFT JOIN.
SELECT
  u.user_id,
  u.nickname,
  u.campus,
  COUNT(o.order_id) AS completed_orders,
  COALESCE(SUM(o.amount), 0.00) AS total_spent
FROM student_user AS u
LEFT JOIN trade_order AS o
  ON o.buyer_id = u.user_id AND o.status = 'COMPLETED'
WHERE u.status = 'ACTIVE'
GROUP BY u.user_id, u.nickname, u.campus
HAVING COUNT(o.order_id) > 0
ORDER BY total_spent DESC, completed_orders DESC, u.user_id
LIMIT 20;

-- Q5 / S8: seller completed orders and average received rating.
SELECT
  u.user_id,
  u.nickname,
  COUNT(DISTINCT o.order_id) AS completed_sales,
  COALESCE(SUM(o.amount), 0.00) AS gross_amount,
  ROUND(AVG(r.rating), 2) AS avg_rating
FROM student_user AS u
LEFT JOIN trade_order AS o
  ON o.seller_id = u.user_id AND o.status = 'COMPLETED'
LEFT JOIN review AS r
  ON r.order_id = o.order_id AND r.reviewee_id = u.user_id
WHERE u.status = 'ACTIVE'
GROUP BY u.user_id, u.nickname
HAVING COUNT(DISTINCT o.order_id) > 0
ORDER BY completed_sales DESC, gross_amount DESC, u.user_id
LIMIT 20;

-- Q6 / S6 data source: completed-order price statistics by course and condition.
SELECT course_code, course_name, condition_grade, sample_count,
       avg_price, min_price, max_price
FROM v_course_price_stats
ORDER BY course_code, FIELD(condition_grade, 'NEW', 'LIKE_NEW', 'GOOD', 'FAIR', 'POOR');

-- Q7 / S8: category distribution and availability rate.
SELECT
  c.category_id,
  c.category_name,
  COUNT(*) AS listing_count,
  SUM(CASE WHEN l.status = 'AVAILABLE' THEN 1 ELSE 0 END) AS available_count,
  ROUND(AVG(l.sale_price), 2) AS avg_sale_price
FROM listing AS l
JOIN book AS b ON b.book_id = l.book_id
JOIN category AS c ON c.category_id = b.category_id
GROUP BY c.category_id, c.category_name
ORDER BY listing_count DESC, c.category_id;

-- Q8 / S8: order count and audit-event count by current status.
SELECT o.status, COUNT(DISTINCT o.order_id) AS order_count,
       COUNT(e.event_id) AS event_count
FROM trade_order AS o
LEFT JOIN order_event AS e ON e.order_id = o.order_id
GROUP BY o.status
ORDER BY FIELD(o.status, 'RESERVED', 'CONFIRMED', 'COMPLETED', 'CANCELLED', 'EXPIRED');

-- Q9 / S8: data-integrity checks; all violation counts should be zero.
SELECT
  'active_order_conflict' AS check_name,
  COUNT(*) AS violations
FROM (
  SELECT listing_id
  FROM trade_order
  WHERE status IN ('RESERVED', 'CONFIRMED', 'COMPLETED')
  GROUP BY listing_id
  HAVING COUNT(*) > 1
) AS conflicts
UNION ALL
SELECT
  'listing_status_mismatch',
  COUNT(*)
FROM listing AS l
LEFT JOIN trade_order AS o ON o.active_listing_id = l.listing_id
WHERE
  (l.status IN ('RESERVED', 'CONFIRMED', 'COMPLETED')
   AND (o.order_id IS NULL OR o.status <> l.status))
  OR
  (l.status IN ('AVAILABLE', 'OFFLINE') AND o.order_id IS NOT NULL)
UNION ALL
SELECT
  'review_order_mismatch',
  COUNT(*)
FROM review AS r
LEFT JOIN trade_order AS o ON o.order_id = r.order_id
WHERE o.order_id IS NULL
   OR o.status <> 'COMPLETED'
   OR r.reviewer_id <> o.buyer_id
   OR r.reviewee_id <> o.seller_id;

-- Q10 / S8: review rating distribution.
SELECT rating, COUNT(*) AS review_count,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM review), 2) AS percentage
FROM review
GROUP BY rating
ORDER BY rating DESC;

-- Q11: a sample price history view row set for AI context.
SELECT isbn, title, course_code, condition_grade, campus,
       sample_price, sample_source, sample_time
FROM v_ai_price_sample
WHERE isbn = (SELECT isbn FROM book ORDER BY book_id LIMIT 1)
ORDER BY sample_time DESC
LIMIT 12;

-- Q12 / S3: window function example: three cheapest available listings per course.
WITH ranked_listing AS (
  SELECT
    course_code,
    course_name,
    listing_id,
    title,
    condition_grade,
    sale_price,
    ROW_NUMBER() OVER (
      PARTITION BY course_code
      ORDER BY sale_price ASC, listing_id ASC
    ) AS price_rank
  FROM v_public_listing
  WHERE status = 'AVAILABLE'
)
SELECT course_code, course_name, listing_id, title, condition_grade, sale_price, price_rank
FROM ranked_listing
WHERE price_rank <= 3
ORDER BY course_code, price_rank;

-- Q13 / S3: EXISTS example: courses with at least one available listing.
SELECT c.course_id, c.course_code, c.course_name
FROM course AS c
WHERE EXISTS (
  SELECT 1
  FROM book AS b
  JOIN listing AS l ON l.book_id = b.book_id
  WHERE b.course_id = c.course_id
    AND l.status = 'AVAILABLE'
)
ORDER BY c.course_code;

-- Q14 / auxiliary transaction pattern used in the evidence run.
-- This block is intentionally commented because a demo SELECT script should not
-- mutate the seeded database. See docs/verification.md for the executed version.
/*
SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;
START TRANSACTION;
UPDATE listing
   SET sale_price = sale_price - 1.00, version = version + 1
 WHERE listing_id = 1 AND status = 'AVAILABLE';
SELECT listing_id, sale_price, version FROM listing WHERE listing_id = 1;
ROLLBACK;
SELECT listing_id, sale_price, version FROM listing WHERE listing_id = 1;
*/
