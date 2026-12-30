# HEARTH Power BI reporting component

Power BI is a separate business-intelligence consumer of the HEARTH MySQL database. It complements the Flask application's dashboard and built-in monthly Reports page; it does not replace them. The web app continues to run independently.

Start with:

1. [`documentation/CONNECT_MYSQL.md`](documentation/CONNECT_MYSQL.md) — prerequisites and MySQL Desktop connection.
2. [`assets/PowerQuery_M.md`](assets/PowerQuery_M.md) — query preparation for the existing MySQL tables.
3. [`documentation/DATA_MODEL.md`](documentation/DATA_MODEL.md) — star-schema dimensions and relationships.
4. [`documentation/DAX_MEASURES.md`](documentation/DAX_MEASURES.md) — reusable measures.
5. [`documentation/REPORT_PAGES.md`](documentation/REPORT_PAGES.md) — the four report-page layouts.
6. [`documentation/REFRESH_AND_VALIDATION.md`](documentation/REFRESH_AND_VALIDATION.md) — refresh, permissions, and November reconciliation.
7. [`assets/validate_november_2026.sql`](assets/validate_november_2026.sql) — read-only comparison of actual MySQL rows with the user-provided November targets.

**Artifact status:** This repository contains the build guide, query preparation, schema/model design, report specification, DAX, and validation SQL. It does not contain a `.pbix`: Power BI Desktop is unavailable in this Linux environment, and no live Power BI/MySQL connection could be tested. Follow the setup guide in Power BI Desktop to create and validate the report file. Report binaries are ignored by Git because they may embed household financial data.
