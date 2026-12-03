"""Safe-to-spend engine and mascot mood. Deterministic Python/PostgreSQL only - no AI.

safe_to_spend_today =
    (liquid balance - unpaid recurring bills this month - monthly savings target)
    / remaining days in month (today included)

daily_baseline (what a "normal" day can afford) =
    max(average monthly income - all active recurring bills - savings target, 0)
    / days in month
  where average monthly income covers the months that had income among the last 3 full
  months, falling back to the current month for new users. A baseline of 0 means there is
  not enough income history, and the 30% rule is skipped.
"""

from datetime import date
from decimal import ROUND_FLOOR, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.models import RecurringBill, Transaction, User, Wallet
from app.models.enums import LIQUID_WALLET_TYPES, MascotMood, TransactionType
from app.schemas.budget import BudgetState, BudgetStatus
from app.schemas.dashboard import DashboardSummary
from app.services.budgets import CENT, budget_statuses
from app.services.recurring_bills import bill_statuses
from app.services.text import format_vnd

ZERO = Decimal("0")
WORRIED_BASELINE_RATIO = Decimal("0.30")
BASELINE_LOOKBACK_MONTHS = 3


def calculate_safe_to_spend(
    liquid_balance: Decimal, unpaid_bills: Decimal, savings_target: Decimal, remaining_days: int
) -> Decimal:
    available = liquid_balance - unpaid_bills - savings_target
    return (available / remaining_days).quantize(CENT, ROUND_FLOOR)


def determine_mood(
    safe_to_spend: Decimal, baseline: Decimal, budgets: list[BudgetStatus]
) -> tuple[MascotMood, list[str]]:
    exceeded = [b for b in budgets if b.state == BudgetState.EXCEEDED]
    warning = [b for b in budgets if b.state == BudgetState.WARNING]

    crying = [
        f"Ngân sách {b.category_name} đã vượt hạn mức ({b.percent_used}%)" for b in exceeded
    ]
    if safe_to_spend <= 0:
        crying.append("Không còn tiền an toàn để chi hôm nay")
    if crying:
        return MascotMood.CRYING, crying

    worried = [
        f"Ngân sách {b.category_name} sắp chạm hạn mức ({b.percent_used}%)" for b in warning
    ]
    if baseline > 0 and safe_to_spend < baseline * WORRIED_BASELINE_RATIO:
        worried.append(
            f"Mức chi an toàn hôm nay ({format_vnd(safe_to_spend)}) thấp hơn 30% "
            f"mức bình thường ({format_vnd(baseline)}/ngày)"
        )
    if worried:
        return MascotMood.WORRIED, worried

    return MascotMood.HAPPY, ["Chi tiêu đang trong tầm kiểm soát"]


def _sum_transactions(
    db: Session, user_id: int, type: TransactionType, first: date, last: date
) -> Decimal:
    return db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), ZERO)).where(
            Transaction.user_id == user_id,
            Transaction.type == type,
            Transaction.transaction_date.between(first, last),
        )
    )


def daily_baseline(db: Session, user: User, today: date) -> Decimal:
    """Caller holds the transaction."""
    history_start = date(*clock.shift_month(today.year, today.month, -BASELINE_LOOKBACK_MONTHS), 1)
    month_start, month_end = clock.month_bounds(today.year, today.month)
    month = func.date_trunc("month", Transaction.transaction_date)
    monthly_income = db.scalars(
        select(func.sum(Transaction.amount))
        .where(
            Transaction.user_id == user.id,
            Transaction.type == TransactionType.INCOME,
            Transaction.transaction_date >= history_start,
            Transaction.transaction_date < month_start,
        )
        .group_by(month)
    ).all()
    if monthly_income:
        income = sum(monthly_income, ZERO) / len(monthly_income)
    else:
        income = _sum_transactions(db, user.id, TransactionType.INCOME, month_start, month_end)

    bills = db.scalar(
        select(func.coalesce(func.sum(RecurringBill.amount), ZERO)).where(
            RecurringBill.user_id == user.id, RecurringBill.is_active
        )
    )
    discretionary = max(income - bills - user.monthly_savings_target, ZERO)
    days = clock.days_in_month(today.year, today.month)
    return (discretionary / days).quantize(CENT, ROUND_FLOOR)


def dashboard_summary(db: Session, user_id: int, today: date | None = None) -> DashboardSummary:
    today = today or clock.today()
    month_start, month_end = clock.month_bounds(today.year, today.month)
    with db.begin():
        # One consistent snapshot across all the queries below.
        db.connection(execution_options={"isolation_level": "REPEATABLE READ"})
        user = db.get(User, user_id, populate_existing=True)

        total, liquid = db.execute(
            select(
                func.coalesce(func.sum(Wallet.current_balance), ZERO),
                func.coalesce(
                    func.sum(Wallet.current_balance).filter(Wallet.type.in_(LIQUID_WALLET_TYPES)),
                    ZERO,
                ),
            ).where(Wallet.user_id == user_id)
        ).one()

        unpaid = [
            bill
            for bill in bill_statuses(db, user_id, today)
            if bill.is_active and not bill.is_paid_this_month
        ]
        unpaid_total = sum((bill.amount for bill in unpaid), ZERO)
        remaining_days = month_end.day - today.day + 1
        safe_to_spend = calculate_safe_to_spend(
            liquid, unpaid_total, user.monthly_savings_target, remaining_days
        )
        baseline = daily_baseline(db, user, today)
        budgets = budget_statuses(db, user_id, today.month, today.year)
        mood, reasons = determine_mood(safe_to_spend, baseline, budgets)

        return DashboardSummary(
            as_of=today,
            currency=user.currency,
            total_balance=total,
            total_liquid_balance=liquid,
            month_income=_sum_transactions(
                db, user_id, TransactionType.INCOME, month_start, month_end
            ),
            month_expense=_sum_transactions(
                db, user_id, TransactionType.EXPENSE, month_start, month_end
            ),
            unpaid_recurring_bills_total=unpaid_total,
            unpaid_recurring_bills=unpaid,
            monthly_savings_target=user.monthly_savings_target,
            remaining_days_in_month=remaining_days,
            safe_to_spend_today=safe_to_spend,
            daily_baseline=baseline,
            mascot_mood=mood,
            mood_reasons=reasons,
            budgets=budgets,
        )
