from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel

from app.models.enums import TransactionType


class TransactionDraft(BaseModel):
    """Pre-filled form. Nothing is saved until the user confirms."""

    type: TransactionType
    amount: Decimal | None
    wallet_id: int | None
    to_wallet_id: int | None
    category_id: int | None
    transaction_date: date
    note: str
    raw_metadata: dict[str, Any]


class QuickLogResult(BaseModel):
    source: Literal["text", "image"]
    amount: Decimal | None
    type: TransactionType
    category_suggestion: str | None
    wallet_suggestion: str | None
    transaction_date: date
    note: str
    draft: TransactionDraft
    # Only for receipts covering several categories.
    splits: list[TransactionDraft]
    splits_total: Decimal | None
    warnings: list[str]


class CoachTone(StrEnum):
    PROFESSIONAL = "professional"
    ROAST = "roast"


class CategoryWeek(BaseModel):
    category_name: str
    this_week: Decimal
    weekly_average: Decimal
    is_anomaly: bool


class WeeklyStats(BaseModel):
    period_start: date
    period_end: date
    week_expense: Decimal
    weekly_average_expense: Decimal
    change_percent: Decimal | None
    week_income: Decimal
    transaction_count: int
    categories: list[CategoryWeek]


class WeeklyCoach(BaseModel):
    tone: CoachTone
    ai_generated: bool
    headline: str
    feedback: list[str]
    tips: list[str]
    stats: WeeklyStats
