# Connect HEARTH MySQL to Power BI Desktop

Power BI is an optional reporting client that reads HEARTH's MySQL database. It is separate from the Flask website. The website and its built-in Reports page do not depend on Power BI.

## Prerequisites

- Windows Power BI Desktop (or a supported Power BI authoring environment).
- A running MySQL 8.0+ server with the HEARTH schema created using `sql/schema.sql`.
- Network access from the Power BI machine to MySQL's host and port.
- A compatible MySQL Connector/NET driver installed on the Power BI machine. For Power BI Service refresh, install/configure the matching driver on the on-premises data gateway machine as well.
- A MySQL reporting account with only `SELECT` on `hearth_finance.*`. Do not reuse the Flask write account.

This project does not contain MySQL credentials. Never commit passwords or embed them in M scripts or the `.pbix`.

## Create the read-only account

Run this as an authorized MySQL administrator and replace the password locally:

```sql
CREATE USER 'hearth_powerbi'@'%' IDENTIFIED BY 'use-a-unique-secret';
GRANT SELECT ON hearth_finance.* TO 'hearth_powerbi'@'%';
```

Restrict the account's host instead of `%` whenever your network setup permits it. Use TLS and a firewall allowlist for remote MySQL connections.

## Connect in Power BI Desktop

1. Start the new MySQL database using the project instructions in the root [`README.md`](../../README.md), if it has not already been set up.
2. Install the MySQL Connector/NET version supported by your Power BI Desktop release, then restart Desktop.
3. In Power BI Desktop choose **Home → Get data → More → Database → MySQL database**.
4. Enter the server as `hostname:3306` (or your configured host/port) and database as `hearth_finance`.
5. Select **Import** for the first report. It is recommended for this model and supports Power Query preparation and DAX calculations. Do not choose DirectQuery unless you separately test every query and visual against the deployed connector/version.
6. Enter the dedicated reporting username and password when prompted. Select the appropriate privacy level for the source.
7. In Navigator, select `users`, `categories`, `transactions`, `budgets`, and `savings_goals`, then choose **Transform Data**.
8. Apply the steps in [`../assets/PowerQuery_M.md`](../assets/PowerQuery_M.md) to set types and add month-start keys. Rename the Power Query outputs to the model names shown in [`DATA_MODEL.md`](DATA_MODEL.md).
9. Apply changes. In Model view, create the relationships documented in `DATA_MODEL.md`; verify the month and date dimensions filter the intended facts.
10. Create a dedicated measures table and add the DAX from [`DAX_MEASURES.md`](DAX_MEASURES.md). Set the monetary measures' model format to INR currency and percentage measures to Percentage.
11. Build the pages in [`REPORT_PAGES.md`](REPORT_PAGES.md). Save the result locally as `HEARTH_Household_Finance.pbix` (keep this binary out of the source repo unless you deliberately want to distribute it).
12. Run the November check in [`../assets/validate_november_2026.sql`](../assets/validate_november_2026.sql) against the same MySQL database, and compare its actual rows with the Power BI cards and the HEARTH `/api/reports/monthly?month=2026-11` response.

The amount format follows the configured household currency. The November target figures supplied for this project are INR. Confirm the database's actual records before treating those targets as verified.

## Publish only when ready

Publishing a `.pbix` to Power BI Service is optional. Before publishing, verify user-level access, row-level security if multiple households share the database, gateway configuration, refresh credentials, and data privacy. A Power BI connection is not an authentication mechanism for the HEARTH web application.

No Power BI Desktop, MySQL service, or live Power BI connection was available in the authoring environment. The connection and report steps above are documented but have not been executed or verified here.
