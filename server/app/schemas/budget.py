from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PositiveMoney


class BudgetState(StrEnum):
    OK = "ok"  # below 80%
    WARNING = "warning"  # 80% - 100%
    EXCEEDED = "exceeded"  # above 100%


class BudgetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: int
    amount_limit: PositiveMoney
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2100)


class BudgetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount_limit: PositiveMoney


class BudgetStatus(BaseModel):
    id: int
    category_id: int
    category_name: str
    category_icon: str
    category_color: str
    month: int
    year: int
    amount_limit: Decimal
    spent: Decimal
    remaining: Decimal
    percent_used: Decimal
    state: BudgetState
