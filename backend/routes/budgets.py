from flask import Blueprint, request

from backend.database.db import execute, query_all, query_one
from backend.routes.common import APIError, category_id, positive_amount, result, user_id, valid_month

bp = Blueprint("budgets", __name__, url_prefix="/api/budgets")

SELECT_BUDGETS = """
SELECT b.id, b.category_id, c.name AS category, b.budget_month, b.limit_amount,
       COALESCE(SUM(t.amount), 0) AS actual_spend,
       b.limit_amount - COALESCE(SUM(t.amount), 0) AS remaining,
       CASE WHEN b.limit_amount = 0 THEN 0
            ELSE ROUND(COALESCE(SUM(t.amount), 0) * 100.0 / b.limit_amount, 2) END AS utilization_percent
FROM budgets b JOIN categories c ON c.id = b.category_id
LEFT JOIN transactions t ON t.user_id = b.user_id AND t.category_id = b.category_id
  AND t.transaction_type = 'Expense'
  AND SUBSTR(t.transaction_date, 1, 7) = b.budget_month
"""


def budget_values(payload):
    try:
        category = category_id(payload, "Expense")
    except APIError as exc:
        raise exc
    month = valid_month(payload.get("budget_month"))
    amount = positive_amount(payload, "limit_amount")
    return category, month, amount


def budget_by_id(identifier):
    return query_one(
        f"{SELECT_BUDGETS} WHERE b.user_id = ? AND b.id = ? GROUP BY b.id, c.name",
        (user_id(), identifier),
    )


@bp.get("")
def list_budgets():
    month = request.args.get("month")
    conditions = ["b.user_id = ?"]
    params = [user_id()]
    if month:
        conditions.append("b.budget_month = ?")
        params.append(valid_month(month))
    rows = query_all(
        f"{SELECT_BUDGETS} WHERE {' AND '.join(conditions)} GROUP BY b.id, c.name ORDER BY b.budget_month DESC, c.name",
        params,
    )
    return result({"items": rows})


@bp.post("")
def create_budget():
    payload = request.get_json(silent=True) or {}
    category, month, amount = budget_values(payload)
    identifier, _ = execute(
        "INSERT INTO budgets (user_id, category_id, budget_month, limit_amount) VALUES (?, ?, ?, ?)",
        (user_id(), category["id"], month, amount),
    )
    return result({"item": budget_by_id(identifier)}, 201)


@bp.put("/<int:identifier>")
def update_budget(identifier):
    if not budget_by_id(identifier):
        raise APIError("Budget not found.", 404)
    category, month, amount = budget_values(request.get_json(silent=True) or {})
    execute(
        "UPDATE budgets SET category_id = ?, budget_month = ?, limit_amount = ? WHERE id = ? AND user_id = ?",
        (category["id"], month, amount, identifier, user_id()),
    )
    return result({"item": budget_by_id(identifier)})


@bp.delete("/<int:identifier>")
def delete_budget(identifier):
    _, count = execute("DELETE FROM budgets WHERE id = ? AND user_id = ?", (identifier, user_id()))
    if not count:
        raise APIError("Budget not found.", 404)
    return result({"deleted": True})
