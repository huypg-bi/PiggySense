from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.schemas.recurring_bill import (
    PayBillRequest,
    RecurringBillCreate,
    RecurringBillOut,
    RecurringBillStatus,
    RecurringBillUpdate,
)
from app.schemas.transaction import TransactionOut
from app.services import recurring_bills as service

router = APIRouter(prefix="/recurring-bills", tags=["recurring bills"])


@router.get("", response_model=list[RecurringBillStatus])
def list_bills(user: CurrentUser, db: DB):
    return service.list_bills(db, user.id)


@router.post("", response_model=RecurringBillOut, status_code=201)
def create_bill(data: RecurringBillCreate, user: CurrentUser, db: DB):
    return service.create_bill(db, user.id, data)


@router.patch("/{bill_id}", response_model=RecurringBillOut)
def update_bill(bill_id: int, patch: RecurringBillUpdate, user: CurrentUser, db: DB):
    return service.update_bill(db, user.id, bill_id, patch)


@router.delete("/{bill_id}", status_code=204)
def delete_bill(bill_id: int, user: CurrentUser, db: DB):
    service.delete_bill(db, user.id, bill_id)


@router.post("/{bill_id}/pay", response_model=TransactionOut, status_code=201)
def pay_bill(bill_id: int, user: CurrentUser, db: DB, data: PayBillRequest | None = None):
    """Record this month's payment as an expense and update the wallet balance."""
    return service.pay_bill(db, user.id, bill_id, data or PayBillRequest())
