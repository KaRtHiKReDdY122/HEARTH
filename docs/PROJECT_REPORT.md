# HEARTH — Project Report

## Project overview

HEARTH (Household Finance Analytics) is a new web application for organizing household income, expenses, category budgets, and savings goals. It presents database-backed summaries and offers an analytics path from the interactive web experience to a separately documented Power BI model. Its sample household and financial records are fictional demonstration data.

## Problem statement

Household spending is distributed across transactions, categories, time periods, and savings plans. Without a consolidated view, it is difficult to see the balance between income and expenses, discover leading spending categories, or notice when a budget is close to its limit. HEARTH provides a single relational record set and clear summaries to support those reviews.

## Objectives

1. Record and maintain categorized household income and expenses.
2. Present dynamically calculated monthly and all-time financial indicators.
3. Track category budgets against actual spending and savings goals against targets.
4. Provide reusable, testable Pandas and NumPy analysis functions.
5. Supply a MySQL model and a documented Power BI reporting approach.
6. Make application behavior testable locally without requiring production database credentials.

## Technologies and responsibilities

| Technology | Use |
|---|---|
| HTML5, CSS3, JavaScript | Responsive dashboard, forms, filters, charts, reports, and Flask API client |
| Python and Flask | JSON API, validation, request handling, and static frontend serving |
| Pandas and NumPy | Cleaning and aggregation of transaction records, monthly comparisons, and spending heuristics |
| MySQL and SQL | Production relational storage, constraints, indexes, seed data, and reporting queries |
| SQLite | Isolated local/test adapter using the same API and a test-specific schema |
| Power BI and DAX | Planned external semantic model and measures, documented separately; no report is claimed as generated |

## Architecture

```text
Browser (frontend/)
        │ HTTP / JSON
        ▼
Flask application (backend/app.py)
   ├── routes/             Validate requests and compose responses
   ├── analytics/          Pandas and NumPy business summaries
   └── database/db.py      Parameterized SQL over MySQL or SQLite
        │
        ├── MySQL 8+       Intended production database
        └── SQLite         Local development / automated tests

Power BI Desktop ── planned MySQL connector ── hearth_finance
```

The frontend is a lightweight single-page workspace with dashboard, transactions, budgets, savings goals, analytics, and reports views. The analytics view defaults to the latest completed month, provides a reporting-month selector plus custom date bounds, and keeps the full monthly trend visible while filtering headline/category figures. Flask routes are grouped by domain. Analytical functions accept record collections and remain callable without an HTTP request context.

## Relational model

- **users**: household owner identity; email is unique.
- **categories**: category name and `Income`/`Expense` kind; a unique pair prevents duplicate labels of the same kind.
- **transactions**: owner, category, type, positive amount, payee/merchant, date, payment method, and notes. A transaction's type/category-kind match is also validated by the API.
- **budgets**: owner, expense category, month, positive limit; unique by owner/category/month.
- **savings_goals**: owner, name, positive target, nonnegative current amount, optional date, and notes.

MySQL DDL is in `sql/schema.sql`. A parallel SQLite-only DDL file enables local tests. Foreign keys scope owned records to users, while indexes support date and category access. Financial amounts are decimal in MySQL; calculations are rounded to two display decimal places.

## Installation and execution

See the root `README.md` for exact setup commands. In brief, create a Python virtual environment, install `requirements.txt`, choose `HEARTH_DATABASE=sqlite` for a no-service local run or configure a new MySQL installation, then run `python -m backend.app`. The web UI is served at `http://127.0.0.1:5000`.

The MySQL walkthrough creates the `hearth_finance` database from this project's own SQL, loads the explicitly labeled demo data, and configures a least-privilege application account. Local configuration is supplied through environment variables; no prior database or credentials are assumed.

## Analytics methodology

Invalid dates, non-finite/non-positive amounts, missing required dimensions, and unknown transaction types are excluded from analytical frames. Missing optional text is normalized to an empty string. Repeated source IDs are collapsed for analysis, while exact business-field duplicates are reported as candidates rather than silently removed (two genuine transactions can look identical).

Income and expense totals are sums of the corresponding transaction type. Net savings is income minus expenses; savings rate is net savings divided by income, with zero used when no income exists. Average expenses use individual expense transactions. Monthly summaries group by calendar month, and category shares divide category spend by all expense spend in the selected rows. Month-over-month percentage compares the month's expenses with the previous month's expenses and is left unset when the prior month is zero. Unusual spending is a transparent review heuristic: category-month totals are flagged only when above the observed category mean plus two standard deviations and when multiple months exist. It is not a forecast or fraud signal.

Dashboard figures are computed from MySQL/SQLite-backed records on request; the interface has no hardcoded financial totals. With an empty database, totals are zero and explanatory empty states are shown.

## Power BI integration plan

The separate Power BI component includes MySQL connection instructions, a star-schema model and relationship specification, Power Query M preparation, DAX measures, four page layouts, refresh guidance, and read-only November reconciliation SQL under `powerbi/`. It consumes the same MySQL facts independently of the Flask Reports page. Desktop authoring and a reachable MySQL instance are prerequisites to create and validate a `.pbix`. Neither was available in the build environment, so this project contains a manual build package, not a completed or verified Power BI connection/report.

## Testing

`pytest` covers SQLite connectivity, API CRUD, filter behavior, positive-amount and category-kind validation, dynamic dashboard calculations, budget actuals/utilization/conflict handling, savings-goal completion, report and analytics endpoints, data cleaning, duplicate candidates, category analysis, monthly summaries, and month-on-month changes. The test database is temporary and independent per test.

SQLite test success does not prove that the MySQL service is installed, that credentials work, or that Power BI can connect. Run MySQL integration and Power BI Desktop checks in the target environment before presenting those integrations as operational.

## Limitations

- This portfolio build uses one configured demo household ID and has no authentication or tenant-selection flow.
- Power BI Desktop is not available in the environment; no `.pbix` file was generated.
- No MySQL service/client was installed in the environment; MySQL deployment must be configured and tested separately.
- No bank aggregation/import, recurring schedules, reconciliation workflow, or currency conversion is included.
- Unusual-spending results are simple statistical prompts and need user interpretation.

## Future improvements

Add authentication and household membership authorization, schema migrations, audited transaction history, bank statement import and reconciliation, recurring items, configurable category management, date-table-backed Power BI reports, CI MySQL integration tests, database backups, and a created/validated `.pbix` artifact.
