from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re

from flask import current_app, jsonify


class APIError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


def json_safe(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date,)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    return value


def result(payload, status=200):
    return jsonify(json_safe(payload)), status


def user_id():
    return current_app.config["DEFAULT_USER_ID"]


def required_text(payload, name, maximum, optional=False):
    raw = payload.get(name)
    if optional and raw is None:
        return ""
    value = str(raw or "").strip()
    if not value and not optional:
        raise APIError(f"{name.replace('_', ' ').capitalize()} is required.")
    if len(value) > maximum:
        raise APIError(f"{name.replace('_', ' ').capitalize()} must be {maximum} characters or fewer.")
    return value


def positive_amount(payload, name, allow_zero=False):
    try:
        amount = Decimal(str(payload.get(name, "")))
    except (InvalidOperation, ValueError):
        raise APIError(f"{name.replace('_', ' ').capitalize()} must be a valid amount.")
    if not amount.is_finite() or amount < 0 or (amount == 0 and not allow_zero):
        raise APIError(f"{name.replace('_', ' ').capitalize()} must be {'zero or greater' if allow_zero else 'greater than zero'}.")
    if amount > Decimal("9999999999.99"):
        raise APIError(f"{name.replace('_', ' ').capitalize()} is above the supported maximum.")
    try:
        normalized = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise APIError(f"{name.replace('_', ' ').capitalize()} must be a valid amount to the nearest cent.")
    if normalized == 0 and not allow_zero:
        raise APIError(f"{name.replace('_', ' ').capitalize()} must be at least 0.01.")
    return normalized


def category_id(payload, kind):
    try:
        value = int(payload.get("category_id"))
    except (TypeError, ValueError):
        raise APIError("Choose a valid category.")
    from backend.database.db import query_one

    category = query_one("SELECT id, name FROM categories WHERE id = ? AND kind = ?", (value, kind))
    if not category:
        raise APIError(f"Choose a category for {kind.lower()}.")
    return category


def valid_month(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", value):
        raise APIError("Month must use YYYY-MM format.")
    return value


def valid_date(value, label, optional=False):
    if optional and value in (None, ""):
        return None
    try:
        parsed = date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise APIError(f"{label} must use YYYY-MM-DD format.")
    return parsed.isoformat()
