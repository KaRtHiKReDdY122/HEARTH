INSERT OR IGNORE INTO users (id, name, email)
VALUES (1, 'The Morgan Household (Demo)', 'demo@hearth.example');

INSERT OR IGNORE INTO categories (name, kind) VALUES
  ('Salary', 'Income'), ('Freelance', 'Income'), ('Other income', 'Income'),
  ('Housing', 'Expense'), ('Groceries', 'Expense'), ('Transport', 'Expense'),
  ('Utilities', 'Expense'), ('Dining', 'Expense'), ('Health', 'Expense'),
  ('Entertainment', 'Expense'), ('Shopping', 'Expense'), ('Education', 'Expense');

INSERT INTO transactions
  (user_id, category_id, transaction_type, amount, person_merchant, transaction_date, payment_method, notes)
SELECT 1, c.id, d.kind, d.amount, d.merchant, d.day, d.method, d.note
FROM (
  SELECT 'Income' AS kind, 6200.00 AS amount, 'Northstar Studio (fictional employer)' AS merchant, '2026-09-01' AS day, 'Bank transfer' AS method, 'Demonstration salary' AS note, 'Salary' AS category
  UNION ALL SELECT 'Income', 6400, 'Northstar Studio (fictional employer)', '2026-10-01', 'Bank transfer', 'Demonstration salary', 'Salary'
  UNION ALL SELECT 'Income', 6400, 'Northstar Studio (fictional employer)', '2026-11-02', 'Bank transfer', 'Demonstration salary', 'Salary'
  UNION ALL SELECT 'Income', 6400, 'Northstar Studio (fictional employer)', '2026-12-01', 'Bank transfer', 'Demonstration salary', 'Salary'
  UNION ALL SELECT 'Expense', 3650, 'Juniper Property (fictional)', '2026-09-02', 'Bank transfer', 'Demonstration rent', 'Housing'
  UNION ALL SELECT 'Expense', 520, 'Green Basket (fictional)', '2026-09-06', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 'Expense', 145, 'City Transit (fictional)', '2026-09-09', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 'Expense', 180, 'Bright Grid (fictional)', '2026-09-15', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 'Expense', 95, 'Table & Thyme (fictional)', '2026-09-19', 'Card', 'Demonstration dining', 'Dining'
  UNION ALL SELECT 'Expense', 120, 'Cedar Clinic (fictional)', '2026-09-22', 'Card', 'Demonstration health', 'Health'
  UNION ALL SELECT 'Expense', 85, 'Stream House (fictional)', '2026-09-26', 'Card', 'Demonstration entertainment', 'Entertainment'
  UNION ALL SELECT 'Expense', 3650, 'Juniper Property (fictional)', '2026-10-02', 'Bank transfer', 'Demonstration rent', 'Housing'
  UNION ALL SELECT 'Expense', 610, 'Green Basket (fictional)', '2026-10-08', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 'Expense', 170, 'City Transit (fictional)', '2026-10-10', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 'Expense', 195, 'Bright Grid (fictional)', '2026-10-15', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 'Expense', 140, 'Table & Thyme (fictional)', '2026-10-21', 'Card', 'Demonstration dining', 'Dining'
  UNION ALL SELECT 'Expense', 3650, 'Juniper Property (fictional)', '2026-11-02', 'Bank transfer', 'Demonstration rent', 'Housing'
  UNION ALL SELECT 'Expense', 575, 'Green Basket (fictional)', '2026-11-06', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 'Expense', 165, 'City Transit (fictional)', '2026-11-10', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 'Expense', 205, 'Bright Grid (fictional)', '2026-11-16', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 'Expense', 115, 'Table & Thyme (fictional)', '2026-11-22', 'Card', 'Demonstration dining', 'Dining'
  UNION ALL SELECT 'Expense', 3650, 'Juniper Property (fictional)', '2026-12-02', 'Bank transfer', 'Demonstration rent', 'Housing'
  UNION ALL SELECT 'Expense', 590, 'Green Basket (fictional)', '2026-12-06', 'Card', 'Demonstration groceries', 'Groceries'
  UNION ALL SELECT 'Expense', 180, 'City Transit (fictional)', '2026-12-09', 'Card', 'Demonstration commute', 'Transport'
  UNION ALL SELECT 'Expense', 210, 'Bright Grid (fictional)', '2026-12-15', 'Bank transfer', 'Demonstration utilities', 'Utilities'
  UNION ALL SELECT 'Expense', 130, 'Table & Thyme (fictional)', '2026-12-20', 'Card', 'Demonstration dining', 'Dining'
) AS d
JOIN categories c ON c.name = d.category AND c.kind = d.kind;

INSERT OR IGNORE INTO budgets (user_id, category_id, budget_month, limit_amount)
SELECT 1, id, '2026-12', CASE name
  WHEN 'Groceries' THEN 650 WHEN 'Transport' THEN 250 WHEN 'Dining' THEN 300
  WHEN 'Utilities' THEN 300 ELSE 4000 END
FROM categories WHERE kind = 'Expense' AND name IN ('Groceries', 'Transport', 'Dining', 'Utilities', 'Housing');

INSERT INTO savings_goals (user_id, name, target_amount, current_amount, target_date, notes)
SELECT 1, 'Emergency fund', 12000.00, 5400.00, '2027-12-31', 'Fictional demonstration goal'
WHERE NOT EXISTS (SELECT 1 FROM savings_goals WHERE user_id = 1 AND name = 'Emergency fund');
INSERT INTO savings_goals (user_id, name, target_amount, current_amount, target_date, notes)
SELECT 1, 'Home energy upgrade', 4500.00, 1850.00, '2027-06-30', 'Fictional demonstration goal'
WHERE NOT EXISTS (SELECT 1 FROM savings_goals WHERE user_id = 1 AND name = 'Home energy upgrade');
