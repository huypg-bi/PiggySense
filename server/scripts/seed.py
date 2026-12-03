"""Seed the default Vietnamese categories.

    python -m scripts.seed    # idempotent: adds only what is missing
"""

import sys

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models import Category
from app.models.enums import CategoryType

EXPENSE, INCOME = CategoryType.EXPENSE, CategoryType.INCOME

# (name, type, lucide icon, color). Deliberately few: users add the rest themselves.
DEFAULT_CATEGORIES = [
    ("Ăn uống", EXPENSE, "utensils", "#F97316"),
    ("Đi lại", EXPENSE, "bus", "#3B82F6"),
    ("Hóa đơn & Tiện ích", EXPENSE, "receipt", "#EAB308"),
    ("Mua sắm", EXPENSE, "shopping-bag", "#EC4899"),
    ("Chi phí khác", EXPENSE, "ellipsis", "#6B7280"),
    ("Lương", INCOME, "banknote", "#16A34A"),
    ("Thu nhập khác", INCOME, "circle-plus", "#64748B"),
]

def seed_categories(db: Session) -> dict[str, int]:
    """Caller holds the transaction. Returns system category ids by name."""
    existing = {
        (c.name, c.type): c for c in db.scalars(select(Category).where(Category.user_id.is_(None)))
    }
    for name, type_, icon, color in DEFAULT_CATEGORIES:
        if (name, type_) not in existing:
            category = Category(user_id=None, name=name, type=type_, icon=icon, color=color)
            db.add(category)
            existing[(name, type_)] = category
    db.flush()
    return {name: category.id for (name, _), category in existing.items()}


def main() -> int:
    with SessionLocal() as db, db.begin():
        seed_categories(db)
    print(f"Danh mục mặc định: {len(DEFAULT_CATEGORIES)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
