# HEARTH — Household Finance Analytics

HEARTH is a fresh Flask, HTML, CSS, and JavaScript household finance application. It stores records in MySQL in production, uses Pandas and NumPy for analytics, and includes a separate SQLite mode for local evaluation and automated tests. The included household data is fictional demonstration data.

## What is included

- Transaction create, read, update, and delete, with text search, date/month/year/category/type filters, selectable sorting, and pagination.
- Month-level dashboard KPIs, spending categories, monthly income/expense history, budget alerts, and a short spending insight.
- Category-and-month budgets with live utilization, remaining amounts, and over-budget indicators.
- Savings goals with target dates, progress, and remaining-to-save calculations.
- Date-filtered category analysis, whole-history month-over-month expense trends, exact duplicate candidates, and high-spending flags. The analytics page defaults to the latest completed month and offers a month selector so a partial current month does not silently inflate its headline figures.
- Monthly reports and a downloadable CSV of the selected month's recorded transactions.
- MySQL schema and demo seed scripts; Power BI model, setup, and DAX documentation.

## Project layout

```text
hearth/
├── backend/
│   ├── analytics/finance.py       # Reusable Pandas/NumPy calculations
│   ├── database/db.py             # MySQL/SQLite connection and SQL helpers
│   ├── routes/                    # Transactions, budgets, goals, analytics APIs
│   ├── app.py                     # Flask factory, static UI, health endpoint
│   └── config.py
├── frontend/
│   ├── index.html                 # Dashboard and application views
│   ├── css/styles.css
│   └── js/app.js                  # Fetch API client and interactive views
├── sql/
│   ├── schema.sql                 # MySQL database and tables
│   ├── sample_data.sql            # Fictional MySQL demo household
│   ├── queries.sql                # Parameterized reporting examples
│   └── *.sqlite.sql               # Local/test schema and demo data
├── powerbi/documentation/
│   ├── CONNECT_MYSQL.md
│   ├── DATA_MODEL.md
│   ├── DAX_MEASURES.md
│   ├── REPORT_PAGES.md
│   └── REFRESH_AND_VALIDATION.md
├── powerbi/assets/
│   ├── PowerQuery_M.md
│   └── validate_november_2026.sql
├── tests/
├── docs/PROJECT_REPORT.md
├── .env.example
└── requirements.txt
```

## Requirements and local run

Python 3.10+ and pip are required. MySQL 8.0+ is used for the production database. To run locally without a MySQL service, SQLite is supported as a development/test database; it creates a fresh database and seeds only the fictional demo records.

```bash
cd /root/hearth
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export HEARTH_DATABASE=sqlite
export HEARTH_SQLITE_PATH="$PWD/instance/hearth-local.sqlite3"
export HEARTH_CURRENCY=INR
python -m backend.app
```

Open `http://127.0.0.1:5000`. The first SQLite start creates `instance/hearth.sqlite3` and seeds the sample household. To use a different local currency, set `HEARTH_CURRENCY` to a valid three-letter ISO 4217 currency code.

### Connect a new MySQL database

1. Install and start MySQL 8.0+; create the schema and tables from the project root:

   ```bash
   mysql -u root -p < sql/schema.sql
   ```

2. Create a dedicated application account. Use a unique password in your local secret store; do not commit it:

   ```sql
   CREATE USER 'hearth_app'@'localhost' IDENTIFIED BY 'replace-with-a-local-secret';
   GRANT SELECT, INSERT, UPDATE, DELETE ON hearth_finance.* TO 'hearth_app'@'localhost';
   ```

3. Load the explicitly fictional demo household once:

   ```bash
   mysql -u root -p < sql/sample_data.sql
   ```

4. Configure the process environment and start the application:

   ```bash
   export HEARTH_DATABASE=mysql
   export MYSQL_HOST=127.0.0.1
   export MYSQL_PORT=3306
   export MYSQL_DATABASE=hearth_finance
   export MYSQL_USER=hearth_app
   export MYSQL_PASSWORD='your-local-secret'
   export HEARTH_DEFAULT_USER_ID=1
   export HEARTH_CURRENCY=INR
   python -m backend.app
   ```

`.env.example` lists supported setting names, but this project deliberately does not read `.env` files automatically. Export local environment variables or configure them through your deployment platform. Production deployments should configure secrets outside the source tree.

## Database design

`users` owns records. `categories` labels `Income` or `Expense`. `transactions` belongs to a user and category, requires a positive `DECIMAL(12,2)` amount and date, and indexes household/date and household/category access. `budgets` has one positive monthly category limit per household, category, and `YYYY-MM` period. `savings_goals` stores a positive target, nonnegative current savings, optional target date, and notes. Foreign keys, unique keys, and checks enforce core relationships and amount constraints. API validation additionally ensures a transaction's category has the same kind as its transaction and a budget uses an expense category. All application SQL uses bound parameters; sort columns are selected from a fixed allowlist.

The app's current configuration selects one `HEARTH_DEFAULT_USER_ID`; the API does not include sign-in or household selection. The included UI is a single-household portfolio/demo implementation, not a multi-user deployment. Do not expose it to untrusted users before adding authentication, authorization, CSRF protections for cookie-based auth, and per-household identity enforcement.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Verify database connectivity and report configured currency |
| GET | `/api/categories` | List income and expense categories |
| GET, POST | `/api/transactions` | List/search/filter/sort/page or create transactions |
| GET, PUT, DELETE | `/api/transactions/<id>` | Read, edit, or delete one household transaction |
| GET, POST | `/api/budgets` | List budgets (optional `?month=YYYY-MM`) or create one |
| PUT, DELETE | `/api/budgets/<id>` | Edit or delete a budget |
| GET, POST | `/api/goals` | List or create savings goals |
| PUT, DELETE | `/api/goals/<id>` | Edit or delete a savings goal |
| GET | `/api/dashboard?month=YYYY-MM` | Dashboard metrics, monthly trend, categories, budget alerts |
| GET | `/api/analytics?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` | Date-filtered analytical summaries |
| GET | `/api/reports/monthly?month=YYYY-MM` | Monthly totals, category breakdown, and transaction rows |

Transaction list filters include `q`, `type`, `category`, `start_date`, `end_date`, `month`, `year`, `sort`, `order`, `page`, and `limit`. Analytics headline metrics, categories, unusual-spend flags, and duplicate candidates honor the selected date range; its month-over-month table intentionally keeps the full recorded history for context. Error responses use JSON with an `error` message. Positive amounts are required for new transactions, budgets, and goals; a goal's saved amount may be zero.

## Analytics

`backend/analytics/finance.py` keeps analytical calculations reusable and separate from HTTP routes:

- `clean_transactions` converts dates and amounts, drops invalid rows, handles missing optional labels, and removes repeated source IDs only; it does not collapse legitimate repeated purchases.
- `detect_duplicate_transactions` surfaces exact matching transaction candidates for review without deleting them.
- `summarize_finances`, `monthly_summary`, and `category_summary` calculate income, outflow, net savings, savings rate, average expense, monthly totals, and category shares.
- `month_over_month` compares each expense total with the prior month's value. Percent change is omitted when the prior month has no spend.
- `unusual_spending` flags category/month totals above the category's observed mean by more than two standard deviations. This is a review heuristic, not a fraud detector or a forecast.

All dashboard and report metrics are derived from stored rows. Demo records are clearly identified in their notes and merchant names; they are fictional and must not be interpreted as real household transactions.

## Power BI

Power BI is a separate MySQL reporting component; the Flask dashboard and built-in Reports page remain independent. The build package is documented in [`powerbi/README.md`](powerbi/README.md), including the MySQL connection, model/relationships, DAX, four report pages, Power Query, refresh, and November reconciliation SQL. A `.pbix` report is not included: Power BI Desktop and a configured MySQL server were not available here, so no live connection or report has been created or verified.

## Testing

Run the API, database-adapter, analytics, validation, budget, and savings-goal tests with:

```bash
HEARTH_DATABASE=sqlite python -m pytest -q
```

Tests create an isolated SQLite database under pytest's temporary directory and seed fictional data. A successful SQLite health check validates the local adapter; it does not certify MySQL server connectivity or the MySQL schema against a running server.

## Limitations and future work

- No login, role management, multi-household account isolation, or account recovery.
- No bank import, recurring transaction automation, currency conversion, or live exchange rates.
- MySQL behavior and the Power BI Desktop connection need verification in an environment with MySQL 8.0+ and Power BI installed.
- The built-in demonstration data and sample budgets are fictional and intended only for evaluation.
- Add authentication and migrations, MySQL integration tests, backup/restore procedures, audit history, and a generated `.pbix` report before a production rollout.
