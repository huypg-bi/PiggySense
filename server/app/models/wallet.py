from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, values_sql
from app.models.enums import WalletType


class Wallet(Base):
    __tablename__ = "wallets"
    __table_args__ = (CheckConstraint(f"type IN ({values_sql(WalletType)})", name="type_valid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[str] = mapped_column(String(20))
    initial_balance: Mapped[Decimal]
    # Invariant: initial_balance + effects of all transactions. Only services may write it.
    current_balance: Mapped[Decimal]
    icon: Mapped[str] = mapped_column(String(50), server_default="wallet")
    color: Mapped[str] = mapped_column(String(20), server_default="#EC7A92")
