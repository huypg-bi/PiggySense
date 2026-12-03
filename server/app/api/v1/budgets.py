from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import DB, CurrentUser
from app.core import clock
from app.schemas.budget import BudgetCreate, BudgetStatus, BudgetUpdate
from app.services import budgets as service

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.get("", response_model=list[BudgetStatus])
def list_budgets(
    user: CurrentUser,
    db: DB,
    month: Annotated[int | None, Query(ge=1, le=12)] = None,
    year: Annotated[int | None, Query(ge=2000, le=2100)] = None,
):
    """Defaults to the current month."""
    today = clock.today()
    return service.list_budgets(db, user.id, month or today.month, year or today.year)


@router.post("", response_model=BudgetStatus, status_code=201)
def create_budget(data: BudgetCreate, user: CurrentUser, db: DB):
    return service.create_budget(db, user.id, data)


@router.patch("/{budget_id}", response_model=BudgetStatus)
def update_budget(budget_id: int, data: BudgetUpdate, user: CurrentUser, db: DB):
    return service.update_budget(db, user.id, budget_id, data)


@router.delete("/{budget_id}", status_code=204)
def delete_budget(budget_id: int, user: CurrentUser, db: DB):
    service.delete_budget(db, user.id, budget_id)
