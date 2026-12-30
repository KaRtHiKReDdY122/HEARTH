# HEARTH Power BI reporting setup

> **Updated guide:** Follow [`CONNECT_MYSQL.md`](CONNECT_MYSQL.md), [`DATA_MODEL.md`](DATA_MODEL.md), and [`REFRESH_AND_VALIDATION.md`](REFRESH_AND_VALIDATION.md) for the current model and validation steps. This earlier overview is retained for reference; the model and measure definitions below are superseded by `DATA_MODEL.md` and `DAX_MEASURES.md`.

This guide describes a new Power BI connection to the `hearth_finance` MySQL database. It is a setup/model specification only: no `.pbix` report or live connection was created or verified in the project environment.

## Prerequisites and connection

1. Install MySQL 8.0+, create the database with `sql/schema.sql`, and load `sql/sample_data.sql` if a fictional demonstration dataset is desired.
2. Install the supported MySQL Connector/NET provider required by your Power BI Desktop release, then restart Power BI Desktop if the installer requests it.
3. In Power BI Desktop choose **Get data → MySQL database**. Enter the server/port (for example `localhost:3306`) and database `hearth_finance`.
4. Choose **Import** for scheduled refresh and responsive report interaction, or **DirectQuery** only after testing connector and query support for the desired deployment.
5. Authenticate using a dedicated read-only reporting account. Grant it only `SELECT` on the reporting database. Do not use the Flask application's write account or embed credentials in a report shared outside the household.
6. Select `users`, `categories`, `transactions`, `budgets`, and `savings_goals`. Exclude or apply a `user_id` filter if the database ever contains multiple households.
7. Configure refresh credentials/gateway in Power BI Service for a hosted MySQL server. A local desktop connection alone does not publish or schedule a report.

Power BI's MySQL provider and connector behavior depend on the installed Power BI Desktop and MySQL connector versions. Verify in the target desktop environment; this guide does not claim the connection was run.

## Model and relationships

Use the normalized source tables as a starting point. For a star-schema report, create a dedicated `DimDate` table in Power BI, plus role-appropriate category dimensions if separate income and expense slicers are needed.

| One side | Many side | Relationship |
|---|---|---|
| `users[id]` | `transactions[user_id]` | 1:* |
| `users[id]` | `budgets[user_id]` | 1:* |
| `users[id]` | `savings_goals[user_id]` | 1:* |
| `categories[id]` | `transactions[category_id]` | 1:* |
| `categories[id]` | `budgets[category_id]` | 1:* |
| `DimDate[Date]` | `transactions[transaction_date]` | 1:* active |

The budget period is a `YYYY-MM` string. Add a first-of-month key (for example `BudgetMonthStart`) in Power Query or a calculated column to relate it to `DimDate[Date]` at month grain. Do not join transaction dates to budget month text. Use single-direction filters from dimensions to facts, and avoid bidirectional paths unless a reviewed model requires one.

Financial measures below assume table names `transactions`, `budgets`, `savings_goals`, and `DimDate`. Rename source tables in Power Query or adapt the measures consistently if you choose presentation-friendly names.

## Planned report pages

1. **Financial Overview** — income, expense, net savings, savings rate, transaction count cards; monthly income/expense combo chart; date and household slicers; category and payment-method summaries.
2. **Expense Analysis** — category spend bar chart, category share, merchant table, monthly trend, and type/category/date slicers.
3. **Budget Analysis** — budget limit versus actual clustered bars, remaining amount and utilization cards, category/month slicers, and an exceeded/near-limit table.
4. **Savings and Financial Trends** — goal target/current/progress visuals, goal target-date table, monthly savings trend, and income-versus-expense change.

Use an accessible color palette and titles that retain the selected reporting period. A Power BI page should make clear whether its totals use Import refresh data or DirectQuery data.

## DAX measures

The same measures are provided as a standalone copy in [`dax_measures.md`](dax_measures.md).

Create these measures in a dedicated measures table after loading the source tables. Monetary amounts are displayed in the database's configured household currency; currency conversion is not modeled here.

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

Format `Savings Rate`, `Budget Utilization`, `Goal Completion`, and `Expense Change %` as percentages. Set expense and income visuals to filter on transaction type or use the measures above. Test that date slicers filter transaction measures and that budget month filtering uses the month key rather than a text/date mismatch. Avoid treating the sum of goals as a cash balance: current savings are goal-specific entered values and may overlap if users define overlapping goals.

## Data stewardship

The demonstration rows are fictional and identified in SQL notes/merchant labels. Do not merge them with real statements without clearing the demo rows and validating household ownership. Use least privilege, protect gateway credentials, and review row-level security before publishing a model containing multiple households.
