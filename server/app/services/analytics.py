"""Chart data, aggregated in PostgreSQL."""

from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import Category, Transaction
from app.models.enums import TransactionType
from app.schemas.analytics import Cashflow, CategoryBreakdown, CategorySlice, DayFlow, MonthFlow

ZERO = Decimal("0")
CENT = Decimal("0.01")


def category_breakdown(
    db: Session, user_id: int, month: int, year: int, top: int = 6
) -> CategoryBreakdown:
    """Largest `top` categories; the rest are folded into one slice with category_id 0."""
    first, last = clock.month_bounds(year, month)
    total_column = func.sum(Transaction.amount)
    with db.begin():
        rows = db.execute(
            select(Category.id, Category.name, Category.color, total_column)
            .join(Transaction, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.transaction_date.between(first, last),
            )
            .group_by(Category.id)
            .order_by(total_column.desc())
        ).all()
    total = sum((row[3] for row in rows), ZERO)
    if len(rows) > top + 1:
        rest = sum((row[3] for row in rows[top:]), ZERO)
        rows = [*rows[:top], (0, "Danh mục còn lại", "#B8AEB4", rest)]
    return CategoryBreakdown(
        month=month,
        year=year,
        total=total,
        items=[
            CategorySlice(
                category_id=id_,
                name=name,
                color=color,
                total=amount,
                percent=(amount * 100 / total).quantize(CENT, ROUND_HALF_UP),
            )
            for id_, name, color, amount in rows
        ],
    )


def _flows(db: Session, user_id: int, bucket, first: date, last: date) -> dict:
    """{bucket date: (income, expense)}. Transfers move money, so they are not cashflow."""
    income = func.coalesce(
        func.sum(Transaction.amount).filter(Transaction.type == TransactionType.INCOME), ZERO
    )
    expense = func.coalesce(
        func.sum(Transaction.amount).filter(Transaction.type == TransactionType.EXPENSE), ZERO
    )
    rows = db.execute(
        select(bucket.label("bucket"), income, expense)
        .where(Transaction.user_id == user_id, Transaction.transaction_date.between(first, last))
        .group_by("bucket")
    )
    return {
        (key.date() if hasattr(key, "date") else key): (in_, out) for key, in_, out in rows
    }


def cashflow(db: Session, user_id: int, months: int = 6, days: int = 30) -> Cashflow:
    today = clock.today()
    month_starts = [
        date(*clock.shift_month(today.year, today.month, offset), 1)
        for offset in range(1 - months, 1)
    ]
    month_end = clock.month_bounds(today.year, today.month)[1]
    day_list = [today - timedelta(days=offset) for offset in range(days - 1, -1, -1)]
    with db.begin():
        by_month = _flows(
            db,
            user_id,
            func.date_trunc("month", Transaction.transaction_date),
            month_starts[0],
            month_end,
        )
        by_day = _flows(db, user_id, Transaction.transaction_date, day_list[0], today)

    monthly = []
    for start in month_starts:
        income, expense = by_month.get(start, (ZERO, ZERO))
        monthly.append(MonthFlow(month=start, income=income, expense=expense, net=income - expense))
    daily = []
    for day in day_list:
        income, expense = by_day.get(day, (ZERO, ZERO))
        daily.append(DayFlow(day=day, income=income, expense=expense))
    return Cashflow(monthly=monthly, daily=daily)
