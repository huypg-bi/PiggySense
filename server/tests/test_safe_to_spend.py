"""Safe-to-spend, mascot mood, budgets and recurring bills. Today is frozen at 11/06/2026."""

from decimal import Decimal

import pytest

from app.schemas.budget import BudgetState, BudgetStatus
from app.services.budgets import budget_state
from app.services.safe_to_spend import calculate_safe_to_spend, determine_mood


def make_budget(spent: str, limit: str = "100") -> BudgetStatus:
    spent_, limit_ = Decimal(spent), Decimal(limit)
    return BudgetStatus(
        id=1, category_id=1, category_name="Ăn uống", category_icon="utensils",
        category_color="#000000", month=6, year=2026, amount_limit=limit_, spent=spent_,
        remaining=limit_ - spent_, percent_used=spent_ * 100 / limit_,
        state=budget_state(spent_, limit_),
    )


@pytest.mark.parametrize(
    ("spent", "state"),
    [
        ("79.99", BudgetState.OK),
        ("80", BudgetState.WARNING),
        ("100", BudgetState.WARNING),
        ("100.01", BudgetState.EXCEEDED),
    ],
)
def test_budget_state_boundaries(spent, state):
    assert budget_state(Decimal(spent), Decimal("100")) == state


@pytest.mark.parametrize(
    ("safe", "baseline", "spent", "mood"),
    [
        ("100", "100", "10", "happy"),
        ("30", "100", "10", "happy"),  # exactly 30% is not "below 30%"
        ("29.99", "100", "10", "worried"),
        ("100", "100", "80", "worried"),
        ("100", "100", "101", "crying"),
        ("0", "100", "10", "crying"),
        ("-5", "0", "10", "crying"),
        ("1", "0", "10", "happy"),  # no income history: the ratio rule is skipped
        ("10", "100", "101", "crying"),  # the worst state wins
    ],
)
def test_mood_rules(safe, baseline, spent, mood):
    result, reasons = determine_mood(Decimal(safe), Decimal(baseline), [make_budget(spent)])
    assert result == mood
    assert reasons


def test_formula_rounds_down_to_cents():
    assert calculate_safe_to_spend(Decimal(100), Decimal(0), Decimal(0), 3) == Decimal("33.33")
    assert calculate_safe_to_spend(Decimal(0), Decimal(100), Decimal(0), 3) == Decimal("-33.34")


def summary(api) -> dict:
    response = api.get("/dashboard/summary")
    assert response.status_code == 200, response.text
    return response.json()


def add_bill(api, wallet, amount="1000000", due_day=15, **extra) -> int:
    response = api.post(
        "/recurring-bills",
        json={
            "wallet_id": wallet,
            "category_id": api.categories["Hóa đơn & Tiện ích"],
            "name": "Tiền nhà",
            "amount": amount,
            "due_day": due_day,
            **extra,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_summary_applies_the_formula(api):
    cash = api.wallet(initial="10000000")
    api.wallet("Thẻ", "credit", "-3000000")  # debt is not liquid money
    add_bill(api, cash, "2000000")
    add_bill(api, cash, "999000", is_active=False)
    assert api.patch("/auth/me", json={"monthly_savings_target": "3000000"}).status_code == 200

    data = summary(api)
    assert Decimal(data["total_liquid_balance"]) == 10_000_000
    assert Decimal(data["total_balance"]) == 7_000_000
    assert Decimal(data["unpaid_recurring_bills_total"]) == 2_000_000
    assert data["remaining_days_in_month"] == 20
    assert Decimal(data["safe_to_spend_today"]) == 250_000  # (10M - 2M - 3M) / 20
    assert data["mascot_mood"] == "happy"


def test_paying_a_bill_removes_it_from_unpaid_once(api):
    cash = api.wallet(initial="10000000")
    bill = add_bill(api, cash, "2000000", due_day=31)
    assert summary(api)["unpaid_recurring_bills"][0]["due_date"] == "2026-06-30"
    before = Decimal(summary(api)["safe_to_spend_today"])

    paid = api.post(f"/recurring-bills/{bill}/pay")
    assert paid.status_code == 201, paid.text
    assert api.post(f"/recurring-bills/{bill}/pay").status_code == 409

    data = summary(api)
    assert data["unpaid_recurring_bills"] == []
    assert Decimal(data["safe_to_spend_today"]) == before  # the money was already reserved
    assert api.balance(cash) == 8_000_000

    # Deleting the payment makes the bill due again.
    assert api.delete(f"/transactions/{paid.json()['id']}").status_code == 204
    assert len(summary(api)["unpaid_recurring_bills"]) == 1

    # Deleting a bill keeps its history.
    paid = api.post(f"/recurring-bills/{bill}/pay").json()
    assert api.delete(f"/recurring-bills/{bill}").status_code == 204
    assert api.get(f"/transactions/{paid['id']}").json()["recurring_bill_id"] is None


def test_last_months_payment_does_not_cover_this_month(api):
    cash = api.wallet()
    bill = add_bill(api, cash, "1000")
    api.post(f"/recurring-bills/{bill}/pay", json={"transaction_date": "2026-05-15"})
    assert len(summary(api)["unpaid_recurring_bills"]) == 1


def test_budgets_drive_the_mood(api):
    cash = api.wallet(initial="50000000")
    created = api.post(
        "/budgets",
        json={
            "category_id": api.categories["Ăn uống"],
            "amount_limit": "1000000",
            "month": 6,
            "year": 2026,
        },
    )
    assert created.status_code == 201, created.text

    api.expense(cash, "790000")
    api.expense(cash, "5000000", transaction_date="2026-05-31")  # other month: ignored
    assert summary(api)["mascot_mood"] == "happy"

    api.expense(cash, "10000")
    data = summary(api)
    assert data["mascot_mood"] == "worried"
    assert data["budgets"][0]["percent_used"] == "80.00"

    api.expense(cash, "200001")
    assert summary(api)["mascot_mood"] == "crying"


def test_budget_validation(api):
    body = {"category_id": api.categories["Ăn uống"], "amount_limit": "1", "month": 6, "year": 2026}
    first = api.post("/budgets", json=body)
    assert first.status_code == 201
    assert api.post("/budgets", json=body).status_code == 409
    assert api.post("/budgets", json={**body, "category_id": api.categories["Lương"]}).status_code == 422
    assert api.post("/budgets", json={**body, "month": 13}).status_code == 422
    updated = api.patch(f"/budgets/{first.json()['id']}", json={"amount_limit": "500"})
    assert Decimal(updated.json()["amount_limit"]) == 500
    assert api.delete(f"/budgets/{first.json()['id']}").status_code == 204


def test_low_safe_to_spend_against_baseline_worries_the_pig(api):
    cash = api.wallet(initial="0")
    api.income(cash, "30000000", transaction_date="2026-05-01")
    api.expense(cash, "29900000", transaction_date="2026-05-20")

    data = summary(api)
    assert Decimal(data["daily_baseline"]) == 1_000_000  # 30M / 30 days
    assert Decimal(data["safe_to_spend_today"]) == 5_000  # 100k / 20 days
    assert data["mascot_mood"] == "worried"


def test_empty_account_cries_and_transfers_are_not_income(api):
    a, b = api.wallet("A", initial="0"), api.wallet("B", initial="0")
    assert summary(api)["mascot_mood"] == "crying"
    api.transfer(a, b, "500000")
    data = summary(api)
    assert Decimal(data["month_income"]) == 0
    assert Decimal(data["month_expense"]) == 0


def test_auth_is_required_and_checked(client, api):
    assert client.get("/api/v1/dashboard/summary").status_code == 401
    bad = {"Authorization": "Bearer not-a-token"}
    assert client.get("/api/v1/wallets", headers=bad).status_code == 401
    wrong = client.post("/api/v1/auth/login", data={"username": "an@example.com", "password": "sai"})
    assert wrong.status_code == 401
    again = client.post(
        "/api/v1/auth/register",
        json={"email": "AN@example.com", "password": "mat-khau-khac", "full_name": "Trùng"},
    )
    assert again.status_code == 409
    assert "hashed_password" not in api.get("/auth/me").json()
