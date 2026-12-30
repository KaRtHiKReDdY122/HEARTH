USE hearth_finance;

-- Parameterize every value supplied by an application or report consumer.
SELECT t.id, t.transaction_type, t.amount, c.name AS category,
       t.person_merchant, t.transaction_date, t.payment_method, t.notes
FROM transactions t
JOIN categories c ON c.id = t.category_id
WHERE t.user_id = ? AND t.transaction_date BETWEEN ? AND ?
ORDER BY t.transaction_date DESC, t.id DESC;

SELECT c.name AS category, SUM(t.amount) AS actual_spend
FROM transactions t
JOIN categories c ON c.id = t.category_id
WHERE t.user_id = ? AND t.transaction_type = 'Expense'
  AND DATE_FORMAT(t.transaction_date, '%Y-%m') = ?
GROUP BY c.id, c.name
ORDER BY actual_spend DESC;

SELECT b.budget_month, c.name AS category, b.limit_amount,
       COALESCE(SUM(t.amount), 0) AS actual_spend,
       b.limit_amount - COALESCE(SUM(t.amount), 0) AS remaining
FROM budgets b
JOIN categories c ON c.id = b.category_id
LEFT JOIN transactions t ON t.user_id = b.user_id
  AND t.category_id = b.category_id
  AND t.transaction_type = 'Expense'
  AND DATE_FORMAT(t.transaction_date, '%Y-%m') = b.budget_month
WHERE b.user_id = ? AND b.budget_month = ?
GROUP BY b.id, b.budget_month, c.name, b.limit_amount;
