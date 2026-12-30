CREATE DATABASE IF NOT EXISTS hearth_finance
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE hearth_finance;

CREATE TABLE IF NOT EXISTS users (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(254) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_email (email)
);

CREATE TABLE IF NOT EXISTS categories (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  name VARCHAR(80) NOT NULL,
  kind ENUM('Income', 'Expense') NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_categories_id_kind (id, kind),
  UNIQUE KEY uq_category_name_kind (name, kind)
);

CREATE TABLE IF NOT EXISTS transactions (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  category_id BIGINT UNSIGNED NOT NULL,
  transaction_type ENUM('Income', 'Expense') NOT NULL,
  amount DECIMAL(12,2) NOT NULL,
  person_merchant VARCHAR(160) NOT NULL DEFAULT '',
  transaction_date DATE NOT NULL,
  payment_method VARCHAR(40) NOT NULL,
  notes VARCHAR(1000) NOT NULL DEFAULT '',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_transactions_user_date (user_id, transaction_date),
  KEY ix_transactions_user_category (user_id, category_id),
  CONSTRAINT chk_transaction_amount CHECK (amount > 0),
  CONSTRAINT fk_transaction_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_transaction_category_kind FOREIGN KEY (category_id, transaction_type)
    REFERENCES categories (id, kind)
);

CREATE TABLE IF NOT EXISTS budgets (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  category_id BIGINT UNSIGNED NOT NULL,
  category_kind ENUM('Income', 'Expense') NOT NULL DEFAULT 'Expense',
  budget_month CHAR(7) NOT NULL,
  limit_amount DECIMAL(12,2) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  UNIQUE KEY uq_budget_user_category_month (user_id, category_id, budget_month),
  CONSTRAINT chk_budget_amount CHECK (limit_amount > 0),
  CONSTRAINT chk_budget_category_kind CHECK (category_kind = 'Expense'),
  CONSTRAINT chk_budget_month CHECK (budget_month REGEXP '^[0-9]{4}-(0[1-9]|1[0-2])$'),
  CONSTRAINT fk_budget_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
  CONSTRAINT fk_budget_category_kind FOREIGN KEY (category_id, category_kind)
    REFERENCES categories (id, kind)
);

CREATE TABLE IF NOT EXISTS savings_goals (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id BIGINT UNSIGNED NOT NULL,
  name VARCHAR(120) NOT NULL,
  target_amount DECIMAL(12,2) NOT NULL,
  current_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
  target_date DATE NULL,
  notes VARCHAR(1000) NOT NULL DEFAULT '',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  KEY ix_goals_user_target_date (user_id, target_date),
  CONSTRAINT chk_goal_target CHECK (target_amount > 0),
  CONSTRAINT chk_goal_current CHECK (current_amount >= 0),
  CONSTRAINT fk_goal_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
