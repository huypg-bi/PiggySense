from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models import Budget, Category, RecurringBill, Transaction
from app.models.enums import CategoryType
from app.schemas.category import CategoryCreate, CategoryUpdate


def visible_to(user_id: int):
    """System defaults plus the user's own categories."""
    return or_(Category.user_id.is_(None), Category.user_id == user_id)


def list_categories(db: Session, user_id: int, type: CategoryType | None = None) -> list[Category]:
    query = select(Category).where(visible_to(user_id)).order_by(Category.type, Category.id)
    if type is not None:
        query = query.where(Category.type == type)
    with db.begin():
        return list(db.scalars(query))


def create_category(db: Session, user_id: int, data: CategoryCreate) -> Category:
    with db.begin():
        duplicate = db.scalar(
            select(
                exists().where(
                    visible_to(user_id), Category.name == data.name, Category.type == data.type
                )
            )
        )
        if duplicate:
            raise ConflictError("Danh mục này đã tồn tại")
        category = Category(user_id=user_id, **data.model_dump())
        db.add(category)
        db.flush()
        return category


def _own_category(db: Session, user_id: int, category_id: int) -> Category:
    """System categories are read-only, so they are reported as not found here."""
    category = db.scalar(
        select(Category)
        .where(Category.id == category_id, Category.user_id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if category is None:
        raise NotFoundError("Không tìm thấy danh mục của bạn")
    return category


def update_category(
    db: Session, user_id: int, category_id: int, patch: CategoryUpdate
) -> Category:
    with db.begin():
        category = _own_category(db, user_id, category_id)
        for name, value in patch.changes().items():
            setattr(category, name, value)
        db.flush()
        return category


def delete_category(db: Session, user_id: int, category_id: int) -> None:
    with db.begin():
        category = _own_category(db, user_id, category_id)
        in_use = db.scalar(
            select(
                or_(
                    exists().where(Transaction.category_id == category_id),
                    exists().where(Budget.category_id == category_id),
                    exists().where(RecurringBill.category_id == category_id),
                )
            )
        )
        if in_use:
            raise ConflictError("Danh mục đang được sử dụng nên không thể xóa")
        db.delete(category)
