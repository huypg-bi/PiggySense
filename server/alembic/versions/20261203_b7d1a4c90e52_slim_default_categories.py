"""slim default categories

Only seven system categories remain. A retired one that a user has already used (in a
transaction, budget or recurring bill) is copied into that user's own categories and their
records are repointed, so no history is lost.

Revision ID: b7d1a4c90e52
Revises: cf4e49b3abe5
Create Date: 2026-12-03 20:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b7d1a4c90e52"
down_revision: str | Sequence[str] | None = "cf4e49b3abe5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (name, type, icon, color) as they were seeded before this revision.
RETIRED = (
    ("Cà phê & Trà sữa", "expense", "coffee", "#92400E"),
    ("Đi chợ & Siêu thị", "expense", "shopping-cart", "#22C55E"),
    ("Phí giao hàng", "expense", "truck", "#0EA5E9"),
    ("Nhà ở", "expense", "home", "#8B5CF6"),
    ("Đăng ký dịch vụ", "expense", "repeat", "#6366F1"),
    ("Giải trí", "expense", "gamepad-2", "#14B8A6"),
    ("Sức khỏe", "expense", "heart-pulse", "#EF4444"),
    ("Giáo dục", "expense", "graduation-cap", "#0F766E"),
    ("Gia đình & Quà tặng", "expense", "gift", "#F43F5E"),
    ("Thưởng", "income", "trophy", "#CA8A04"),
    ("Làm thêm", "income", "briefcase", "#0284C7"),
    ("Đầu tư & Lãi", "income", "trending-up", "#7C3AED"),
)

REFERENCING = ("transactions", "budgets", "recurring_bills")


def upgrade() -> None:
    db = op.get_bind()
    users_of = sa.text(
        " UNION ".join(f"SELECT user_id FROM {table} WHERE category_id = :id" for table in REFERENCING)
    )
    for name, type_, _, _ in RETIRED:
        retired = db.execute(
            sa.text(
                "SELECT id, icon, color FROM categories "
                "WHERE user_id IS NULL AND name = :name AND type = :type"
            ),
            {"name": name, "type": type_},
        ).all()
        for old in retired:
            for user_id in db.execute(users_of, {"id": old.id}).scalars().all():
                own = {"user": user_id, "name": name, "type": type_}
                new_id = db.scalar(
                    sa.text(
                        "SELECT id FROM categories "
                        "WHERE user_id = :user AND name = :name AND type = :type"
                    ),
                    own,
                ) or db.scalar(
                    sa.text(
                        "INSERT INTO categories (user_id, name, type, icon, color) "
                        "VALUES (:user, :name, :type, :icon, :color) RETURNING id"
                    ),
                    {**own, "icon": old.icon, "color": old.color},
                )
                for table in REFERENCING:
                    db.execute(
                        sa.text(
                            f"UPDATE {table} SET category_id = :new "
                            "WHERE category_id = :old AND user_id = :user"
                        ),
                        {"new": new_id, "old": old.id, "user": user_id},
                    )
            db.execute(sa.text("DELETE FROM categories WHERE id = :id"), {"id": old.id})


def downgrade() -> None:
    """Brings the system categories back. The personal copies stay: they are user data now."""
    db = op.get_bind()
    for name, type_, icon, color in RETIRED:
        db.execute(
            sa.text(
                # The casts give PostgreSQL one type for parameters that appear twice.
                "INSERT INTO categories (user_id, name, type, icon, color) "
                "SELECT NULL, CAST(:name AS VARCHAR), CAST(:type AS VARCHAR), :icon, :color "
                "WHERE NOT EXISTS (SELECT 1 FROM categories WHERE user_id IS NULL "
                "AND name = CAST(:name AS VARCHAR) AND type = CAST(:type AS VARCHAR))"
            ),
            {"name": name, "type": type_, "icon": icon, "color": color},
        )
