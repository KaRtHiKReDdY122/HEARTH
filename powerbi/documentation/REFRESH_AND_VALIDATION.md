# Power BI refresh and November validation

## Refresh

### Power BI Desktop

- For **Import** mode, use **Home → Refresh** after MySQL source records change.
- Ensure that the database/user/schema/port are still correct and that the read-only reporting account can read all selected tables.
- Re-run the November reconciliation SQL when validating a data refresh.
- Save the `.pbix` after reviewing refresh errors and report totals.

### Power BI Service (optional)

1. Publish the completed `.pbix` only to an authorized workspace.
2. If MySQL is on-premises or otherwise unreachable from the Power BI Service, install and configure an on-premises data gateway on a machine that can reach MySQL.
3. Install the matching MySQL connector/driver on that gateway host.
4. Map the published semantic model's MySQL data source and store credentials in Power BI Service's data source settings.
5. Set refresh schedule and notifications. Use an account with read-only database access.
6. Test one scheduled/manual refresh and inspect the refresh history before claiming production refresh works.

If Power BI Service can reach a supported cloud MySQL endpoint directly, follow the current provider's supported cloud connectivity process instead. Connector, gateway, licensing, and refresh limits depend on the target Power BI deployment and are not configured in this repository.

## November 2026 source check

The November 2026 validation targets were supplied in the project request. Run [`../assets/validate_november_2026.sql`](../assets/validate_november_2026.sql) directly against the same `hearth_finance` MySQL database that Power BI imports. Enter the expected values locally in the SQL session; the repository intentionally does not store household financial totals. The query reports actual totals, row counts, and deltas. A zero delta is a successful data reconciliation. A nonzero delta means investigate source rows, date boundaries, selected `user_id`, and transaction types; do not alter DAX or add balancing sample rows to force a match.

The application metrics and Power BI measures use the same definitions: income and expense are sums of positive transaction `amount` values by `transaction_type`; Net Cash Flow = income - expenses; period filtering is inclusive. Select exactly `2026-11-01` through `2026-11-30` in day-level date filters, or `November 2026` in the month dimension. Do not compare a November-only figure with a July–December aggregate.

## Known reconciliation differences and evidence limits

- The HEARTH analytics screenshot used a July-to-December date range, while the supplied payment summary describes November. The wider range also included a separate December purchase. Select November in both systems before comparing month-level figures; keep later-month transactions in their own period.
- The local SQLite preview's headline totals matched the supplied November targets, but its Groceries category did not match the provided category summary. This difference has not been reconciled against MySQL source rows.
- The explicitly listed outgoing categories do not sum to the stated outgoing headline. No source transactions were supplied to identify the missing category/rows. The difference is **not** inserted as a fabricated category or transaction.
- The screenshots describe 132 November transactions, but the local preview did not contain those underlying rows, and no live MySQL instance was available for this authoring session. Do not assume the MySQL database agrees until the validation SQL has been run against it.

## Verification status

The SQL, DAX, model, and page plan are prepared for manual Power BI Desktop authoring. They have not been executed in Power BI Desktop or against a running MySQL service here. No `.pbix`, connector test, Service publication, or scheduled refresh has been created or verified. The Flask built-in reports remain independent and usable without Power BI.
