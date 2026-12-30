from backend.app import create_app
from datetime import date


def transaction_payload(client, **overrides):
    category = next(
        item for item in client.get("/api/categories").get_json()["items"]
        if item["name"] == "Dining"
    )
    return {
        "transaction_type": "Expense",
        "amount": "75.25",
        "category_id": category["id"],
        "transaction_date": "2026-12-22",
        "person_merchant": "Demo cafe",
        "payment_method": "Card",
        "notes": "Fictional test entry",
        **overrides,
    }


def test_database_health_and_transaction_crud_and_filters(client):
    assert client.get("/api/health").get_json() == {
        "status": "ok", "database": "sqlite", "currency": "INR",
    }
    created = client.post("/api/transactions", json=transaction_payload(client))
    assert created.status_code == 201
    item = created.get_json()["item"]
    assert item["person_merchant"] == "Demo cafe"

    filtered = client.get("/api/transactions?month=2026-12&category=Dining&q=Demo")
    assert any(row["id"] == item["id"] for row in filtered.get_json()["items"])
    paged = client.get("/api/transactions?limit=2&page=2&sort=amount&order=asc")
    assert paged.get_json()["page"] == 2
    assert len(paged.get_json()["items"]) == 2

    updated = client.put(
        f"/api/transactions/{item['id']}",
        json=transaction_payload(client, amount="90.00", person_merchant="Updated cafe"),
    )
    assert updated.get_json()["item"]["amount"] == 90
    assert updated.get_json()["item"]["person_merchant"] == "Updated cafe"

    assert client.delete(f"/api/transactions/{item['id']}").status_code == 200
    assert client.get(f"/api/transactions/{item['id']}").status_code == 404


def test_invalid_amount_date_and_category_kind_are_rejected(client):
    bad_amount = client.post("/api/transactions", json=transaction_payload(client, amount="-1"))
    assert bad_amount.status_code == 400
    bad_date = client.post("/api/transactions", json=transaction_payload(client, transaction_date="not-a-date"))
    assert bad_date.status_code == 400
    income_category = next(
        item for item in client.get("/api/categories").get_json()["items"]
        if item["kind"] == "Income"
    )
    wrong_category = client.post(
        "/api/transactions",
        json=transaction_payload(client, category_id=income_category["id"]),
    )
    assert wrong_category.status_code == 400


def test_dashboard_metrics_update_from_stored_records(client):
    before = client.get("/api/dashboard?month=2026-12").get_json()["metrics"]["expenses"]
    created = client.post("/api/transactions", json=transaction_payload(client))
    assert created.status_code == 201
    after = client.get("/api/dashboard?month=2026-12").get_json()["metrics"]["expenses"]
    assert round(after - before, 2) == 75.25


def test_budget_calculation_and_duplicate_conflict(client):
    groceries = next(
        item for item in client.get("/api/categories").get_json()["items"]
        if item["name"] == "Groceries"
    )
    payload = {"category_id": groceries["id"], "budget_month": "2026-12", "limit_amount": "500"}
    existing = next(
        item for item in client.get("/api/budgets?month=2026-12").get_json()["items"]
        if item["category"] == "Groceries"
    )
    updated = client.put(f"/api/budgets/{existing['id']}", json=payload)
    assert updated.status_code == 200
    budget = updated.get_json()["item"]
    assert budget["actual_spend"] == 590
    assert budget["remaining"] == -90
    assert budget["utilization_percent"] == 118
    assert client.post("/api/budgets", json=payload).status_code == 409
    assert client.delete(f"/api/budgets/{budget['id']}").status_code == 200


def test_savings_goal_progress_crud(client):
    created = client.post(
        "/api/goals",
        json={
            "name": "Demo reserve",
            "target_amount": "1000",
            "current_amount": "250",
            "target_date": "2027-01-01",
            "notes": "Test goal",
        },
    )
    assert created.status_code == 201
    goal = created.get_json()["item"]
    assert goal["completion_percent"] == 25
    assert goal["remaining"] == 750

    updated = client.put(
        f"/api/goals/{goal['id']}",
        json={"name": "Demo reserve", "target_amount": "1000", "current_amount": "1200", "target_date": None, "notes": ""},
    )
    assert updated.get_json()["item"]["completion_percent"] == 100
    assert updated.get_json()["item"]["remaining"] == 0
    assert client.delete(f"/api/goals/{goal['id']}").status_code == 200


def test_monthly_report_and_analytics_endpoint(client):
    report = client.get("/api/reports/monthly?month=2026-12")
    assert report.status_code == 200
    assert report.get_json()["transactions"]
    analytics = client.get("/api/analytics?start_date=2026-12-01&end_date=2026-12-31")
    assert analytics.status_code == 200
    assert analytics.get_json()["metrics"]["transaction_count"] > 0
    assert "possible_duplicates" in analytics.get_json()


def test_analytics_date_range_excludes_other_month_from_kpis_but_keeps_full_trend(client):
    december_category = next(
        item for item in client.get("/api/categories").get_json()["items"]
        if item["name"] == "Dining" and item["kind"] == "Expense"
    )
    created = client.post(
        "/api/transactions",
        json=transaction_payload(
            client,
            category_id=december_category["id"],
            amount="2500.00",
            transaction_date="2026-12-16",
            person_merchant="Fictional December purchase",
            notes="Fictional month-filter test",
        ),
    )
    assert created.status_code == 201

    november = client.get(
        "/api/analytics?start_date=2026-11-01&end_date=2026-11-30"
    ).get_json()
    december = client.get(
        "/api/analytics?start_date=2026-12-01&end_date=2026-12-31"
    ).get_json()
    assert november["metrics"]["expenses"] == 4710
    assert december["metrics"]["expenses"] == 7260
    assert [row["month"] for row in november["monthly"]] == ["2026-09", "2026-10", "2026-11", "2026-12"]


def test_default_dashboard_and_monthly_report_use_latest_completed_month(client):
    current_month = date.today().strftime("%Y-%m")
    history = client.get("/api/dashboard").get_json()["monthly_performance"]
    completed = [row["month"] for row in history if row["month"] < current_month]
    expected = max(completed) if completed else max(row["month"] for row in history)

    dashboard = client.get("/api/dashboard").get_json()
    report = client.get("/api/reports/monthly").get_json()
    assert dashboard["month"] == expected
    assert report["month"] == expected


def test_reopening_sqlite_database_does_not_duplicate_demo_records(tmp_path):
    settings = {
        "TESTING": True,
        "DATABASE_DRIVER": "sqlite",
        "SQLITE_PATH": str(tmp_path / "reopen.sqlite3"),
        "DEFAULT_USER_ID": 1,
        "CURRENCY_CODE": "INR",
    }
    first_client = create_app(settings).test_client()
    before = first_client.get("/api/transactions?limit=200").get_json()["total"]
    second_client = create_app(settings).test_client()
    after = second_client.get("/api/transactions?limit=200").get_json()["total"]
    assert after == before
