"""Wallet balances must never drift from transaction history."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

from sqlalchemy import text

from app.core.database import SessionLocal, engine
from app.core.errors import NotFoundError
from app.schemas.transaction import TransactionCreate
from app.services import accounting

DRIFT_SQL = text("""
    SELECT w.id FROM wallets w
    LEFT JOIN LATERAL (
        SELECT COALESCE(SUM(CASE
            WHEN t.type = 'income' AND t.wallet_id = w.id THEN t.amount
            WHEN t.type IN ('expense', 'transfer') AND t.wallet_id = w.id THEN -t.amount
            WHEN t.type = 'transfer' AND t.to_wallet_id = w.id THEN t.amount
        END), 0) AS delta
        FROM transactions t WHERE t.wallet_id = w.id OR t.to_wallet_id = w.id
    ) h ON TRUE
    WHERE w.current_balance <> w.initial_balance + h.delta
""")


def assert_no_drift():
    with engine.connect() as connection:
        assert connection.execute(DRIFT_SQL).all() == []


def transaction_count() -> int:
    with engine.connect() as connection:
        return connection.scalar(text("SELECT COUNT(*) FROM transactions"))


def test_income_expense_and_transfer_move_balances(api):
    cash, bank = api.wallet("Tiền mặt"), api.wallet("Ngân hàng", "bank", "5000000")
    assert api.income(cash, "200000.50").status_code == 201
    assert api.expense(cash, "55000").status_code == 201
    assert api.transfer(bank, cash, "1000000").status_code == 201

    assert api.balance(cash) == Decimal("2145000.50")
    assert api.balance(bank) == Decimal("4000000")
    assert_no_drift()


def test_update_reverses_the_old_effect(api):
    cash, bank = api.wallet("Tiền mặt"), api.wallet("Ngân hàng", "bank", "5000000")
    tx = api.expense(cash, "100000", note="bún bò").json()

    # amount and wallet change together
    response = api.patch(f"/transactions/{tx['id']}", json={"amount": "250000", "wallet_id": bank})
    assert response.status_code == 200, response.text
    assert response.json()["note"] == "bún bò"
    assert (api.balance(cash), api.balance(bank)) == (1_000_000, 4_750_000)

    # expense -> transfer drops the category automatically
    response = api.patch(
        f"/transactions/{tx['id']}", json={"type": "transfer", "to_wallet_id": cash}
    )
    assert response.status_code == 200, response.text
    assert response.json()["category_id"] is None
    assert (api.balance(cash), api.balance(bank)) == (1_250_000, 4_750_000)

    # transfer -> income needs a category
    assert api.patch(f"/transactions/{tx['id']}", json={"type": "income"}).status_code == 422
    assert (api.balance(cash), api.balance(bank)) == (1_250_000, 4_750_000)

    response = api.patch(
        f"/transactions/{tx['id']}",
        json={"type": "income", "category_id": api.categories["Lương"]},
    )
    assert response.status_code == 200, response.text
    assert (api.balance(cash), api.balance(bank)) == (1_000_000, 5_250_000)
    assert_no_drift()


def test_delete_restores_balances(api):
    cash, momo = api.wallet("Tiền mặt"), api.wallet("MoMo", "e_wallet", "0")
    tx = api.transfer(cash, momo, "300000").json()
    assert api.delete(f"/transactions/{tx['id']}").status_code == 204
    assert (api.balance(cash), api.balance(momo)) == (1_000_000, 0)
    assert api.delete(f"/transactions/{tx['id']}").status_code == 404
    assert_no_drift()


def test_database_failure_rolls_everything_back(api):
    full = api.wallet("Đầy", initial="9999999999999.00")
    source = api.wallet("Nguồn", initial="1000000")

    # The credit overflows NUMERIC(15,2) after the row and the debit are already staged.
    assert api.transfer(source, full, "1000000").status_code == 422

    assert transaction_count() == 0
    assert api.balance(source) == 1_000_000
    assert api.balance(full) == Decimal("9999999999999.00")


def test_invalid_shapes_are_rejected(api):
    cash = api.wallet()
    assert api.transfer(cash, cash, "1000").status_code == 422
    assert api.expense(cash, "0").status_code == 422
    assert api.expense(cash, "-5000").status_code == 422
    assert api.expense(cash, "1.001").status_code == 422
    assert api.expense(cash, "1000", category="Lương").status_code == 422
    missing_category = api.post(
        "/transactions", json={"type": "expense", "wallet_id": cash, "amount": "1000"}
    )
    assert missing_category.status_code == 422
    assert transaction_count() == 0
    assert api.balance(cash) == 1_000_000


def test_users_cannot_touch_each_other(api, other):
    mine, theirs = api.wallet(), other.wallet()
    their_tx = other.expense(theirs, "1000").json()

    assert api.expense(theirs, "1000").status_code == 404
    assert api.transfer(mine, theirs, "1000").status_code == 404
    assert api.get(f"/transactions/{their_tx['id']}").status_code == 404
    assert api.patch(f"/transactions/{their_tx['id']}", json={"amount": "1"}).status_code == 404
    assert api.delete(f"/transactions/{their_tx['id']}").status_code == 404
    assert api.patch(f"/wallets/{theirs}", json={"name": "x"}).status_code == 404
    assert api.balance(mine) == 1_000_000
    assert other.balance(theirs) == 999_000


def test_concurrent_writes_lose_no_update(api):
    a, b = api.wallet("A", initial="1000000"), api.wallet("B", initial="1000000")

    def move(index: int):
        # Opposite directions at the same time would deadlock without ordered locking.
        source, target = (a, b) if index % 2 else (b, a)
        data = TransactionCreate(
            type="transfer", wallet_id=source, to_wallet_id=target, amount=Decimal(1000 + index)
        )
        with SessionLocal() as db:
            return accounting.create_transaction(db, api.user_id, data).id

    with ThreadPoolExecutor(max_workers=10) as pool:
        ids = list(pool.map(move, range(40)))

    assert transaction_count() == 40
    assert api.balance(a) + api.balance(b) == 2_000_000
    assert_no_drift()

    def remove(tx_id: int) -> bool:
        with SessionLocal() as db:
            try:
                accounting.delete_transaction(db, api.user_id, tx_id)
                return True
            except NotFoundError:
                return False

    # Every delete is attempted twice at once; each balance reversal must happen only once.
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(remove, [tx_id for tx_id in ids for _ in range(2)]))

    assert sum(results) == 40
    assert (api.balance(a), api.balance(b)) == (1_000_000, 1_000_000)
    assert_no_drift()


def test_wallet_initial_balance_edit_shifts_current(api):
    cash = api.wallet()
    api.expense(cash, "100000")
    response = api.patch(f"/wallets/{cash}", json={"initial_balance": "2000000"})
    assert Decimal(response.json()["current_balance"]) == 1_900_000
    assert api.patch(f"/wallets/{cash}", json={"current_balance": "1"}).status_code == 422
    assert api.patch(f"/wallets/{cash}", json={"name": None}).status_code == 422
    assert_no_drift()


def test_used_wallets_and_categories_cannot_be_deleted(api):
    cash, spare = api.wallet(), api.wallet("Trống")
    own = api.post("/categories", json={"name": "Thú cưng", "type": "expense"}).json()
    api.categories["Thú cưng"] = own["id"]
    api.expense(cash, "1000", category="Thú cưng")

    assert api.delete(f"/wallets/{cash}").status_code == 409
    assert api.delete(f"/categories/{own['id']}").status_code == 409
    assert api.delete(f"/categories/{api.categories['Ăn uống']}").status_code == 404  # system
    assert api.delete(f"/wallets/{spare}").status_code == 204


def test_list_filters_include_incoming_transfers(api):
    cash, bank = api.wallet(), api.wallet("Bank", "bank")
    api.transfer(bank, cash, "1000", transaction_date="2026-05-30")
    api.expense(bank, "2000", transaction_date="2026-06-01", raw_metadata={"source": "csv"})

    page = api.get("/transactions", params={"wallet_id": cash}).json()
    assert page["total"] == 1
    june = api.get("/transactions", params={"date_from": "2026-06-01"}).json()
    assert june["total"] == 1
    assert june["items"][0]["raw_metadata"] == {"source": "csv"}
