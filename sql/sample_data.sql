USE hearth_finance;

-- Entirely fictional demonstration records for the HEARTH sample household.
INSERT INTO users (id, name, email) VALUES
  (1, 'The Morgan Household (Demo)', 'demo@hearth.example')
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT INTO categories (name, kind) VALUES
  ('Salary', 'Income'), ('Freelance', 'Income'), ('Other income', 'Income'),
  ('Housing', 'Expense'), ('Groceries', 'Expense'), ('Transport', 'Expense'),
  ('Utilities', 'Expense'), ('Dining', 'Expense'), ('Health', 'Expense'),
  ('Entertainment', 'Expense'), ('Shopping', 'Expense'), ('Education', 'Expense')
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT INTO transactions
  (user_id, category_id, transaction_type, amount, person_merchant, transaction_date, payment_method, notes)
SELECT 1, c.id, 'Income', 6200.00, 'Northstar Studio (fictional employer)', '2026-09-01', 'Bank transfer', 'Demonstration salary'
FROM categories c WHERE c.name = 'Salary' AND c.kind = 'Income';
INSERT INTO transactions
  (user_id, category_id, transaction_type, amount, person_merchant, transaction_date, payment_method, notes)
SELECT 1, c.id, 'Income', 6400.00, 'Northstar Studio (fictional employer)', '2026-10-01', 'Bank transfer', 'Demonstration salary'
FROM categories c WHERE c.name = 'Salary' AND c.kind = 'Income';
INSERT INTO transactions
  (user_id, category_id, transaction_type, amount, person_merchant, transaction_date, payment_method, notes)
SELECT 1, c.id, 'Income', 6400.00, 'Northstar Studio (fictional employer)', '2026-11-02', 'Bank transfer', 'Demonstration salary'
FROM categories c WHERE c.name = 'Salary' AND c.kind = 'Income';
INSERT INTO transactions
  (user_id, category_id, transaction_type, amount, person_merchant, transaction_date, payment_method, notes)
SELECT 1, c.id, 'Income', 6400.00, 'Northstar Studio (fictional employer)', '2026-12-01', 'Bank transfer', 'Demonstration salary'
FROM categories c WHERE c.name = 'Salary' AND c.kind = 'Income';

INSERT INTO transactions
  (user_id, category_id, transaction_type, amount, person_merchant, transaction_date, payment_method, notes)
SELECT 1, c.id, 'Expense', d.amount, d.merchant, d.day, d.method, d.note
FROM (
  SELECT 3650.00 AS amount, 'Juniper Property (fictional)' AS merchant, '2026-09-02' AS day, 'Bank transfer' AS method, 'Demonstration rent' AS note, 'Housing' AS category
  UNION ALL SELECT 520, 'Green Basket (fictional)', '2026-09-06', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 145, 'City Transit (fictional)', '2026-09-09', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 180, 'Bright Grid (fictional)', '2026-09-15', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 95, 'Table & Thyme (fictional)', '2026-09-19', 'Card', 'Demonstration dining', 'Dining'
  UNION ALL SELECT 120, 'Cedar Clinic (fictional)', '2026-09-22', 'Card', 'Demonstration health', 'Health'
  UNION ALL SELECT 85, 'Stream House (fictional)', '2026-09-26', 'Card', 'Demonstration entertainment', 'Entertainment'
  UNION ALL SELECT 3650, 'Juniper Property (fictional)', '2026-10-02', 'Bank transfer', 'Demonstration rent', 'Housing'
  UNION ALL SELECT 610, 'Green Basket (fictional)', '2026-10-08', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 170, 'City Transit (fictional)', '2026-10-10', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 195, 'Bright Grid (fictional)', '2026-10-15', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 140, 'Table & Thyme (fictional)', '2026-10-21', 'Card', 'Demonstration dining', 'Dining'
  UNION ALL SELECT 3650, 'Juniper Property (fictional)', '2026-11-02', 'Bank transfer', 'Demonstration rent', 'Housing'
  UNION ALL SELECT 575, 'Green Basket (fictional)', '2026-11-06', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 165, 'City Transit (fictional)', '2026-11-10', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 205, 'Bright Grid (fictional)', '2026-11-16', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 115, 'Table & Thyme (fictional)', '2026-11-22', 'Card', 'Demonstration dining', 'Dining'
  UNION ALL SELECT 3650, 'Juniper Property (fictional)', '2026-12-02', 'Bank transfer', 'Demonstration rent', 'Housing'
  UNION ALL SELECT 590, 'Green Basket (fictional)', '2026-12-06', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 180, 'City Transit (fictional)', '2026-12-09', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 210, 'Bright Grid (fictional)', '2026-12-15', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 130, 'Table & Thyme (fictional)', '2026-12-20', 'Card', 'Demonstration dining', 'Dining'
) AS d
JOIN categories c ON c.name = d.category AND c.kind = 'Expense';

INSERT INTO budgets (user_id, category_id, budget_month, limit_amount)
SELECT 1, id, '2026-12', CASE name
  WHEN 'Groceries' THEN 650 WHEN 'Transport' THEN 250 WHEN 'Dining' THEN 300
  WHEN 'Utilities' THEN 300 ELSE 4000 END
FROM categories WHERE kind = 'Expense' AND name IN ('Groceries', 'Transport', 'Dining', 'Utilities', 'Housing');

INSERT INTO savings_goals (user_id, name, target_amount, current_amount, target_date, notes)
VALUES
  (1, 'Emergency fund', 12000.00, 5400.00, '2027-12-31', 'Fictional demonstration goal'),
  (1, 'Home energy upgrade', 4500.00, 1850.00, '2027-06-30', 'Fictional demonstration goal');
