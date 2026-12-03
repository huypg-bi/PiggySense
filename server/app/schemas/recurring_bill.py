from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import Name, ORMModel, PatchModel, PositiveMoney


class RecurringBillCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    wallet_id: int
    category_id: int
    name: Name
    amount: PositiveMoney
    due_day: int = Field(ge=1, le=31)
    is_active: bool = True


class RecurringBillUpdate(PatchModel):
    wallet_id: int | None = None
    category_id: int | None = None
    name: Name | None = None
    amount: PositiveMoney | None = None
    due_day: int | None = Field(default=None, ge=1, le=31)
    is_active: bool | None = None


class RecurringBillOut(ORMModel):
    id: int
    wallet_id: int
    category_id: int
    name: str
    amount: Decimal
    due_day: int
    is_active: bool


class RecurringBillStatus(RecurringBillOut):
    # due_day clamped to the month length, e.g. day 31 -> 28/02.
    due_date: date
    is_paid_this_month: bool


class PayBillRequest(BaseModel):
    """Every field is optional; defaults come from the bill itself."""

    model_config = ConfigDict(extra="forbid")

    wallet_id: int | None = None
    amount: PositiveMoney | None = None
    transaction_date: date | None = None
    note: str | None = Field(default=None, max_length=500)
