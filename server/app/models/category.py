from sqlalchemy import CheckConstraint, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, values_sql
from app.models.enums import CategoryType


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (CheckConstraint(f"type IN ({values_sql(CategoryType)})", name="type_valid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # NULL means a system default shared by every user.
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    type: Mapped[str] = mapped_column(String(10))
    icon: Mapped[str] = mapped_column(String(50), server_default="tag")
    color: Mapped[str] = mapped_column(String(20), server_default="#8B8B8B")
