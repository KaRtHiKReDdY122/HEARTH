from backend.analytics.finance import (
    category_summary,
    clean_transactions,
    detect_duplicate_transactions,
    month_over_month,
    monthly_summary,
    summarize_finances,
    unusual_spending,
)


def test_summary_uses_valid_rows_and_keeps_legitimate_identical_transactions():
    rows = [
        {"id": 1, "transaction_type": "Income", "amount": "2000", "category": "Salary", "transaction_date": "2026-01-01"},
        {"id": 2, "transaction_type": "Expense", "amount": "250", "category": "Food", "transaction_date": "2026-01-02"},
        {"id": 3, "transaction_type": "Expense", "amount": "250", "category": "Food", "transaction_date": "2026-01-02"},
        {"id": 4, "transaction_type": "Expense", "amount": "-5", "category": "Food", "transaction_date": "2026-01-03"},
        {"id": 5, "transaction_type": "Expense", "amount": "bad", "category": "Food", "transaction_date": "2026-01-03"},
    ]
    summary = summarize_finances(rows)
    assert summary["income"] == 2000
    assert summary["expenses"] == 500
    assert summary["net_savings"] == 1500
    assert summary["transaction_count"] == 3
    assert summary["average_expenses"] == 250
    assert len(clean_transactions(rows)) == 3


def test_duplicate_candidates_are_reported_but_not_silently_removed():
    row = {
        "id": 1,
        "transaction_type": "Expense",
        "amount": 25,
        "category": "Dining",
        "transaction_date": "2026-02-01",
        "person_merchant": "Cafe",
        "payment_method": "Card",
        "notes": "",
    }
    rows = [row, {**row, "id": 2}]
    assert detect_duplicate_transactions(rows)[0]["duplicate_count"] == 2
    assert len(clean_transactions(rows)) == 2


def test_monthly_and_category_analytics_and_month_comparison():
    rows = [
        {"transaction_type": "Income", "amount": 2000, "category": "Salary", "transaction_date": "2026-01-01"},
        {"transaction_type": "Expense", "amount": 200, "category": "Food", "transaction_date": "2026-01-02"},
        {"transaction_type": "Expense", "amount": 300, "category": "Food", "transaction_date": "2026-02-02"},
        {"transaction_type": "Expense", "amount": 100, "category": "Rent", "transaction_date": "2026-02-03"},
    ]
    monthly = monthly_summary(rows)
    assert monthly[1]["net_savings"] == -400
    comparisons = month_over_month(rows)
    assert comparisons[0]["expense_change_percent"] is None
    assert comparisons[1]["expense_change_percent"] == 100
    categories = category_summary(rows)
    assert categories[0]["category"] == "Food"
    assert categories[0]["share_percent"] == 83.33


def test_unusual_category_month_total_is_flagged_for_review():
    rows = [
        {
            "transaction_type": "Expense",
            "amount": amount,
            "category": "Travel",
            "transaction_date": f"2026-{month:02d}-10",
        }
        for month, amount in enumerate([100, 100, 100, 100, 100, 100, 1000], start=1)
    ]
    flags = unusual_spending(rows)
    assert len(flags) == 1
    assert flags[0]["month"] == "2026-07"
    assert flags[0]["amount"] == 1000
