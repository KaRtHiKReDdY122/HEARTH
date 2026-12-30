USE hearth_finance;

-- Read-only reconciliation against the user-provided November targets.
-- Change @user_id only to the intended household owner. This script inserts
-- no data. Set the expected values in a local SQL session; do not commit
-- household financial totals into the public project repository.
SET @user_id = 1;
SET @start_date = '2026-11-01';
SET @end_date = '2026-11-30';
SET @expected_income = NULL;
SET @expected_expenses = NULL;
SET @expected_net_cash_flow = NULL;
SET @expected_transaction_count = NULL;

SELECT
  actual.actual_income,
  @expected_income AS expected_income,
  IF(@expected_income IS NULL, NULL, actual.actual_income - @expected_income) AS income_delta,
  actual.actual_expenses,
  @expected_expenses AS expected_expenses,
  IF(@expected_expenses IS NULL, NULL, actual.actual_expenses - @expected_expenses) AS expense_delta,
  actual.actual_income - actual.actual_expenses AS actual_net_cash_flow,
  @expected_net_cash_flow AS expected_net_cash_flow,
  IF(@expected_net_cash_flow IS NULL, NULL,
    (actual.actual_income - actual.actual_expenses) - @expected_net_cash_flow) AS net_cash_flow_delta,
  actual.actual_transaction_count,
  @expected_transaction_count AS expected_transaction_count,
  IF(@expected_transaction_count IS NULL, NULL,
    actual.actual_transaction_count - @expected_transaction_count) AS transaction_count_delta
FROM (
  SELECT
    COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0) AS actual_income,
    COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS actual_expenses,
    COUNT(*) AS actual_transaction_count
  FROM transactions
  WHERE user_id = @user_id
    AND transaction_date >= @start_date
    AND transaction_date < DATE_ADD(@end_date, INTERVAL 1 DAY)
) AS actual;

-- Category-level values and row counts help diagnose any remaining delta.
SELECT
  c.name AS category,
  c.kind,
  COUNT(t.id) AS transaction_count,
  COALESCE(SUM(t.amount), 0) AS total_amount
FROM categories AS c
LEFT JOIN transactions AS t
  ON t.category_id = c.id
 AND t.user_id = @user_id
 AND t.transaction_date >= @start_date
 AND t.transaction_date < DATE_ADD(@end_date, INTERVAL 1 DAY)
WHERE c.kind IN ('Income', 'Expense')
GROUP BY c.id, c.name, c.kind
HAVING COUNT(t.id) > 0
ORDER BY c.kind, total_amount DESC, c.name;
