from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.core.config import SERVER_DIR
from app.core.database import engine
from tests.conftest import TODAY

DEFAULTS = {
    "Ăn uống", "Đi lại", "Hóa đơn & Tiện ích", "Mua sắm", "Chi phí khác", "Lương", "Thu nhập khác",
}


def test_a_new_account_starts_with_the_few_defaults(api):
    assert set(api.categories) == DEFAULTS


def test_migration_keeps_used_categories_as_the_users_own(api, other):
    config = Config(str(SERVER_DIR / "alembic.ini"))
    command.downgrade(config, "cf4e49b3abe5")  # brings the old system categories back
    try:
        old = {c["name"]: c["id"] for c in api.get("/categories").json()}
        wallet = api.wallet(initial="1000000")
        api.categories = old
        assert api.expense(wallet, "40000", "Cà phê & Trà sữa").status_code == 201
        budget = {"category_id": old["Giải trí"], "amount_limit": "500000",
                  "month": TODAY.month, "year": TODAY.year}
        assert api.post("/budgets", json=budget).status_code == 201
        bill = {"name": "Thuê phòng", "amount": "100000", "due_day": 5, "wallet_id": wallet,
                "category_id": old["Nhà ở"]}
        assert api.post("/recurring-bills", json=bill).status_code == 201
    finally:
        command.upgrade(config, "head")

    mine = {c["name"]: c for c in api.get("/categories").json()}
    assert set(mine) == DEFAULTS | {"Cà phê & Trà sữa", "Giải trí", "Nhà ở"}
    assert not mine["Cà phê & Trà sữa"]["is_system"]
    assert mine["Cà phê & Trà sữa"]["color"] == "#92400E"
    # Someone who never used them just sees the defaults.
    assert {c["name"] for c in other.get("/categories").json()} == DEFAULTS

    with engine.connect() as connection:
        for table, name in [("transactions", "Cà phê & Trà sữa"), ("budgets", "Giải trí"),
                            ("recurring_bills", "Nhà ở")]:
            assert connection.scalar(text(f"SELECT category_id FROM {table}")) == mine[name]["id"]
    assert api.balance(wallet) == 960_000
