"""Seed default Vietnamese categories and a demo account.

    python -m scripts.seed           # idempotent: adds only what is missing
    python -m scripts.seed --reset   # recreate the demo account (other users untouched)

All demo transactions go through the accounting service, inside one database
transaction, so wallet balances are consistent with history by construction.
"""

import argparse
import random
import sys
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models import Category, User
from app.models.enums import CategoryType, TransactionType, WalletType
from app.schemas.auth import RegisterRequest
from app.schemas.budget import BudgetCreate
from app.schemas.recurring_bill import RecurringBillCreate
from app.schemas.transaction import TransactionCreate
from app.schemas.wallet import WalletCreate
from app.services.accounting import add_transaction
from app.services.auth import add_user
from app.services.budgets import add_budget
from app.services.recurring_bills import add_bill
from app.services.wallets import add_wallet

EXPENSE, INCOME = CategoryType.EXPENSE, CategoryType.INCOME

# (name, type, lucide icon, color). Deliberately few: users add the rest themselves.
DEFAULT_CATEGORIES = [
    ("Ăn uống", EXPENSE, "utensils", "#F97316"),
    ("Đi lại", EXPENSE, "bus", "#3B82F6"),
    ("Hóa đơn & Tiện ích", EXPENSE, "receipt", "#EAB308"),
    ("Mua sắm", EXPENSE, "shopping-bag", "#EC4899"),
    ("Chi phí khác", EXPENSE, "ellipsis", "#6B7280"),
    ("Lương", INCOME, "banknote", "#16A34A"),
    ("Thu nhập khác", INCOME, "circle-plus", "#64748B"),
]

# Personal categories of the demo account only.
DEMO_CATEGORIES = [
    ("Cà phê & Trà sữa", EXPENSE, "coffee", "#92400E"),
    ("Đi chợ & Siêu thị", EXPENSE, "shopping-cart", "#22C55E"),
    ("Phí giao hàng", EXPENSE, "truck", "#0EA5E9"),
    ("Nhà ở", EXPENSE, "home", "#8B5CF6"),
    ("Đăng ký dịch vụ", EXPENSE, "repeat", "#6366F1"),
    ("Giải trí", EXPENSE, "gamepad-2", "#14B8A6"),
    ("Sức khỏe", EXPENSE, "heart-pulse", "#EF4444"),
    ("Làm thêm", INCOME, "briefcase", "#0284C7"),
]

CASH, BANK, MOMO, CREDIT = "Tiền mặt", "Vietcombank", "MoMo", "Thẻ tín dụng"

DEMO_WALLETS = [
    (CASH, WalletType.CASH, 2_000_000, "banknote", "#16A34A"),
    (BANK, WalletType.BANK, 15_000_000, "landmark", "#15803D"),
    (MOMO, WalletType.E_WALLET, 1_000_000, "smartphone", "#A50064"),
    (CREDIT, WalletType.CREDIT, 0, "credit-card", "#1D4ED8"),
]

# (name, amount, due day, wallet, category)
DEMO_BILLS = [
    ("Spotify Premium", 59_000, 2, MOMO, "Đăng ký dịch vụ"),
    ("Tiền thuê phòng", 4_000_000, 5, BANK, "Nhà ở"),
    ("Điện nước", 600_000, 10, BANK, "Hóa đơn & Tiện ích"),
    ("Netflix", 260_000, 12, BANK, "Đăng ký dịch vụ"),
    ("Internet FPT", 220_000, 15, MOMO, "Hóa đơn & Tiện ích"),
    ("Phòng gym", 500_000, 20, BANK, "Sức khỏe"),
]

DEMO_BUDGETS = [
    ("Ăn uống", 4_000_000),
    ("Cà phê & Trà sữa", 1_000_000),
    ("Đi lại", 800_000),
    ("Mua sắm", 2_000_000),
    ("Giải trí", 1_000_000),
]

HISTORY_MONTHS = 3


def seed_categories(db: Session) -> dict[str, int]:
    """Caller holds the transaction. Returns system category ids by name."""
    existing = {
        (c.name, c.type): c for c in db.scalars(select(Category).where(Category.user_id.is_(None)))
    }
    for name, type_, icon, color in DEFAULT_CATEGORIES:
        if (name, type_) not in existing:
            category = Category(user_id=None, name=name, type=type_, icon=icon, color=color)
            db.add(category)
            existing[(name, type_)] = category
    db.flush()
    return {name: category.id for (name, _), category in existing.items()}


class DemoBuilder:
    def __init__(self, db: Session, user_id: int, categories: dict[str, int], today: date):
        self.db = db
        self.user_id = user_id
        self.categories = categories
        self.today = today
        self.rng = random.Random(42)
        self.wallets = {
            name: add_wallet(
                db,
                user_id,
                WalletCreate(
                    name=name, type=type_, initial_balance=initial, icon=icon, color=color
                ),
            ).id
            for name, type_, initial, icon, color in DEMO_WALLETS
        }
        self.bills = {
            name: add_bill(
                db,
                user_id,
                RecurringBillCreate(
                    name=name,
                    amount=amount,
                    due_day=due_day,
                    wallet_id=self.wallets[wallet],
                    category_id=categories[category],
                ),
            )
            for name, amount, due_day, wallet, category in DEMO_BILLS
        }

    def add(self, day: date, amount: int, wallet: str, note: str, category: str, **extra):
        if day > self.today:
            return
        type_ = extra.pop("type", TransactionType.EXPENSE)
        add_transaction(
            self.db,
            self.user_id,
            TransactionCreate(
                wallet_id=self.wallets[wallet],
                category_id=self.categories[category],
                amount=Decimal(amount),
                type=type_,
                transaction_date=day,
                note=note,
                raw_metadata={"source": "seed"},
                **extra,
            ),
        )

    def transfer(self, day: date, amount: int, source: str, target: str, note: str):
        if day > self.today:
            return
        add_transaction(
            self.db,
            self.user_id,
            TransactionCreate(
                wallet_id=self.wallets[source],
                to_wallet_id=self.wallets[target],
                amount=Decimal(amount),
                type=TransactionType.TRANSFER,
                transaction_date=day,
                note=note,
                raw_metadata={"source": "seed"},
            ),
        )

    def price(self, low: int, high: int) -> int:
        return self.rng.randrange(low, high + 1, 1000)

    def month(self, year: int, month: int):
        def day(number: int) -> date:
            return date(year, month, min(number, clock.days_in_month(year, month)))

        income = TransactionType.INCOME
        self.add(day(1), 18_000_000, BANK, "Lương tháng", "Lương", type=income, is_recurring=True)
        self.add(day(18), self.price(800_000, 2_000_000), BANK, "Dự án freelance", "Làm thêm",
                 type=income)
        self.transfer(day(1), 2_500_000, BANK, MOMO, "Nạp ví MoMo")
        self.transfer(day(2), 2_000_000, BANK, CASH, "Rút tiền mặt ATM")

        for bill in self.bills.values():
            wallet = next(name for name, id_ in self.wallets.items() if id_ == bill.wallet_id)
            category = next(n for n, id_ in self.categories.items() if id_ == bill.category_id)
            self.add(day(bill.due_day), int(bill.amount), wallet, bill.name, category,
                     recurring_bill_id=bill.id, is_recurring=True)

        for number in range(1, clock.days_in_month(year, month) + 1):
            current = day(number)
            self.add(current, self.price(35_000, 65_000), CASH,
                     self.rng.choice(["Bún bò trưa", "Cơm tấm", "Phở bò", "Bánh mì & sữa"]),
                     "Ăn uống")
            if self.rng.random() < 0.7:
                self.add(current, self.price(29_000, 55_000), MOMO,
                         self.rng.choice(["Highlands Coffee", "Phúc Long", "Trà sữa Gong Cha"]),
                         "Cà phê & Trà sữa")
            if self.rng.random() < 0.25:
                self.add(current, self.price(15_000, 30_000), MOMO, "Phí ship ShopeeFood",
                         "Phí giao hàng")
            if number % 7 == 6:
                self.add(current, self.price(300_000, 550_000), BANK, "Đi siêu thị WinMart",
                         "Đi chợ & Siêu thị")
            if number % 4 == 3:
                self.add(current, self.price(60_000, 120_000), CASH, "Đổ xăng", "Đi lại")
            if number % 9 == 3:
                self.add(current, self.price(200_000, 600_000), CREDIT, "Đặt hàng Shopee",
                         "Mua sắm")
            if number % 11 == 2:
                self.add(current, self.price(120_000, 350_000), BANK, "Xem phim CGV", "Giải trí")


def seed_demo(db: Session, categories: dict[str, int], email: str, password: str) -> None:
    """Caller holds the transaction."""
    today = clock.today()
    user = add_user(
        db,
        RegisterRequest(
            email=email,
            password=password,
            full_name="Người dùng Demo",
            monthly_savings_target=Decimal("3000000"),
        ),
    )
    own = [
        Category(user_id=user.id, name=name, type=type_, icon=icon, color=color)
        for name, type_, icon, color in DEMO_CATEGORIES
    ]
    db.add_all(own)
    db.flush()
    categories = {**categories, **{c.name: c.id for c in own}}
    builder = DemoBuilder(db, user.id, categories, today)
    for offset in range(-HISTORY_MONTHS, 1):
        builder.month(*clock.shift_month(today.year, today.month, offset))
    for name, limit in DEMO_BUDGETS:
        add_budget(
            db,
            user.id,
            BudgetCreate(
                category_id=categories[name],
                amount_limit=Decimal(limit),
                month=today.month,
                year=today.year,
            ),
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed PiggySense data")
    parser.add_argument("--reset", action="store_true", help="recreate the demo account")
    args = parser.parse_args()
    settings = get_settings()

    with SessionLocal() as db, db.begin():
        categories = seed_categories(db)
        print(f"Danh mục mặc định: {len(DEFAULT_CATEGORIES)}")

        if not (settings.demo_user_email and settings.demo_user_password):
            print("Bỏ qua tài khoản demo: thiếu DEMO_USER_EMAIL / DEMO_USER_PASSWORD trong .env")
            return 0

        email = settings.demo_user_email.lower()
        user = db.scalar(select(User).where(User.email == email))
        if user and not args.reset:
            print("Tài khoản demo đã tồn tại (dùng --reset để tạo lại)")
            return 0
        if user:
            db.delete(user)  # the database cascades to everything the user owns
            db.flush()
        seed_demo(db, categories, email, settings.demo_user_password.get_secret_value())
        print("Đã tạo tài khoản demo; email và mật khẩu nằm trong server/.env")
    return 0


if __name__ == "__main__":
    sys.exit(main())
