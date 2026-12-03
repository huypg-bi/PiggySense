from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ConflictError, InvalidInputError, NotFoundError
from app.models import Category, RecurringBill, Transaction, Wallet
from app.models.enums import CategoryType, TransactionType
from app.schemas.recurring_bill import (
    PayBillRequest,
    RecurringBillCreate,
    RecurringBillOut,
    RecurringBillStatus,
    RecurringBillUpdate,
)
from app.schemas.transaction import TransactionCreate
from app.services.accounting import add_transaction


def paid_bill_ids(db: Session, user_id: int, year: int, month: int) -> set[int]:
    """A bill is paid for a month when an expense in that month points at it."""
    first, last = clock.month_bounds(year, month)
    return set(
        db.scalars(
            select(Transaction.recurring_bill_id).where(
                Transaction.user_id == user_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.recurring_bill_id.is_not(None),
                Transaction.transaction_date.between(first, last),
            )
        )
    )


def bill_statuses(db: Session, user_id: int, today: date) -> list[RecurringBillStatus]:
    """Caller holds the transaction."""
    paid = paid_bill_ids(db, user_id, today.year, today.month)
    last_day = clock.days_in_month(today.year, today.month)
    bills = db.scalars(
        select(RecurringBill)
        .where(RecurringBill.user_id == user_id)
        .order_by(RecurringBill.due_day, RecurringBill.id)
    )
    return [
        RecurringBillStatus(
            **RecurringBillOut.model_validate(bill).model_dump(),
            due_date=today.replace(day=min(bill.due_day, last_day)),
            is_paid_this_month=bill.id in paid,
        )
        for bill in bills
    ]


def list_bills(db: Session, user_id: int) -> list[RecurringBillStatus]:
    with db.begin():
        return bill_statuses(db, user_id, clock.today())


def _check_references(db: Session, user_id: int, wallet_id: int, category_id: int) -> None:
    wallet = db.get(Wallet, wallet_id)
    if wallet is None or wallet.user_id != user_id:
        raise NotFoundError("Không tìm thấy ví")
    category = db.get(Category, category_id)
    if category is None or category.user_id not in (None, user_id):
        raise NotFoundError("Không tìm thấy danh mục")
    if category.type != CategoryType.EXPENSE:
        raise InvalidInputError("Hóa đơn định kỳ phải thuộc danh mục chi")


def add_bill(db: Session, user_id: int, data: RecurringBillCreate) -> RecurringBill:
    """Caller holds the transaction."""
    _check_references(db, user_id, data.wallet_id, data.category_id)
    bill = RecurringBill(user_id=user_id, **data.model_dump())
    db.add(bill)
    db.flush()
    return bill


def create_bill(db: Session, user_id: int, data: RecurringBillCreate) -> RecurringBill:
    with db.begin():
        return add_bill(db, user_id, data)


def _own_bill(db: Session, user_id: int, bill_id: int) -> RecurringBill:
    bill = db.scalar(
        select(RecurringBill)
        .where(RecurringBill.id == bill_id, RecurringBill.user_id == user_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if bill is None:
        raise NotFoundError("Không tìm thấy hóa đơn định kỳ")
    return bill


def update_bill(
    db: Session, user_id: int, bill_id: int, patch: RecurringBillUpdate
) -> RecurringBill:
    with db.begin():
        bill = _own_bill(db, user_id, bill_id)
        changes = patch.changes()
        _check_references(
            db,
            user_id,
            changes.get("wallet_id", bill.wallet_id),
            changes.get("category_id", bill.category_id),
        )
        for name, value in changes.items():
            setattr(bill, name, value)
        db.flush()
        return bill


def delete_bill(db: Session, user_id: int, bill_id: int) -> None:
    """Past payments stay in history; the database unlinks them."""
    with db.begin():
        db.delete(_own_bill(db, user_id, bill_id))


def pay_bill(db: Session, user_id: int, bill_id: int, data: PayBillRequest) -> Transaction:
    with db.begin():
        # The row lock serializes concurrent "pay" clicks for the same bill.
        bill = _own_bill(db, user_id, bill_id)
        paid_on = data.transaction_date or clock.today()
        if bill.id in paid_bill_ids(db, user_id, paid_on.year, paid_on.month):
            raise ConflictError("Hóa đơn này đã được thanh toán trong tháng")
        return add_transaction(
            db,
            user_id,
            TransactionCreate(
                wallet_id=data.wallet_id or bill.wallet_id,
                category_id=bill.category_id,
                recurring_bill_id=bill.id,
                amount=data.amount or bill.amount,
                type=TransactionType.EXPENSE,
                transaction_date=paid_on,
                note=data.note or bill.name,
                is_recurring=True,
            ),
        )
