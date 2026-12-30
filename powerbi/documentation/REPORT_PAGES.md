# Four Power BI report pages

Build these as additional pages in the separate HEARTH Power BI report. The Flask app's dashboard and built-in Reports page remain available whether or not a `.pbix` exists.

Use a consistent household/user slicer from `DimUser`, month and year slicers from `DimMonth`, and category slicer from `DimCategory`. Use `DimDate[Date]` only where day-level transaction filtering is needed. All visuals should use model measures, not typed-in financial totals.

## 1. Financial Overview

- **Cards:** Total Income, Total Expenses, Net Cash Flow, Savings Rate, Transaction Count.
- **Monthly visual:** clustered column or line chart with `DimMonth[MonthLabel]`; series for Total Income and Total Expenses.
- **Category visual:** expense totals by `DimCategory[name]` (filter category kind to Expense).
- **Table:** month, income, expenses, net cash flow.
- **Slicers:** household, year, month; optional payment method.
- **Purpose:** immediately compare inflows and outflows for the selected household and period.

## 2. Expense Analysis

- **Cards:** Total Expenses, Average Expenses, Month-on-Month Expense Change %.
- **Bar chart:** Total Expenses by expense category, sorted descending.
- **Trend chart:** Total Expenses by month.
- **Detail table:** transaction date, category, person/merchant, payment method, notes, amount. Hide notes/merchant fields before sharing if they contain private data.
- **Slicers:** household, year, month, category, and optional payment method.
- **Purpose:** reveal category concentration and transaction-level drivers.

## 3. Budget Analysis

- **Cards:** Budget Limit, Budget Actual, Budget Remaining, Budget Utilisation.
- **Clustered bar:** budget limit versus actual expenses by category.
- **Matrix:** category rows, month columns, and limit/actual/remaining/utilisation values.
- **Exception table:** categories with utilisation >= 80%; apply conditional formatting for 80–99% and >=100%.
- **Slicers:** household, year, month, category.
- **Purpose:** compare each category's monthly actuals to the corresponding saved budget. Validate that the selected month is related through `DimMonth` to both budget and transaction facts.

## 4. Savings Analysis

- **Cards:** Goal Target, Goal Saved, Goal Remaining, Goal Completion.
- **Progress visual:** goal name against current and target values; use a bar/gauge visual.
- **Table:** goal, target, saved, remaining, completion, target date.
- **Trend visual:** monthly Net Cash Flow and Savings Rate.
- **Slicers:** household and optional goal name. Show target date in the goal table; do not imply that transaction-month filters change manually entered goal balances.
- **Purpose:** show manually recorded goal progress separately from actual cash flow; goal balances are not inferred from transactions.

## Build and save

1. Follow `CONNECT_MYSQL.md` to import and prepare the MySQL tables.
2. Create the star schema and measures from `DATA_MODEL.md` and `DAX_MEASURES.md`.
3. Add the four pages and visuals above. Set page titles and units, and use accessible colors/contrast.
4. Test single-month and multi-month filtering, category filtering, and household isolation.
5. Cross-check November 2026 with the SQL validation script before publishing.
6. Save as `HEARTH_Household_Finance.pbix`.

This repository contains page specifications, not a rendered or verified report file.
