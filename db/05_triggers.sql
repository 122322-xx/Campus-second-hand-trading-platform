-- Triggers for order audit, review integrity and listing price audit.
-- Run after db/01_tables.sql and db/04_procedures.sql.

USE bookcycle;

DROP TRIGGER IF EXISTS trg_order_event_after_insert;
DROP TRIGGER IF EXISTS trg_order_event_after_update;
DROP TRIGGER IF EXISTS trg_review_before_insert;
DROP TRIGGER IF EXISTS trg_listing_price_audit;

DELIMITER $$

CREATE TRIGGER trg_order_event_after_insert
AFTER INSERT ON trade_order
FOR EACH ROW
BEGIN
  INSERT INTO order_event
    (order_id, old_status, new_status, operator_id, reason)
  VALUES
    (NEW.order_id, NULL, NEW.status,
     (SELECT user_id FROM student_user WHERE user_id = @app_user_id),
     'ORDER_CREATED');
END$$

CREATE TRIGGER trg_order_event_after_update
AFTER UPDATE ON trade_order
FOR EACH ROW
BEGIN
  IF NOT (OLD.status <=> NEW.status) THEN
    INSERT INTO order_event
      (order_id, old_status, new_status, operator_id, reason)
    VALUES
      (NEW.order_id, OLD.status, NEW.status,
       (SELECT user_id FROM student_user WHERE user_id = @app_user_id),
       'STATUS_CHANGED');
  END IF;
END$$

CREATE TRIGGER trg_review_before_insert
BEFORE INSERT ON review
FOR EACH ROW
BEGIN
  DECLARE v_status VARCHAR(16) DEFAULT NULL;
  DECLARE v_buyer_id BIGINT UNSIGNED DEFAULT NULL;
  DECLARE v_seller_id BIGINT UNSIGNED DEFAULT NULL;

  SELECT status, buyer_id, seller_id
    INTO v_status, v_buyer_id, v_seller_id
    FROM trade_order
   WHERE order_id = NEW.order_id;

  IF v_status IS NULL OR v_status <> 'COMPLETED' THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'REVIEW_REQUIRES_COMPLETED_ORDER';
  END IF;
  IF NEW.reviewer_id <> v_buyer_id OR NEW.reviewee_id <> v_seller_id THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'REVIEW_PARTICIPANTS_MUST_MATCH_ORDER';
  END IF;
END$$

CREATE TRIGGER trg_listing_price_audit
BEFORE UPDATE ON listing
FOR EACH ROW
BEGIN
  IF NEW.sale_price <> OLD.sale_price THEN
    IF OLD.status <> 'AVAILABLE' THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'PRICE_CHANGE_ONLY_AVAILABLE';
    END IF;
    INSERT INTO operation_audit
      (user_id, action, object_type, object_id, detail_json)
    VALUES
      ((SELECT user_id FROM student_user WHERE user_id = @app_user_id),
       'PRICE_CHANGE', 'LISTING', OLD.listing_id,
       JSON_OBJECT('old_price', OLD.sale_price, 'new_price', NEW.sale_price));
  END IF;
END$$

DELIMITER ;
