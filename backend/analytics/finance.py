from __future__ import annotations

import numpy as np
import pandas as pd


TRANSACTION_COLUMNS = (
    "id",
    "transaction_type",
    "amount",
    "category",
    "person_merchant",
    "transaction_date",
    "payment_method",
    "notes",
)


def detect_duplicate_transactions(records) -> list[dict]:
    """Find exact duplicate source rows without deleting legitimate repeats."""
    frame = pd.DataFrame(records)
    if frame.empty:
        return []
    comparison = [
        column
        for column in TRANSACTION_COLUMNS
        if column in frame.columns and column != "id"
    ]
    if not comparison:
        return []
    duplicates = frame.loc[frame.duplicated(subset=comparison, keep=False)]
    grouped = duplicates.groupby(comparison, dropna=False).size().reset_index(name="duplicate_count")
    return [
        {
            "transaction_date": str(row.get("transaction_date", "")),
            "category": str(row.get("category", "")),
            "amount": float(row.get("amount", 0)),
            "duplicate_count": int(row["duplicate_count"]),
        }
        for row in grouped.to_dict("records")
    ]


def clean_transactions(records) -> pd.DataFrame:
    """Normalize database records, reject invalid amounts, and remove duplicates.

    Missing optional labels are represented consistently; records without a
    usable date, type, category, or positive amount are excluded from analysis.
    """
    frame = pd.DataFrame(records)
    if frame.empty:
        return pd.DataFrame(columns=TRANSACTION_COLUMNS)
    for column in TRANSACTION_COLUMNS:
        if column not in frame.columns:
            frame[column] = pd.NA
    frame = frame.loc[:, list(TRANSACTION_COLUMNS)].copy()
    frame["amount"] = pd.to_numeric(frame["amount"], errors="coerce")
    frame["transaction_date"] = pd.to_datetime(
        frame["transaction_date"], errors="coerce"
    )
    frame["transaction_type"] = frame["transaction_type"].astype("string").str.title()
    frame["category"] = frame["category"].astype("string").str.strip()
    frame = frame.dropna(
        subset=["transaction_type", "amount", "category", "transaction_date"]
    )
    frame = frame[
        frame["transaction_type"].isin(["Income", "Expense"])
        & frame["category"].ne("")
        & np.isfinite(frame["amount"])
        & frame["amount"].gt(0)
    ]
    if "id" in frame and frame["id"].notna().any():
        frame = frame.drop_duplicates(subset=["id"], keep="first")
    for column in ("person_merchant", "payment_method", "notes"):
        frame[column] = frame[column].fillna("").astype(str)
    return frame.reset_index(drop=True)


def summarize_finances(records) -> dict:
    """Calculate headline KPIs from cleaned transaction rows."""
    frame = clean_transactions(records)
    income = frame.loc[frame["transaction_type"] == "Income", "amount"].sum()
    expenses = frame.loc[frame["transaction_type"] == "Expense", "amount"].sum()
    expense_rows = frame[frame["transaction_type"] == "Expense"]
    category_totals = expense_rows.groupby("category")["amount"].sum().sort_values(
        ascending=False
    )
    return {
        "income": round(float(income), 2),
        "expenses": round(float(expenses), 2),
        "net_savings": round(float(income - expenses), 2),
        "savings_rate": round(float((income - expenses) / income * 100), 2)
        if income
        else 0.0,
        "transaction_count": int(len(frame)),
        "average_expenses": round(float(expense_rows["amount"].mean()), 2)
        if not expense_rows.empty
        else 0.0,
        "highest_spending_category": str(category_totals.index[0])
        if not category_totals.empty
        else None,
    }


def monthly_summary(records) -> list[dict]:
    """Aggregate income, expenses, and savings by calendar month."""
    frame = clean_transactions(records)
    if frame.empty:
        return []
    frame["month"] = frame["transaction_date"].dt.to_period("M").astype(str)
    pivot = frame.pivot_table(
        index="month",
        columns="transaction_type",
        values="amount",
        aggfunc="sum",
        fill_value=0,
    )
    for column in ("Income", "Expense"):
        if column not in pivot:
            pivot[column] = 0.0
    pivot["net_savings"] = pivot["Income"] - pivot["Expense"]
    pivot = pivot.sort_index()
    return [
        {
            "month": month,
            "income": round(float(row["Income"]), 2),
            "expenses": round(float(row["Expense"]), 2),
            "net_savings": round(float(row["net_savings"]), 2),
        }
        for month, row in pivot.iterrows()
    ]


def category_summary(records) -> list[dict]:
    """Rank spending categories and report their share of all expenses."""
    frame = clean_transactions(records)
    expenses = frame[frame["transaction_type"] == "Expense"]
    totals = expenses.groupby("category")["amount"].sum().sort_values(ascending=False)
    overall = float(totals.sum())
    return [
        {
            "category": str(category),
            "amount": round(float(amount), 2),
            "share_percent": round(float(amount / overall * 100), 2)
            if overall
            else 0.0,
        }
        for category, amount in totals.items()
    ]


def month_over_month(records) -> list[dict]:
    """Compare monthly spending with the previous month using NumPy-safe math."""
    rows = monthly_summary(records)
    previous_expenses = None
    for row in rows:
        row["expense_change_percent"] = (
            round(float(np.divide(row["expenses"] - previous_expenses, previous_expenses) * 100), 2)
            if previous_expenses
            else None
        )
        previous_expenses = row["expenses"]
    return rows


def unusual_spending(records) -> list[dict]:
    """Flag category-month expenses above that category's mean plus two stddevs."""
    frame = clean_transactions(records)
    expenses = frame[frame["transaction_type"] == "Expense"].copy()
    if expenses.empty:
        return []
    expenses["month"] = expenses["transaction_date"].dt.to_period("M").astype(str)
    grouped = expenses.groupby(["category", "month"])["amount"].sum().reset_index()
    stats = grouped.groupby("category")["amount"].agg(["mean", "std"])
    flags = []
    for row in grouped.itertuples(index=False):
        baseline = stats.loc[row.category]
        threshold = baseline["mean"] + 2 * (baseline["std"] if pd.notna(baseline["std"]) else 0)
        if row.amount > threshold and grouped[grouped["category"] == row.category].shape[0] > 1:
            flags.append(
                {
                    "category": row.category,
                    "month": row.month,
                    "amount": round(float(row.amount), 2),
                    "baseline_threshold": round(float(threshold), 2),
                }
            )
    return flags
