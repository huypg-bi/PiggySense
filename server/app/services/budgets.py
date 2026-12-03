from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ConflictError, InvalidInputError, NotFoundError
from app.models import Budget, Category, Transaction
from app.models.enums import CategoryType, TransactionType
from app.schemas.budget import BudgetCreate, BudgetState, BudgetStatus, BudgetUpdate

WARNING_RATIO = Decimal("0.80")
CENT = Decimal("0.01")


def budget_state(spent: Decimal, limit: Decimal) -> BudgetState:
    """Compared on exact amounts, so rounding the percentage never flips the state."""
    if spent > limit:
        return BudgetState.EXCEEDED
    if spent >= limit * WARNING_RATIO:
        return BudgetState.WARNING
    return BudgetState.OK


def budget_statuses(
    db: Session, user_id: int, month: int, year: int, budget_id: int | None = None
) -> list[BudgetStatus]:
    """Budgets with actual spending, summed in PostgreSQL. Caller holds the transaction."""
    first, last = clock.month_bounds(year, month)
    spending = (
        select(Transaction.category_id, func.sum(Transaction.amount).label("spent"))
        .where(
            Transaction.user_id == user_id,
            Transaction.type == TransactionType.EXPENSE,
            Transaction.transaction_date.between(first, last),
        )
        .group_by(Transaction.category_id)
        .subquery()
    )
    query = (
        select(Budget, Category, func.coalesce(spending.c.spent, Decimal("0")))
        .join(Category, Category.id == Budget.category_id)
        .outerjoin(spending, spending.c.category_id == Budget.category_id)
        .where(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
        .order_by(Budget.id)
    )
    if budget_id is not None:
        query = query.where(Budget.id == budget_id)

    return [
        BudgetStatus(
            id=budget.id,
            category_id=category.id,
            category_name=category.name,
            category_icon=category.icon,
            category_color=category.color,
            month=budget.month,
            year=budget.year,
            amount_limit=budget.amount_limit,
            spent=spent,
            remaining=budget.amount_limit - spent,
            percent_used=(spent * 100 / budget.amount_limit).quantize(CENT, ROUND_HALF_UP),
            state=budget_state(spent, budget.amount_limit),
        )
        for budget, category, spent in db.execute(query)
    ]


def list_budgets(db: Session, user_id: int, month: int, year: int) -> list[BudgetStatus]:
    with db.begin():
        return budget_statuses(db, user_id, month, year)


def add_budget(db: Session, user_id: int, data: BudgetCreate) -> Budget:
    """Caller holds the transaction."""
    category = db.get(Category, data.category_id)
    if category is None or category.user_id not in (None, user_id):
        raise NotFoundError("Không tìm thấy danh mục")
    if category.type != CategoryType.EXPENSE:
        raise InvalidInputError("Chỉ đặt ngân sách cho danh mục chi")
    duplicate = db.scalar(
        select(Budget.id).where(
            Budget.user_id == user_id,
            Budget.category_id == data.category_id,
            Budget.month == data.month,
            Budget.year == data.year,
        )
    )
    if duplicate:
        raise ConflictError("Danh mục này đã có ngân sách trong tháng")
    budget = Budget(user_id=user_id, **data.model_dump())
    db.add(budget)
    db.flush()
    return budget


def create_budget(db: Session, user_id: int, data: BudgetCreate) -> BudgetStatus:
    with db.begin():
        budget = add_budget(db, user_id, data)
        return budget_statuses(db, user_id, budget.month, budget.year, budget.id)[0]


def _own_budget(db: Session, user_id: int, budget_id: int) -> Budget:
    budget = db.scalar(select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id))
    if budget is None:
        raise NotFoundError("Không tìm thấy ngân sách")
    return budget


def update_budget(db: Session, user_id: int, budget_id: int, data: BudgetUpdate) -> BudgetStatus:
    with db.begin():
        budget = _own_budget(db, user_id, budget_id)
        budget.amount_limit = data.amount_limit
        db.flush()
        return budget_statuses(db, user_id, budget.month, budget.year, budget.id)[0]


def delete_budget(db: Session, user_id: int, budget_id: int) -> None:
    with db.begin():
        db.delete(_own_budget(db, user_id, budget_id))
