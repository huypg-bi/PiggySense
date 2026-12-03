from fastapi import APIRouter

from app.api.v1 import (
    ai,
    analytics,
    auth,
    budgets,
    categories,
    dashboard,
    recurring_bills,
    transactions,
    wallets,
)

api_router = APIRouter()
for module in (
    auth,
    dashboard,
    wallets,
    categories,
    transactions,
    budgets,
    recurring_bills,
    analytics,
    ai,
):
    api_router.include_router(module.router)
