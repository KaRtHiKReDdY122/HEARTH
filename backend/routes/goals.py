from flask import Blueprint, request

from backend.database.db import execute, query_all, query_one
from backend.routes.common import APIError, positive_amount, required_text, result, user_id, valid_date

bp = Blueprint("goals", __name__, url_prefix="/api/goals")


def goal_values(payload):
    name = required_text(payload, "name", 120)
    target = positive_amount(payload, "target_amount")
    current = positive_amount(payload, "current_amount", allow_zero=True)
    target_date = valid_date(payload.get("target_date"), "Target date", optional=True)
    notes = required_text(payload, "notes", 1000, optional=True)
    return name, target, current, target_date, notes


def goal_by_id(identifier):
    return query_one(
        """SELECT id, name, target_amount, current_amount, target_date, notes,
        ROUND(CASE WHEN current_amount >= target_amount THEN 100
                   ELSE current_amount * 100.0 / target_amount END, 2) AS completion_percent,
        CASE WHEN target_amount > current_amount THEN target_amount - current_amount ELSE 0 END AS remaining
        FROM savings_goals WHERE user_id = ? AND id = ?""",
        (user_id(), identifier),
    )


@bp.get("")
def list_goals():
    rows = query_all(
        """SELECT id, name, target_amount, current_amount, target_date, notes,
        ROUND(CASE WHEN current_amount >= target_amount THEN 100
                   ELSE current_amount * 100.0 / target_amount END, 2) AS completion_percent,
        CASE WHEN target_amount > current_amount THEN target_amount - current_amount ELSE 0 END AS remaining
        FROM savings_goals WHERE user_id = ? ORDER BY target_date IS NULL, target_date, name""",
        (user_id(),),
    )
    return result({"items": rows})


@bp.post("")
def create_goal():
    values = goal_values(request.get_json(silent=True) or {})
    identifier, _ = execute(
        """INSERT INTO savings_goals (user_id, name, target_amount, current_amount, target_date, notes)
        VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id(), *values),
    )
    return result({"item": goal_by_id(identifier)}, 201)


@bp.put("/<int:identifier>")
def update_goal(identifier):
    if not goal_by_id(identifier):
        raise APIError("Savings goal not found.", 404)
    values = goal_values(request.get_json(silent=True) or {})
    execute(
        """UPDATE savings_goals SET name = ?, target_amount = ?, current_amount = ?,
        target_date = ?, notes = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?""",
        (*values, identifier, user_id()),
    )
    return result({"item": goal_by_id(identifier)})


@bp.delete("/<int:identifier>")
def delete_goal(identifier):
    _, count = execute("DELETE FROM savings_goals WHERE id = ? AND user_id = ?", (identifier, user_id()))
    if not count:
        raise APIError("Savings goal not found.", 404)
    return result({"deleted": True})
