"""Tests run against a real PostgreSQL database named <POSTGRES_DB>_test.

Start it first: `docker compose up -d` in server/.
"""

import os
from datetime import date
from decimal import Decimal

import pytest

from app.core.config import Settings

TEST_DB = f"{Settings().postgres_db.removesuffix('_test')}_test"
os.environ["POSTGRES_DB"] = TEST_DB  # must happen before the app builds its engine

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from app.core import clock  # noqa: E402
from app.core.config import SERVER_DIR, get_settings  # noqa: E402
from app.core.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from scripts.seed import seed_categories  # noqa: E402

TODAY = date(2026, 6, 11)  # June has 30 days, so 20 remain (today included)


@pytest.fixture(scope="session", autouse=True)
def database():
    get_settings.cache_clear()
    assert engine.url.database == TEST_DB and TEST_DB.endswith("_test")
    admin = create_engine(engine.url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": TEST_DB}
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    admin.dispose()

    config = Config(str(SERVER_DIR / "alembic.ini"))
    command.upgrade(config, "head")
    command.downgrade(config, "base")  # proves the downgrade path works too
    command.upgrade(config, "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables(database):
    with engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE users, wallets, categories, transactions, budgets, recurring_bills"
                " RESTART IDENTITY CASCADE"
            )
        )
    with SessionLocal() as db, db.begin():
        seed_categories(db)


@pytest.fixture(autouse=True)
def frozen_today(monkeypatch):
    monkeypatch.setattr(clock, "today", lambda: TODAY)


class Api:
    """A logged-in user talking to the real HTTP API."""

    def __init__(self, client: TestClient, email: str):
        self.client = client
        password = "mat-khau-test-123"
        response = client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": "Người Test"},
        )
        assert response.status_code == 201, response.text
        self.user_id = response.json()["id"]
        login = client.post("/api/v1/auth/login", data={"username": email, "password": password})
        assert login.status_code == 200, login.text
        self.headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        categories = self.get("/categories").json()
        self.categories = {c["name"]: c["id"] for c in categories}

    def request(self, method: str, path: str, **kwargs):
        return self.client.request(method, f"/api/v1{path}", headers=self.headers, **kwargs)

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path, **kwargs):
        return self.request("POST", path, **kwargs)

    def patch(self, path, **kwargs):
        return self.request("PATCH", path, **kwargs)

    def delete(self, path, **kwargs):
        return self.request("DELETE", path, **kwargs)

    def wallet(self, name="Ví", type="cash", initial="1000000") -> int:
        response = self.post(
            "/wallets", json={"name": name, "type": type, "initial_balance": initial}
        )
        assert response.status_code == 201, response.text
        return response.json()["id"]

    def balance(self, wallet_id: int) -> Decimal:
        wallets = {w["id"]: w for w in self.get("/wallets").json()}
        return Decimal(wallets[wallet_id]["current_balance"])

    def category(self, name: str, type="expense") -> int:
        response = self.post("/categories", json={"name": name, "type": type})
        assert response.status_code == 201, response.text
        self.categories[name] = response.json()["id"]
        return self.categories[name]

    def expense(self, wallet_id: int, amount, category="Ăn uống", **extra):
        return self.post(
            "/transactions",
            json={
                "type": "expense",
                "wallet_id": wallet_id,
                "category_id": self.categories[category],
                "amount": str(amount),
                **extra,
            },
        )

    def income(self, wallet_id: int, amount, **extra):
        return self.post(
            "/transactions",
            json={
                "type": "income",
                "wallet_id": wallet_id,
                "category_id": self.categories["Lương"],
                "amount": str(amount),
                **extra,
            },
        )

    def transfer(self, source: int, target: int, amount, **extra):
        return self.post(
            "/transactions",
            json={
                "type": "transfer",
                "wallet_id": source,
                "to_wallet_id": target,
                "amount": str(amount),
                **extra,
            },
        )


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def api(client):
    return Api(client, "an@example.com")


@pytest.fixture
def other(client):
    return Api(client, "binh@example.com")
