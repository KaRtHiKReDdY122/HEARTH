# Power Query M: load and prepare HEARTH tables

Use these as separate blank queries in Power BI Desktop (**Transform Data → New Source → Blank query → Advanced Editor**). Update only the server/port locally. Do not paste credentials into M; let the connector credential prompt store them securely.

The database must already exist and contain the tables from `sql/schema.sql`. Use **Import** mode unless a separately tested DirectQuery deployment is required.

## Shared connection note

Each query below uses the same server/database. Power Query may prompt for credentials the first time. Select the read-only MySQL reporting account. The selected navigator key is the MySQL database schema and table.

## DimUser

```powerquery
let
    Server = "localhost:3306",
    Database = "hearth_finance",
    Source = MySQL.Database(Server, Database, [ReturnSingleDatabase = true]),
    RawTable = Source{[Schema = Database, Item = "users"]}[Data],
    Types = Table.TransformColumnTypes(
        RawTable,
        {{"id", Int64.Type}, {"name", type text}, {"email", type text}, {"created_at", type datetime}}
    )
in
    Types
```

## DimCategory

```powerquery
let
    Server = "localhost:3306",
    Database = "hearth_finance",
    Source = MySQL.Database(Server, Database, [ReturnSingleDatabase = true]),
    RawTable = Source{[Schema = Database, Item = "categories"]}[Data],
    Types = Table.TransformColumnTypes(
        RawTable,
        {{"id", Int64.Type}, {"name", type text}, {"kind", type text}}
    )
in
    Types
```

## FactTransactions

```powerquery
let
    Server = "localhost:3306",
    Database = "hearth_finance",
    Source = MySQL.Database(Server, Database, [ReturnSingleDatabase = true]),
    RawTable = Source{[Schema = Database, Item = "transactions"]}[Data],
    Types = Table.TransformColumnTypes(
        RawTable,
        {
            {"id", Int64.Type}, {"user_id", Int64.Type}, {"category_id", Int64.Type},
            {"transaction_type", type text}, {"amount", Currency.Type},
            {"person_merchant", type text}, {"transaction_date", type date},
            {"payment_method", type text}, {"notes", type text}
        }
    ),
    AddTransactionMonthStart = Table.AddColumn(
        Types,
        "TransactionMonthStart",
        each Date.StartOfMonth([transaction_date]),
        type date
    )
in
    AddTransactionMonthStart
```

## FactBudgets

```powerquery
let
    Server = "localhost:3306",
    Database = "hearth_finance",
    Source = MySQL.Database(Server, Database, [ReturnSingleDatabase = true]),
    RawTable = Source{[Schema = Database, Item = "budgets"]}[Data],
    Types = Table.TransformColumnTypes(
        RawTable,
        {
            {"id", Int64.Type}, {"user_id", Int64.Type}, {"category_id", Int64.Type},
            {"budget_month", type text}, {"limit_amount", Currency.Type}
        }
    ),
    AddBudgetMonthStart = Table.AddColumn(
        Types,
        "BudgetMonthStart",
        each Date.FromText(Text.Trim([budget_month]) & "-01"),
        type date
    )
in
    AddBudgetMonthStart
```

## FactSavingsGoals

```powerquery
let
    Server = "localhost:3306",
    Database = "hearth_finance",
    Source = MySQL.Database(Server, Database, [ReturnSingleDatabase = true]),
    RawTable = Source{[Schema = Database, Item = "savings_goals"]}[Data],
    Types = Table.TransformColumnTypes(
        RawTable,
        {
            {"id", Int64.Type}, {"user_id", Int64.Type}, {"name", type text},
            {"target_amount", Currency.Type}, {"current_amount", Currency.Type},
            {"target_date", type date}, {"notes", type text}
        }
    )
in
    Types
```

Rename each query to the model name in `documentation/DATA_MODEL.md`. Disable load for any connection/staging queries you create. Create `DimDate`/`DimMonth` and relationships using the DAX and relationship instructions in the documentation. Do not add data-cleaning steps that silently discard financial rows; surface rejected or malformed source rows for investigation.
