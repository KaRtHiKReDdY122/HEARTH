# HEARTH Power BI DAX measures

> **Superseded:** Use the current star-schema measures in [`DAX_MEASURES.md`](DAX_MEASURES.md). This earlier draft is retained for reference and should not be used to build the model because its fact-table relationship assumptions differ.

Create these measures in a dedicated measures table after loading MySQL tables into Power BI. They assume the source tables are named `transactions`, `budgets`, `savings_goals`, and `DimDate`; adapt names if Power Query renames them.

```DAX
Income :=
CALCULATE (
    SUM ( transactions[amount] ),
    transactions[transaction_type] = "Income"
)

Expenses :=
CALCULATE (
    SUM ( transactions[amount] ),
    transactions[transaction_type] = "Expense"
)

Net Savings :=
[Income] - [Expenses]

Savings Rate :=
DIVIDE ( [Net Savings], [Income], 0 )

Transaction Count :=
COUNTROWS ( transactions )

Average Expense :=
CALCULATE (
    AVERAGE ( transactions[amount] ),
    transactions[transaction_type] = "Expense"
)

Budget Limit :=
SUM ( budgets[limit_amount] )

Budget Actual :=
CALCULATE (
    SUM ( transactions[amount] ),
    transactions[transaction_type] = "Expense"
)

Budget Remaining :=
[Budget Limit] - [Budget Actual]

Budget Utilization :=
DIVIDE ( [Budget Actual], [Budget Limit], 0 )

Goal Target :=
SUM ( savings_goals[target_amount] )

Goal Current Savings :=
SUM ( savings_goals[current_amount] )

Goal Completion :=
DIVIDE ( [Goal Current Savings], [Goal Target], 0 )

Prior Month Expenses :=
CALCULATE ( [Expenses], DATEADD ( DimDate[Date], -1, MONTH ) )

Expense Change % :=
DIVIDE ( [Expenses] - [Prior Month Expenses], [Prior Month Expenses] )
```

Format savings rate, budget utilization, goal completion, and expense change as percentages. Configure a one-to-many `DimDate[Date]` to `transactions[transaction_date]` relationship. For budgets, create a first-of-month key from `budgets[budget_month]` and relate it to the date dimension at month grain; a text month must not be joined directly to a date. Validate that date and household filters propagate as intended before publishing.

The amounts use the household's configured currency. No currency conversion is included. `Goal Current Savings` totals goal-entered balances and should not be interpreted as a cash balance if users create overlapping goals.
