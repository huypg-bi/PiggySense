from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, false, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, values_sql
from app.models.enums import TransactionType


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint(f"type IN ({values_sql(TransactionType)})", name="type_valid"),
        CheckConstraint(
            "(type = 'transfer' AND to_wallet_id IS NOT NULL AND to_wallet_id <> wallet_id"
            " AND category_id IS NULL)"
            " OR (type <> 'transfer' AND to_wallet_id IS NULL AND category_id IS NOT NULL)",
            name="shape_matches_type",
        ),
        CheckConstraint("recurring_bill_id IS NULL OR type = 'expense'", name="bill_is_expense"),
        Index(None, "user_id", "transaction_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    wallet_id: Mapped[int] = mapped_column(ForeignKey("wallets.id"), index=True)
    to_wallet_id: Mapped[int | None] = mapped_column(ForeignKey("wallets.id"), index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), index=True)
    # Set when this expense pays a recurring bill; that is how "paid this month" is derived.
    recurring_bill_id: Mapped[int | None] = mapped_column(
        ForeignKey("recurring_bills.id", ondelete="SET NULL"), index=True
    )
    amount: Mapped[Decimal]
    type: Mapped[str] = mapped_column(String(10))
    transaction_date: Mapped[date]
    note: Mapped[str | None] = mapped_column(Text)
    is_recurring: Mapped[bool] = mapped_column(server_default=false())
    raw_metadata: Mapped[dict[str, Any] | None] = mapped_column(JSONB(none_as_null=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
