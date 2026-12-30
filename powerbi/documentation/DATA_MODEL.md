# HEARTH Power BI data model

## Model scope

Use the MySQL tables as read-only source facts and dimensions. In Power Query, rename tables as follows:

| MySQL source | Power BI model name | Grain / purpose |
|---|---|---|
| `users` | `DimUser` | One household/account owner |
| `categories` | `DimCategory` | One category and kind (`Income` or `Expense`) |
| `transactions` | `FactTransactions` | One stored income or expense row |
| `budgets` | `FactBudgets` | One category budget per household and `YYYY-MM` |
| `savings_goals` | `FactSavingsGoals` | One goal per row |
| DAX date table | `DimDate` | One calendar day |
| DAX month table | `DimMonth` | One calendar month, including `MonthStart` |

Add these date keys in Power Query:

- `FactTransactions[TransactionMonthStart]`: first day of `transaction_date`'s month.
- `FactBudgets[BudgetMonthStart]`: parse `budget_month` (`YYYY-MM`) as the first day of that month.

Keep the original `transaction_date` and `budget_month` fields for detail/display. Do not join the text `YYYY-MM` value directly to a date column.

## Relationships

Create one-to-many, single-direction relationships from dimensions to facts:

| One side | Many side | Active? |
|---|---|---|
| `DimUser[id]` | `FactTransactions[user_id]` | Yes |
| `DimUser[id]` | `FactBudgets[user_id]` | Yes |
| `DimUser[id]` | `FactSavingsGoals[user_id]` | Yes |
| `DimCategory[id]` | `FactTransactions[category_id]` | Yes |
| `DimCategory[id]` | `FactBudgets[category_id]` | Yes |
| `DimDate[Date]` | `FactTransactions[transaction_date]` | Yes |
| `DimMonth[MonthStart]` | `FactTransactions[TransactionMonthStart]` | Yes |
| `DimMonth[MonthStart]` | `FactBudgets[BudgetMonthStart]` | Yes |
| `DimDate[Date]` | `FactSavingsGoals[target_date]` | No; optional inactive relationship for target-date analysis |

There is deliberately **no direct relationship between the transaction and budget facts**, and no relationship from `DimDate` to `DimMonth`. Those joins would create ambiguous paths or incorrect many-to-many totals. Use `DimMonth[Year]` and `DimMonth[MonthLabel]` for year/month slicers that should filter both transactions and budgets. Use `DimDate[Date]` only for transaction-day filters. Month-level budget comparisons rely on `DimMonth`.

Sort `DimMonth[MonthLabel]` by `DimMonth[MonthStart]`, and `DimDate[MonthName]` by `DimDate[MonthNumber]`. Mark `DimDate` as the model's date table using `DimDate[Date]`.

## Date dimensions

Create `DimDate` and `DimMonth` with the DAX definitions in [`DAX_MEASURES.md`](DAX_MEASURES.md). The month table should contain every month between the minimum and maximum dates in the loaded transaction/goal data, not just months with transactions. That makes prior-month calculations and slicers stable.

## Filter behavior

- `DimMonth` month/year filters both transaction and budget facts, so category budget actuals compare to the correct period.
- `DimCategory` filters expense and income categories and category budgets.
- `DimUser` limits all facts to the selected household.
- `DimDate` day-level filters transactions. It is not a substitute for the month dimension on budget visuals.
- Savings-goal rows have no transaction category. They are filtered by household; use their target date only when explicitly analyzing goal deadlines.

Do not enable bidirectional filtering to make a visual appear to work. Review the model path and use a measure or explicit slicer if a required behavior is unclear.
