from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.core import clock
from app.models.enums import TransactionType
from app.schemas.common import ORMModel, PatchModel, PositiveMoney

Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class TransactionData(BaseModel):
    """A complete, internally consistent transaction. Updates are re-validated through this."""

    model_config = ConfigDict(extra="forbid")

    wallet_id: int
    to_wallet_id: int | None = None
    category_id: int | None = None
    recurring_bill_id: int | None = None
    amount: PositiveMoney
    type: TransactionType
    transaction_date: date = Field(default_factory=lambda: clock.today())
    note: Note | None = None
    is_recurring: bool = False

    @model_validator(mode="after")
    def shape_matches_type(self):
        if self.type == TransactionType.TRANSFER:
            if self.to_wallet_id is None:
                raise ValueError("Chuyển khoản cần có ví nhận (to_wallet_id)")
            if self.to_wallet_id == self.wallet_id:
                raise ValueError("Ví nhận phải khác ví nguồn")
            if self.category_id is not None:
                raise ValueError("Chuyển khoản nội bộ không có danh mục")
        else:
            if self.to_wallet_id is not None:
                raise ValueError("Chỉ giao dịch chuyển khoản mới có ví nhận")
            if self.category_id is None:
                raise ValueError("Khoản thu/chi cần có danh mục (category_id)")
        if self.recurring_bill_id is not None and self.type != TransactionType.EXPENSE:
            raise ValueError("Chỉ khoản chi mới thanh toán được hóa đơn định kỳ")
        return self


class TransactionCreate(TransactionData):
    # Provenance for AI receipt / CSV imports. Write-once.
    raw_metadata: dict[str, Any] | None = None


class TransactionUpdate(PatchModel):
    NULLABLE = frozenset({"to_wallet_id", "category_id", "recurring_bill_id", "note"})

    wallet_id: int | None = None
    to_wallet_id: int | None = None
    category_id: int | None = None
    recurring_bill_id: int | None = None
    amount: PositiveMoney | None = None
    type: TransactionType | None = None
    transaction_date: date | None = None
    note: Note | None = None
    is_recurring: bool | None = None


class TransactionOut(ORMModel):
    id: int
    wallet_id: int
    to_wallet_id: int | None
    category_id: int | None
    recurring_bill_id: int | None
    amount: Decimal
    type: TransactionType
    transaction_date: date
    note: str | None
    is_recurring: bool
    raw_metadata: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


class TransactionPage(BaseModel):
    items: list[TransactionOut]
    total: int
    limit: int
    offset: int
