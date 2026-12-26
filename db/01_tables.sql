-- BookCycle schema: tables, primary keys, foreign keys and check constraints.
-- Target: MySQL 8.0.35, InnoDB, utf8mb4.
-- Run from an empty database. This script never drops an existing bookcycle database.

SET NAMES utf8mb4;

CREATE DATABASE IF NOT EXISTS bookcycle
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE bookcycle;

CREATE TABLE IF NOT EXISTS sys_role (
  role_id SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  role_code VARCHAR(20) NOT NULL,
  role_name VARCHAR(50) NOT NULL,
  description VARCHAR(255) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (role_id),
  UNIQUE KEY uq_role_code (role_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS category (
  category_id SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
  category_name VARCHAR(50) NOT NULL,
  description VARCHAR(255) NULL,
  sort_order INT NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (category_id),
  UNIQUE KEY uq_category_name (category_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS course (
  course_id INT UNSIGNED NOT NULL AUTO_INCREMENT,
  course_code VARCHAR(20) NOT NULL,
  course_name VARCHAR(100) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (course_id),
  UNIQUE KEY uq_course_code (course_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS student_user (
  user_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  student_no VARCHAR(20) NOT NULL,
  nickname VARCHAR(50) NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  phone_cipher VARBINARY(255) NOT NULL,
  phone_fingerprint CHAR(64) NOT NULL,
  phone_tail CHAR(4) NOT NULL,
  campus VARCHAR(50) NOT NULL,
  status ENUM('ACTIVE', 'SUSPENDED', 'DELETED') NOT NULL DEFAULT 'ACTIVE',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id),
  UNIQUE KEY uq_user_student_no (student_no),
  UNIQUE KEY uq_user_phone_fingerprint (phone_fingerprint),
  KEY ix_user_campus_status (campus, status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS user_role (
  user_id BIGINT UNSIGNED NOT NULL,
  role_id SMALLINT UNSIGNED NOT NULL,
  granted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, role_id),
  KEY ix_user_role_role (role_id),
  CONSTRAINT fk_user_role_user
    FOREIGN KEY (user_id) REFERENCES student_user (user_id)
    ON DELETE CASCADE ON UPDATE RESTRICT,
  CONSTRAINT fk_user_role_role
    FOREIGN KEY (role_id) REFERENCES sys_role (role_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS book (
  book_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  isbn CHAR(13) NOT NULL,
  title VARCHAR(200) NOT NULL,
  author VARCHAR(150) NOT NULL,
  category_id SMALLINT UNSIGNED NOT NULL,
  course_id INT UNSIGNED NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (book_id),
  UNIQUE KEY uq_book_isbn (isbn),
  INDEX idx_book_title (title),
  KEY ix_book_category (category_id),
  KEY ix_book_course (course_id),
  CONSTRAINT fk_book_category
    FOREIGN KEY (category_id) REFERENCES category (category_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_book_course
    FOREIGN KEY (course_id) REFERENCES course (course_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS listing (
  listing_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  book_id BIGINT UNSIGNED NOT NULL,
  seller_id BIGINT UNSIGNED NOT NULL,
  condition_grade ENUM('NEW', 'LIKE_NEW', 'GOOD', 'FAIR', 'POOR') NOT NULL,
  original_price DECIMAL(10,2) NOT NULL,
  sale_price DECIMAL(10,2) NOT NULL,
  campus VARCHAR(50) NOT NULL,
  description TEXT NULL,
  status ENUM('AVAILABLE', 'RESERVED', 'CONFIRMED', 'COMPLETED', 'OFFLINE') NOT NULL DEFAULT 'AVAILABLE',
  version INT UNSIGNED NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (listing_id),
  KEY ix_listing_book (book_id),
  KEY ix_listing_seller_status (seller_id, status),
  CONSTRAINT chk_listing_original_price CHECK (original_price > 0),
  CONSTRAINT chk_listing_sale_price CHECK (sale_price > 0 AND sale_price <= original_price),
  CONSTRAINT fk_listing_book
    FOREIGN KEY (book_id) REFERENCES book (book_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_listing_seller
    FOREIGN KEY (seller_id) REFERENCES student_user (user_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS listing_photo (
  photo_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  listing_id BIGINT UNSIGNED NOT NULL,
  photo_url VARCHAR(500) NOT NULL,
  sort_order SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (photo_id),
  KEY ix_listing_photo_listing (listing_id, sort_order),
  CONSTRAINT fk_listing_photo_listing
    FOREIGN KEY (listing_id) REFERENCES listing (listing_id)
    ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS favorite (
  user_id BIGINT UNSIGNED NOT NULL,
  listing_id BIGINT UNSIGNED NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, listing_id),
  KEY ix_favorite_listing (listing_id),
  CONSTRAINT fk_favorite_user
    FOREIGN KEY (user_id) REFERENCES student_user (user_id)
    ON DELETE CASCADE ON UPDATE RESTRICT,
  CONSTRAINT fk_favorite_listing
    FOREIGN KEY (listing_id) REFERENCES listing (listing_id)
    ON DELETE CASCADE ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS trade_order (
  order_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  order_no VARCHAR(32) NOT NULL,
  listing_id BIGINT UNSIGNED NOT NULL,
  buyer_id BIGINT UNSIGNED NOT NULL,
  seller_id BIGINT UNSIGNED NOT NULL,
  amount DECIMAL(10,2) NOT NULL,
  status ENUM('RESERVED', 'CONFIRMED', 'COMPLETED', 'CANCELLED', 'EXPIRED') NOT NULL DEFAULT 'RESERVED',
  idempotency_key VARCHAR(64) NOT NULL,
  expires_at DATETIME NOT NULL,
  version INT UNSIGNED NOT NULL DEFAULT 0,
  active_listing_id BIGINT UNSIGNED GENERATED ALWAYS AS (
    CASE WHEN status IN ('RESERVED', 'CONFIRMED', 'COMPLETED')
         THEN listing_id END
  ) STORED,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (order_id),
  UNIQUE KEY uq_active_order_listing (active_listing_id),
  KEY ix_order_listing (listing_id),
  KEY ix_order_buyer (buyer_id),
  KEY ix_order_seller (seller_id),
  KEY ix_order_status_expires (status, expires_at),
  CONSTRAINT chk_order_amount CHECK (amount > 0),
  CONSTRAINT chk_order_parties CHECK (buyer_id <> seller_id),
  CONSTRAINT fk_order_listing
    FOREIGN KEY (listing_id) REFERENCES listing (listing_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_order_buyer
    FOREIGN KEY (buyer_id) REFERENCES student_user (user_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_order_seller
    FOREIGN KEY (seller_id) REFERENCES student_user (user_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS order_event (
  event_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  order_id BIGINT UNSIGNED NOT NULL,
  old_status ENUM('RESERVED', 'CONFIRMED', 'COMPLETED', 'CANCELLED', 'EXPIRED') NULL,
  new_status ENUM('RESERVED', 'CONFIRMED', 'COMPLETED', 'CANCELLED', 'EXPIRED') NOT NULL,
  operator_id BIGINT UNSIGNED NULL,
  event_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  reason VARCHAR(255) NULL,
  PRIMARY KEY (event_id),
  KEY ix_order_event_order_time (order_id, event_time),
  KEY ix_order_event_operator (operator_id),
  CONSTRAINT fk_order_event_order
    FOREIGN KEY (order_id) REFERENCES trade_order (order_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_order_event_operator
    FOREIGN KEY (operator_id) REFERENCES student_user (user_id)
    ON DELETE SET NULL ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS review (
  review_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  order_id BIGINT UNSIGNED NOT NULL,
  reviewer_id BIGINT UNSIGNED NOT NULL,
  reviewee_id BIGINT UNSIGNED NOT NULL,
  rating TINYINT UNSIGNED NOT NULL,
  content VARCHAR(1000) NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (review_id),
  KEY ix_review_reviewee (reviewee_id, created_at),
  KEY ix_review_reviewer (reviewer_id),
  CONSTRAINT chk_review_rating CHECK (rating BETWEEN 1 AND 5),
  CONSTRAINT fk_review_order
    FOREIGN KEY (order_id) REFERENCES trade_order (order_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_review_reviewer
    FOREIGN KEY (reviewer_id) REFERENCES student_user (user_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT,
  CONSTRAINT fk_review_reviewee
    FOREIGN KEY (reviewee_id) REFERENCES student_user (user_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS ai_advice (
  advice_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  listing_id BIGINT UNSIGNED NOT NULL,
  model_name VARCHAR(100) NOT NULL,
  prompt_version VARCHAR(32) NOT NULL,
  input_digest CHAR(64) NOT NULL,
  output_json JSON NOT NULL,
  latency_ms INT UNSIGNED NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (advice_id),
  KEY ix_ai_advice_listing_time (listing_id, created_at),
  CONSTRAINT fk_ai_advice_listing
    FOREIGN KEY (listing_id) REFERENCES listing (listing_id)
    ON DELETE RESTRICT ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS operation_audit (
  audit_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NULL,
  action VARCHAR(64) NOT NULL,
  object_type VARCHAR(32) NOT NULL,
  object_id BIGINT UNSIGNED NULL,
  detail_json JSON NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (audit_id),
  KEY ix_audit_object_time (object_type, object_id, created_at),
  KEY ix_audit_user_time (user_id, created_at),
  CONSTRAINT fk_audit_user
    FOREIGN KEY (user_id) REFERENCES student_user (user_id)
    ON DELETE SET NULL ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS backup_record (
  backup_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  file_name VARCHAR(255) NOT NULL,
  backup_mode ENUM('SQL_EXPORT', 'MYSQLDUMP', 'CLIENT_TOOL') NOT NULL,
  checksum_sha256 CHAR(64) NULL,
  started_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  finished_at DATETIME NULL,
  status ENUM('RUNNING', 'SUCCESS', 'FAILED') NOT NULL DEFAULT 'RUNNING',
  operator_id BIGINT UNSIGNED NULL,
  error_message VARCHAR(500) NULL,
  PRIMARY KEY (backup_id),
  KEY ix_backup_started (started_at),
  KEY ix_backup_status (status),
  KEY ix_backup_operator (operator_id),
  CONSTRAINT fk_backup_operator
    FOREIGN KEY (operator_id) REFERENCES student_user (user_id)
    ON DELETE SET NULL ON UPDATE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS hot_keyword_cache (
  cache_id BIGINT UNSIGNED NOT NULL,
  keyword VARCHAR(64) NOT NULL,
  hit_count INT UNSIGNED NOT NULL DEFAULT 0,
  last_hit DATETIME NOT NULL,
  PRIMARY KEY (cache_id)
) ENGINE=MEMORY DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
