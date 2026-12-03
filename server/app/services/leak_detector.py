"""Find money that leaks away in small, repeated payments. Pure SQL + Decimal.

Two kinds:
- frequent_small: at least MIN_OCCURRENCES expenses up to `max_amount` in one discretionary
  category.
- subscription: active bills in the subscription category, plus unregistered charges that
  repeat once a month with a near-constant amount.

Yearly projection: window total * 365 / analysed days (at least 30), or monthly * 12.
"""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import Category, RecurringBill, Transaction
from app.models.enums import TransactionType
from app.schemas.analytics import Leak, LeakReport, Merchant
from app.services.statement_import import EXPENSE_RULES
from app.services.text import contains_word, normalize

ZERO = Decimal("0")
WHOLE = Decimal("1")
MIN_OCCURRENCES = 4
MIN_ANALYSED_DAYS = 30
SUBSCRIPTION_MONTHS = 3
SUBSCRIPTION_TOLERANCE = Decimal("1.10")
SUBSCRIPTION_CATEGORY = "Đăng ký dịch vụ"
# Categories that are living costs, not leaks (system ones, or the user's own with these names).
ESSENTIAL_CATEGORIES = (
    "Ăn uống",
    "Đi chợ & Siêu thị",
    "Đi lại",
    "Nhà ở",
    "Hóa đơn & Tiện ích",
    "Sức khỏe",
    "Giáo dục",
    "Gia đình & Quà tặng",
)


def _round(value: Decimal) -> Decimal:
    return value.quantize(WHOLE, ROUND_HALF_UP)


def _expenses(user_id: int, first: date, last: date):
    """Filters for discretionary expenses that are not already a registered bill payment."""
    return (
        Transaction.user_id == user_id,
        Transaction.type == TransactionType.EXPENSE,
        Transaction.recurring_bill_id.is_(None),
        Transaction.transaction_date.between(first, last),
        Category.name.not_in(ESSENTIAL_CATEGORIES),
    )


def _frequent_small(db, user_id, first, last, max_amount, analysed_days) -> list[Leak]:
    filters = (*_expenses(user_id, first, last), Transaction.amount <= max_amount)
    total = func.sum(Transaction.amount)
    groups = db.execute(
        select(Category.id, Category.name, func.count(), total)
        .join(Transaction, Transaction.category_id == Category.id)
        .where(*filters)
        .group_by(Category.id)
        .having(func.count() >= MIN_OCCURRENCES)
    ).all()

    leaks = []
    for category_id, name, count, amount in groups:
        merchant = func.coalesce(Transaction.note, "(không ghi chú)")
        merchants = db.execute(
            select(merchant.label("merchant"), func.count(), total)
            .join(Category, Category.id == Transaction.category_id)
            .where(*filters, Category.id == category_id)
            .group_by("merchant")
            .order_by(total.desc())
            .limit(3)
        ).all()
        yearly = _round(amount * 365 / analysed_days)
        leaks.append(
            Leak(
                kind="frequent_small",
                title=f"{name} lặt vặt",
                category_name=name,
                occurrences=count,
                total_in_window=amount,
                average_amount=_round(amount / count),
                monthly_estimate=_round(yearly / 12),
                projected_yearly_cost=yearly,
                merchants=[Merchant(name=n, occurrences=c, total=t) for n, c, t in merchants],
            )
        )
    return leaks


def _is_subscription_name(name: str) -> bool:
    text = normalize(name)
    return any(contains_word(text, word) for word in EXPENSE_RULES[SUBSCRIPTION_CATEGORY])


def _subscription(title, category, occurrences, total, monthly) -> Leak:
    return Leak(
        kind="subscription",
        title=title,
        category_name=category,
        occurrences=occurrences,
        total_in_window=total,
        average_amount=monthly,
        monthly_estimate=monthly,
        projected_yearly_cost=monthly * 12,
    )


def _subscriptions(db, user_id, first, last) -> list[Leak]:
    paid = (
        select(
            Transaction.recurring_bill_id.label("bill_id"),
            func.count().label("count"),
            func.sum(Transaction.amount).label("total"),
        )
        .where(Transaction.user_id == user_id, Transaction.transaction_date.between(first, last))
        .group_by(Transaction.recurring_bill_id)
        .subquery()
    )
    bills = db.execute(
        select(
            RecurringBill,
            Category.name,
            func.coalesce(paid.c.count, 0),
            func.coalesce(paid.c.total, ZERO),
        )
        .join(Category, Category.id == RecurringBill.category_id)
        .outerjoin(paid, paid.c.bill_id == RecurringBill.id)
        .where(RecurringBill.user_id == user_id, RecurringBill.is_active)
    )
    # The subscription category is not built in, so a well-known service name counts too.
    leaks = [
        _subscription(bill.name, category, count, total, bill.amount)
        for bill, category, count, total in bills
        if category == SUBSCRIPTION_CATEGORY or _is_subscription_name(bill.name)
    ]

    month = func.date_trunc("month", Transaction.transaction_date)
    repeated = db.execute(
        select(
            func.min(Transaction.note),
            func.min(Category.name),
            func.count(),
            func.sum(Transaction.amount),
            func.max(Transaction.amount),
        )
        .join(Category, Category.id == Transaction.category_id)
        .where(*_expenses(user_id, first, last), Transaction.note.is_not(None))
        .group_by(func.lower(Transaction.note))
        .having(
            func.count(month.distinct()) >= SUBSCRIPTION_MONTHS,
            func.count() == func.count(month.distinct()),
            func.max(Transaction.amount) <= func.min(Transaction.amount) * SUBSCRIPTION_TOLERANCE,
        )
    )
    leaks.extend(
        _subscription(note, category, count, total, latest)
        for note, category, count, total, latest in repeated
    )
    return leaks


def detect_leaks(db: Session, user_id: int, days: int, max_amount: Decimal) -> LeakReport:
    today = clock.today()
    first = today - timedelta(days=days - 1)
    with db.begin():
        earliest = db.scalar(
            select(func.min(Transaction.transaction_date)).where(
                Transaction.user_id == user_id, Transaction.transaction_date >= first
            )
        )
        covered = (today - earliest).days + 1 if earliest else days
        analysed = min(days, max(covered, MIN_ANALYSED_DAYS))
        items = _frequent_small(db, user_id, first, today, max_amount, analysed)
        items += _subscriptions(db, user_id, first, today)
    items.sort(key=lambda leak: leak.projected_yearly_cost, reverse=True)
    return LeakReport(
        window_days=days,
        analysed_days=analysed,
        max_small_amount=max_amount,
        total_projected_yearly_cost=sum((i.projected_yearly_cost for i in items), ZERO),
        items=items,
    )
