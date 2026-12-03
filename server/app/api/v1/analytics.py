from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import DB, CurrentUser
from app.core import clock
from app.schemas.analytics import Cashflow, CategoryBreakdown, LeakReport
from app.services import analytics, leak_detector

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/category-breakdown", response_model=CategoryBreakdown)
def category_breakdown(
    user: CurrentUser,
    db: DB,
    month: Annotated[int | None, Query(ge=1, le=12)] = None,
    year: Annotated[int | None, Query(ge=2000, le=2100)] = None,
    top: Annotated[int, Query(ge=1, le=8)] = 6,
):
    today = clock.today()
    return analytics.category_breakdown(
        db, user.id, month or today.month, year or today.year, top
    )


@router.get("/cashflow", response_model=Cashflow)
def cashflow(
    user: CurrentUser,
    db: DB,
    months: Annotated[int, Query(ge=1, le=24)] = 6,
    days: Annotated[int, Query(ge=7, le=90)] = 30,
):
    return analytics.cashflow(db, user.id, months, days)


@router.get("/leaks", response_model=LeakReport)
def leaks(
    user: CurrentUser,
    db: DB,
    days: Annotated[int, Query(ge=30, le=365)] = 90,
    max_amount: Annotated[Decimal, Query(gt=0, le=1_000_000_000)] = Decimal("100000"),
):
    return leak_detector.detect_leaks(db, user.id, days, max_amount)
