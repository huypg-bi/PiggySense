from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.schemas.dashboard import DashboardSummary
from app.services import safe_to_spend

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def summary(user: CurrentUser, db: DB):
    """KPIs, safe-to-spend for today, budget usage and the mascot mood."""
    return safe_to_spend.dashboard_summary(db, user.id)
