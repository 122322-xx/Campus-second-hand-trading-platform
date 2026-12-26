-- Core order procedures. These are the SQL-layer implementation used by B's API.
-- Run after db/01_tables.sql, db/02_indexes.sql and db/03_views.sql.

USE bookcycle;

DROP PROCEDURE IF EXISTS sp_claim_listing;
DROP PROCEDURE IF EXISTS sp_change_order_status;
DROP PROCEDURE IF EXISTS sp_expire_reservations;

DELIMITER $$

CREATE PROCEDURE sp_claim_listing(
  IN p_listing_id BIGINT UNSIGNED,
  IN p_buyer_id BIGINT UNSIGNED,
  IN p_idempotency_key VARCHAR(64)
)
SQL SECURITY INVOKER
proc: BEGIN
  DECLARE v_existing_order_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_existing_listing_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_existing_buyer_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_buyer_status VARCHAR(16) DEFAULT NULL;
  DECLARE v_seller_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_listing_status VARCHAR(16) DEFAULT NULL;
  DECLARE v_sale_price DECIMAL(10,2) DEFAULT NULL;
  DECLARE v_order_id BIGINT UNSIGNED DEFAULT NULL;

  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    SET @app_user_id = NULL;
    RESIGNAL;
  END;

  IF p_listing_id IS NULL OR p_buyer_id IS NULL
     OR p_idempotency_key IS NULL OR CHAR_LENGTH(TRIM(p_idempotency_key)) = 0 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'INVALID_ARGUMENT';
  END IF;

  START TRANSACTION;

  -- Fast path for a completed retry. This is a consistent read without a gap
  -- lock; the authoritative re-check happens after the listing lock below.
  SELECT order_id, listing_id, buyer_id
    INTO v_existing_order_id, v_existing_listing_id, v_existing_buyer_id
    FROM trade_order
   WHERE idempotency_key = p_idempotency_key;

  IF v_existing_order_id IS NOT NULL THEN
    IF v_existing_listing_id = p_listing_id AND v_existing_buyer_id = p_buyer_id THEN
      COMMIT;
      SELECT order_id, order_no, listing_id, buyer_id, seller_id, amount, status, version, 1 AS replayed
        FROM trade_order
       WHERE order_id = v_existing_order_id;
      SET @app_user_id = NULL;
      LEAVE proc;
    ELSE
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'IDEMPOTENCY_KEY_CONFLICT';
    END IF;
  END IF;

  SELECT status INTO v_buyer_status
    FROM student_user
   WHERE user_id = p_buyer_id;
  IF v_buyer_status IS NULL OR v_buyer_status <> 'ACTIVE' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'BUYER_NOT_ACTIVE';
  END IF;

  -- Lock the listing row. A concurrent claim waits here, then re-reads the
  -- committed status and receives LISTING_NOT_AVAILABLE if another buyer won.
  SELECT seller_id, status, sale_price
    INTO v_seller_id, v_listing_status, v_sale_price
    FROM listing
   WHERE listing_id = p_listing_id
   FOR UPDATE;

  IF v_seller_id IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'LISTING_NOT_FOUND';
  END IF;

  -- Now that this listing is locked, a locking re-check sees an idempotent
  -- order committed by a concurrent request that held the same listing lock.
  SELECT order_id, listing_id, buyer_id
    INTO v_existing_order_id, v_existing_listing_id, v_existing_buyer_id
    FROM trade_order
   WHERE idempotency_key = p_idempotency_key
   FOR UPDATE;
  IF v_existing_order_id IS NOT NULL THEN
    IF v_existing_listing_id = p_listing_id AND v_existing_buyer_id = p_buyer_id THEN
      COMMIT;
      SELECT order_id, order_no, listing_id, buyer_id, seller_id, amount, status, version, 1 AS replayed
        FROM trade_order
       WHERE order_id = v_existing_order_id;
      SET @app_user_id = NULL;
      LEAVE proc;
    ELSE
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'IDEMPOTENCY_KEY_CONFLICT';
    END IF;
  END IF;

  IF v_seller_id = p_buyer_id THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'BUYER_CANNOT_BE_SELLER';
  END IF;
  IF v_listing_status <> 'AVAILABLE' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'LISTING_NOT_AVAILABLE';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM student_user WHERE user_id = v_seller_id AND status = 'ACTIVE') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'SELLER_NOT_ACTIVE';
  END IF;

  SET @app_user_id = p_buyer_id;

  INSERT INTO trade_order
    (order_no, listing_id, buyer_id, seller_id, amount, status, idempotency_key, expires_at, version)
  VALUES
    (CONCAT('BC', LPAD(UUID_SHORT(), 20, '0')), p_listing_id, p_buyer_id, v_seller_id,
     v_sale_price, 'RESERVED', p_idempotency_key, DATE_ADD(NOW(), INTERVAL 24 HOUR), 0);
  SET v_order_id = LAST_INSERT_ID();

  UPDATE listing
     SET status = 'RESERVED', version = version + 1
   WHERE listing_id = p_listing_id AND status = 'AVAILABLE';
  IF ROW_COUNT() <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'LISTING_STATE_CONFLICT';
  END IF;

  COMMIT;
  SET @app_user_id = NULL;

  SELECT order_id, order_no, listing_id, buyer_id, seller_id, amount, status, version, 0 AS replayed
    FROM trade_order
   WHERE order_id = v_order_id;
END proc $$

CREATE PROCEDURE sp_change_order_status(
  IN p_order_id BIGINT UNSIGNED,
  IN p_action VARCHAR(16),
  IN p_actor_id BIGINT UNSIGNED
)
SQL SECURITY INVOKER
proc: BEGIN
  DECLARE v_listing_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_buyer_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_seller_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_old_status VARCHAR(16) DEFAULT NULL;
  DECLARE v_expires_at DATETIME DEFAULT NULL;
  DECLARE v_listing_status VARCHAR(16) DEFAULT NULL;
  DECLARE v_new_status VARCHAR(16) DEFAULT NULL;
  DECLARE v_action VARCHAR(16) DEFAULT NULL;

  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    SET @app_user_id = NULL;
    RESIGNAL;
  END;

  SET v_action = UPPER(TRIM(p_action));
  IF p_order_id IS NULL OR p_actor_id IS NULL OR v_action IS NULL
     OR v_action NOT IN ('CONFIRM', 'COMPLETE', 'CANCEL') THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'INVALID_ARGUMENT';
  END IF;

  START TRANSACTION;

  SELECT listing_id, buyer_id, seller_id, status, expires_at
    INTO v_listing_id, v_buyer_id, v_seller_id, v_old_status, v_expires_at
    FROM trade_order
   WHERE order_id = p_order_id
   FOR UPDATE;

  IF v_listing_id IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'ORDER_NOT_FOUND';
  END IF;

  SELECT status INTO v_listing_status
    FROM listing
   WHERE listing_id = v_listing_id
   FOR UPDATE;
  IF v_listing_status IS NULL THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'LISTING_NOT_FOUND';
  END IF;

  SET @app_user_id = p_actor_id;

  IF v_action = 'CONFIRM' THEN
    IF v_old_status <> 'RESERVED' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'INVALID_ORDER_TRANSITION';
    END IF;
    IF p_actor_id <> v_seller_id THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'ONLY_SELLER_CAN_CONFIRM';
    END IF;
    IF v_expires_at <= NOW() THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'RESERVATION_EXPIRED';
    END IF;
    SET v_new_status = 'CONFIRMED';
    UPDATE listing
       SET status = 'CONFIRMED', version = version + 1
     WHERE listing_id = v_listing_id AND status = 'RESERVED';
    IF ROW_COUNT() <> 1 THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'LISTING_STATE_CONFLICT';
    END IF;
  ELSEIF v_action = 'COMPLETE' THEN
    IF v_old_status <> 'CONFIRMED' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'INVALID_ORDER_TRANSITION';
    END IF;
    IF p_actor_id <> v_seller_id THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'ONLY_SELLER_CAN_COMPLETE';
    END IF;
    SET v_new_status = 'COMPLETED';
    UPDATE listing
       SET status = 'COMPLETED', version = version + 1
     WHERE listing_id = v_listing_id AND status = 'CONFIRMED';
    IF ROW_COUNT() <> 1 THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'LISTING_STATE_CONFLICT';
    END IF;
  ELSE
    IF v_old_status NOT IN ('RESERVED', 'CONFIRMED') THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'INVALID_ORDER_TRANSITION';
    END IF;
    IF p_actor_id <> v_buyer_id AND p_actor_id <> v_seller_id THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'ONLY_ORDER_PARTY_CAN_CANCEL';
    END IF;
    SET v_new_status = 'CANCELLED';
    UPDATE listing
       SET status = 'AVAILABLE', version = version + 1
     WHERE listing_id = v_listing_id AND status = v_old_status;
    IF ROW_COUNT() <> 1 THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'LISTING_STATE_CONFLICT';
    END IF;
  END IF;

  UPDATE trade_order
     SET status = v_new_status, version = version + 1, updated_at = NOW()
   WHERE order_id = p_order_id;
  IF ROW_COUNT() <> 1 THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'ORDER_STATE_CONFLICT';
  END IF;

  COMMIT;
  SET @app_user_id = NULL;

  SELECT order_id, order_no, listing_id, buyer_id, seller_id, amount, status, version, updated_at
    FROM trade_order
   WHERE order_id = p_order_id;
END proc $$

CREATE PROCEDURE sp_expire_reservations(
  IN p_now DATETIME
)
SQL SECURITY INVOKER
proc: BEGIN
  DECLARE v_now DATETIME DEFAULT NULL;
  DECLARE v_count INT DEFAULT 0;
  DECLARE EXIT HANDLER FOR SQLEXCEPTION
  BEGIN
    ROLLBACK;
    SET @app_user_id = NULL;
    RESIGNAL;
  END;

  SET v_now = COALESCE(p_now, NOW());
  START TRANSACTION;
  SET @app_user_id = NULL;

  UPDATE trade_order AS o
    JOIN listing AS l ON l.listing_id = o.listing_id
     SET o.status = 'EXPIRED',
         o.version = o.version + 1,
         o.updated_at = v_now,
         l.status = 'AVAILABLE',
         l.version = l.version + 1
   WHERE o.status = 'RESERVED'
     AND o.expires_at <= v_now
     AND l.status = 'RESERVED';
  -- One active order per listing (uq_active_order_listing). Each match
  -- changes exactly two rows, one in trade_order and one in listing.
  SET v_count = ROW_COUNT() DIV 2;

  COMMIT;
  SELECT v_count AS expired_orders;
END proc $$

DELIMITER ;
