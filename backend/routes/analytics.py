from flask import Blueprint, request
from datetime import date

from backend.analytics.finance import (
    category_summary,
    detect_duplicate_transactions,
    month_over_month,
    monthly_summary,
    summarize_finances,
    unusual_spending,
)
from backend.database.db import query_all
from backend.routes.common import APIError, result, user_id, valid_date, valid_month

bp = Blueprint("analytics", __name__, url_prefix="/api")


def all_transactions():
    return query_all(
        """SELECT t.id, t.transaction_type, t.amount, c.name AS category,
        t.person_merchant, t.transaction_date, t.payment_method, t.notes
        FROM transactions t JOIN categories c ON c.id = t.category_id
        WHERE t.user_id = ? ORDER BY t.transaction_date, t.id""",
        (user_id(),),
    )


def month_records(rows, month):
    return [row for row in rows if str(row["transaction_date"])[:7] == month]


def latest_completed_month(rows):
    months = sorted({str(row["transaction_date"])[:7] for row in rows})
    current_month = date.today().strftime("%Y-%m")
    completed = [month for month in months if month < current_month]
    return completed[-1] if completed else (months[-1] if months else None)


@bp.get("/categories")
def categories():
    rows = query_all("SELECT id, name, kind FROM categories ORDER BY kind, name")
    return result({"items": rows})


@bp.get("/dashboard")
def dashboard():
    rows = all_transactions()
    month = valid_month(request.args["month"]) if request.args.get("month") else latest_completed_month(rows)
    if not month:
        from datetime import date

        month = date.today().strftime("%Y-%m")
    current = month_records(rows, month)
    budgets = query_all(
        """SELECT b.id, c.name AS category, b.limit_amount,
        COALESCE(SUM(t.amount), 0) AS actual_spend,
        b.limit_amount - COALESCE(SUM(t.amount), 0) AS remaining,
        ROUND(COALESCE(SUM(t.amount), 0) * 100.0 / b.limit_amount, 2) AS utilization_percent
        FROM budgets b JOIN categories c ON c.id = b.category_id
        LEFT JOIN transactions t ON t.user_id = b.user_id AND t.category_id = b.category_id
          AND t.transaction_type = 'Expense' AND SUBSTR(t.transaction_date, 1, 7) = b.budget_month
        WHERE b.user_id = ? AND b.budget_month = ?
        GROUP BY b.id, c.name ORDER BY utilization_percent DESC, c.name""",
        (user_id(), month),
    )
    return result(
        {
            "month": month,
            "metrics": summarize_finances(current),
            "all_time": summarize_finances(rows),
            "monthly_performance": monthly_summary(rows),
            "category_spending": category_summary(current),
            "budgets": budgets,
            "budget_alerts": [
                budget
                for budget in budgets
                if float(budget["utilization_percent"]) >= 80
            ],
        }
    )


@bp.get("/analytics")
def analytics():
    all_rows = all_transactions()
    rows = all_rows
    start = valid_date(request.args["start_date"], "Start date") if request.args.get("start_date") else None
    end = valid_date(request.args["end_date"], "End date") if request.args.get("end_date") else None
    if start and end and start > end:
        raise APIError("Start date must be on or before end date.")
    if start:
        rows = [row for row in rows if str(row["transaction_date"]) >= start]
    if end:
        rows = [row for row in rows if str(row["transaction_date"]) <= end]
    return result(
        {
            "metrics": summarize_finances(rows),
            "monthly": monthly_summary(all_rows),
            "month_over_month": month_over_month(all_rows),
            "categories": category_summary(rows),
            "unusual_spending": unusual_spending(rows),
            "possible_duplicates": detect_duplicate_transactions(rows),
        }
    )


@bp.get("/reports/monthly")
def monthly_report():
    rows = all_transactions()
    month = valid_month(request.args["month"]) if request.args.get("month") else latest_completed_month(rows)
    if not month:
        from datetime import date

        month = date.today().strftime("%Y-%m")
    filtered = month_records(rows, month)
    return result(
        {
            "month": month,
            "metrics": summarize_finances(filtered),
            "categories": category_summary(filtered),
            "transactions": filtered,
        }
    )
