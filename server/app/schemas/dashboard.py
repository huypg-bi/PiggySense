from datetime import date
from decimal import Decimal

from pydantic import BaseModel

from app.models.enums import MascotMood
from app.schemas.budget import BudgetStatus
from app.schemas.recurring_bill import RecurringBillStatus


class DashboardSummary(BaseModel):
    as_of: date
    currency: str

    total_balance: Decimal  # every wallet, credit debt included
    total_liquid_balance: Decimal  # cash + bank + e-wallet
    month_income: Decimal
    month_expense: Decimal

    unpaid_recurring_bills_total: Decimal
    unpaid_recurring_bills: list[RecurringBillStatus]
    monthly_savings_target: Decimal
    remaining_days_in_month: int  # today included
    safe_to_spend_today: Decimal
    daily_baseline: Decimal

    mascot_mood: MascotMood
    mood_reasons: list[str]
    budgets: list[BudgetStatus]
