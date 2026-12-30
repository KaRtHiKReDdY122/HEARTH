# HEARTH Power BI DAX measures

Create a blank measures table in Power BI (for example **Home → Enter data**, name it `Measures`) and add these measures. Names match the model in [`DATA_MODEL.md`](DATA_MODEL.md); field names preserve the MySQL column names.

## Date tables

Create `DimDate` as a calculated table. It spans the source transaction history and goal target dates, with a safe fallback for an empty source:

```DAX
DimDate =
VAR TransactionDates =
    SELECTCOLUMNS ( FactTransactions, "D", FactTransactions[transaction_date] )
VAR GoalDates =
    SELECTCOLUMNS (
        FILTER ( FactSavingsGoals, NOT ISBLANK ( FactSavingsGoals[target_date] ) ),
        "D", FactSavingsGoals[target_date]
    )
VAR BudgetDates =
    SELECTCOLUMNS ( FactBudgets, "D", FactBudgets[BudgetMonthStart] )
VAR AllDates = UNION ( TransactionDates, GoalDates, BudgetDates )
VAR FirstSourceDate = MINX ( AllDates, [D] )
VAR LastSourceDate = MAXX ( AllDates, [D] )
VAR StartDate = DATE ( YEAR ( COALESCE ( FirstSourceDate, TODAY () ) ), 1, 1 )
VAR EndDate = DATE ( YEAR ( COALESCE ( LastSourceDate, TODAY () ) ), 12, 31 )
RETURN
    ADDCOLUMNS (
        CALENDAR ( StartDate, EndDate ),
        "Year", YEAR ( [Date] ),
        "MonthNumber", MONTH ( [Date] ),
        "MonthName", FORMAT ( [Date], "MMMM" ),
        "YearMonth", FORMAT ( [Date], "YYYY-MM" )
    )
```

Then create `DimMonth`:

```DAX
DimMonth =
    DISTINCT (
        SELECTCOLUMNS (
            DimDate,
            "MonthStart", DATE ( YEAR ( DimDate[Date] ), MONTH ( DimDate[Date] ), 1 ),
            "Year", YEAR ( DimDate[Date] ),
            "MonthNumber", MONTH ( DimDate[Date] ),
            "MonthLabel", FORMAT ( DimDate[Date], "MMM YYYY" )
        )
    )
```

Mark `DimDate` as a date table. Sort `DimDate[MonthName]` by `DimDate[MonthNumber]`, and `DimMonth[MonthLabel]` by `DimMonth[MonthStart]`. Configure relationships exactly as listed in `DATA_MODEL.md`.

## Household measures

```DAX
Total Income :=
CALCULATE (
    SUM ( FactTransactions[amount] ),
    KEEPFILTERS ( FactTransactions[transaction_type] = "Income" )
)

Total Expenses :=
CALCULATE (
    SUM ( FactTransactions[amount] ),
    KEEPFILTERS ( FactTransactions[transaction_type] = "Expense" )
)

Net Cash Flow :=
[Total Income] - [Total Expenses]

Savings Rate :=
DIVIDE ( [Net Cash Flow], [Total Income] )

Average Expenses :=
CALCULATE (
    AVERAGE ( FactTransactions[amount] ),
    KEEPFILTERS ( FactTransactions[transaction_type] = "Expense" )
)

Transaction Count :=
COUNTROWS ( FactTransactions )
```

Savings rate is net cash flow divided by income; a negative result means outflows exceed inflows. `Average Expenses` is the average expense **transaction**, not the average month.

## Budget measures

These measures rely on `DimCategory` and `DimMonth` filtering both facts, as defined in the model guide. Do not relate the budget fact directly to the transaction fact.

```DAX
Budget Limit :=
SUM ( FactBudgets[limit_amount] )

Budget Actual :=
CALCULATE (
    [Total Expenses],
    KEEPFILTERS ( DimCategory[kind] = "Expense" )
)

Budget Remaining :=
[Budget Limit] - [Budget Actual]

Budget Utilisation :=
DIVIDE ( [Budget Actual], [Budget Limit] )
```

Utilisation may exceed 100%; remaining becomes negative when a limit is exceeded. In a budget table visual, use `DimCategory[name]`, `DimMonth[MonthLabel]`, and the four budget measures. Because the facts are at different grains, test that the visual context includes category and month.

## Savings-goal measures

```DAX
Goal Target :=
SUM ( FactSavingsGoals[target_amount] )

Goal Saved :=
SUM ( FactSavingsGoals[current_amount] )

Goal Remaining :=
SUMX (
    FactSavingsGoals,
    MAX ( 0, FactSavingsGoals[target_amount] - FactSavingsGoals[current_amount] )
)

Goal Completion :=
DIVIDE ( [Goal Saved], [Goal Target] )
```

Goal amounts are user-entered progress, not transaction-derived balances. Do not add goals to household cash flow or interpret their sum as a bank balance.

## Month-over-month expense measures

`DimMonth` is a continuous month-grain dimension. Use one month per row/category in a chart or table; the prior-month measure returns blank when the visual has no single month in context.

```DAX
Prior Month Expenses :=
VAR CurrentMonth = SELECTEDVALUE ( DimMonth[MonthStart] )
RETURN
    IF (
        NOT ISBLANK ( CurrentMonth ),
        CALCULATE (
            [Total Expenses],
            REMOVEFILTERS ( DimMonth ),
            REMOVEFILTERS ( DimDate ),
            DimMonth[MonthStart] = EDATE ( CurrentMonth, -1 )
        )
    )

Month-on-Month Expense Change :=
VAR Prior = [Prior Month Expenses]
RETURN
    IF ( NOT ISBLANK ( Prior ), [Total Expenses] - Prior )

Month-on-Month Expense Change % :=
DIVIDE ( [Month-on-Month Expense Change], [Prior Month Expenses] )
```

## Formatting and cross-check

- Format monetary measures as INR currency with two decimals, using the model's locale/currency settings. Preserve numeric types; do not wrap measures in `FORMAT`.
- Format `Savings Rate`, `Budget Utilisation`, `Goal Completion`, and `Month-on-Month Expense Change %` as percentages.
- Use month/year slicers from `DimMonth` and category slicers from `DimCategory`.
- For November 2026, compare `Total Income`, `Total Expenses`, and `Net Cash Flow` with the November SQL check. Do not hardcode expected amounts in measures.
- [`../assets/validate_november_2026.sql`](../assets/validate_november_2026.sql) queries actual MySQL rows and reports differences from the supplied targets.

**Unverified:** These measures have not been loaded or executed in Power BI Desktop in this Linux environment.
