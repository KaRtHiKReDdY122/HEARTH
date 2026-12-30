from flask import Blueprint, request

from backend.database.db import execute, query_all, query_one
from backend.routes.common import (
    APIError,
    category_id,
    required_text,
    result,
    user_id,
    valid_date,
    valid_month,
)

bp = Blueprint("transactions", __name__, url_prefix="/api/transactions")

TRANSACTION_SELECT = """
SELECT t.id, t.category_id, t.transaction_type, t.amount, c.name AS category,
       t.person_merchant, t.transaction_date, t.payment_method, t.notes
FROM transactions t
JOIN categories c ON c.id = t.category_id
"""
SORT_COLUMNS = {
    "date": "t.transaction_date",
    "amount": "t.amount",
    "category": "c.name",
    "type": "t.transaction_type",
    "merchant": "t.person_merchant",
}


def transaction_payload(payload):
    kind = payload.get("transaction_type")
    if kind not in ("Income", "Expense"):
        raise APIError("Transaction type must be Income or Expense.")
    category = category_id(payload, kind)
    from backend.routes.common import positive_amount

    amount = positive_amount(payload, "amount")
    day = valid_date(payload.get("transaction_date"), "Date")
    method = required_text(payload, "payment_method", 40)
    merchant = required_text(payload, "person_merchant", 160, optional=True)
    notes = required_text(payload, "notes", 1000, optional=True)
    return kind, category, amount, day, merchant, method, notes


@bp.get("")
def list_transactions():
    user = user_id()
    conditions = ["t.user_id = ?"]
    params = [user]
    if request.args.get("type"):
        if request.args["type"] not in ("Income", "Expense"):
            raise APIError("Type filter must be Income or Expense.")
        conditions.append("t.transaction_type = ?")
        params.append(request.args["type"])
    if request.args.get("category"):
        conditions.append("c.name = ?")
        params.append(request.args["category"])
    if request.args.get("start_date"):
        conditions.append("t.transaction_date >= ?")
        params.append(valid_date(request.args["start_date"], "Start date"))
    if request.args.get("end_date"):
        conditions.append("t.transaction_date <= ?")
        params.append(valid_date(request.args["end_date"], "End date"))
    if request.args.get("month"):
        month = valid_month(request.args["month"])
        conditions.append("SUBSTR(t.transaction_date, 1, 7) = ?")
        params.append(month)
    if request.args.get("year"):
        year = request.args["year"]
        if len(year) != 4 or not year.isdigit():
            raise APIError("Year filter must contain four digits.")
        conditions.append("SUBSTR(t.transaction_date, 1, 4) = ?")
        params.append(year)
    if request.args.get("q"):
        conditions.append("(t.person_merchant LIKE ? OR t.notes LIKE ? OR c.name LIKE ?)")
        search = f"%{request.args['q'][:100]}%"
        params.extend([search, search, search])
    where = " AND ".join(conditions)
    try:
        page = max(1, int(request.args.get("page", "1")))
        limit = min(200, max(1, int(request.args.get("limit", "100"))))
    except ValueError:
        raise APIError("Page and limit must be whole numbers.")
    sort = SORT_COLUMNS.get(request.args.get("sort", "date"))
    if not sort:
        raise APIError("Unsupported sort field.")
    direction = request.args.get("order", "desc").lower()
    if direction not in ("asc", "desc"):
        raise APIError("Sort order must be asc or desc.")
    total = query_one(
        f"SELECT COUNT(*) AS total FROM transactions t JOIN categories c ON c.id = t.category_id WHERE {where}",
        params,
    )["total"]
    rows = query_all(
        f"{TRANSACTION_SELECT} WHERE {where} ORDER BY {sort} {direction.upper()}, t.id DESC LIMIT ? OFFSET ?",
        (*params, limit, (page - 1) * limit),
    )
    return result({"items": rows, "total": total, "page": page, "limit": limit})


@bp.post("")
def create_transaction():
    payload = request.get_json(silent=True) or {}
    kind, category, amount, day, merchant, method, notes = transaction_payload(payload)
    new_id, _ = execute(
        """INSERT INTO transactions
        (user_id, category_id, transaction_type, amount, person_merchant, transaction_date, payment_method, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id(), category["id"], kind, amount, merchant, day, method, notes),
    )
    return result({"item": get_transaction(new_id)}, 201)


def get_transaction(identifier):
    return query_one(
        f"{TRANSACTION_SELECT} WHERE t.user_id = ? AND t.id = ?",
        (user_id(), identifier),
    )


@bp.get("/<int:identifier>")
def read_transaction(identifier):
    item = get_transaction(identifier)
    if not item:
        raise APIError("Transaction not found.", 404)
    return result({"item": item})


@bp.put("/<int:identifier>")
def update_transaction(identifier):
    if not get_transaction(identifier):
        raise APIError("Transaction not found.", 404)
    payload = request.get_json(silent=True) or {}
    kind, category, amount, day, merchant, method, notes = transaction_payload(payload)
    execute(
        """UPDATE transactions SET category_id = ?, transaction_type = ?, amount = ?,
        person_merchant = ?, transaction_date = ?, payment_method = ?, notes = ?,
        updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?""",
        (category["id"], kind, amount, merchant, day, method, notes, identifier, user_id()),
    )
    return result({"item": get_transaction(identifier)})


@bp.delete("/<int:identifier>")
def delete_transaction(identifier):
    _, count = execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        (identifier, user_id()),
    )
    if not count:
        raise APIError("Transaction not found.", 404)
    return result({"deleted": True})
