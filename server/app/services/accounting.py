"""The only module that moves money.

Invariant: wallet.current_balance == wallet.initial_balance + sum of transaction effects.

Every mutation runs in one database transaction and takes row locks in a fixed order
(the transaction row, then wallets by ascending id), so concurrent requests can neither
lose an update nor deadlock each other.
"""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

from pydantic import ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import InvalidInputError, NotFoundError
from app.models import Category, RecurringBill, Transaction, Wallet
from app.models.enums import TransactionType
from app.schemas.transaction import TransactionCreate, TransactionData, TransactionUpdate


def balance_effects(tx: Transaction | TransactionData) -> dict[int, Decimal]:
    """How one transaction changes each wallet it touches."""
    if tx.type == TransactionType.INCOME:
        return {tx.wallet_id: tx.amount}
    if tx.type == TransactionType.EXPENSE:
        return {tx.wallet_id: -tx.amount}
    return {tx.wallet_id: -tx.amount, tx.to_wallet_id: tx.amount}


def lock_wallets(db: Session, user_id: int, wallet_ids: Iterable[int]) -> dict[int, Wallet]:
    """SELECT ... FOR UPDATE on the user's wallets. Caller holds the transaction."""
    ids = set(wallet_ids)
    rows = db.scalars(
        select(Wallet)
        .where(Wallet.user_id == user_id, Wallet.id.in_(ids))
        .order_by(Wallet.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    wallets = {wallet.id: wallet for wallet in rows}
    if len(wallets) != len(ids):
        raise NotFoundError("Không tìm thấy ví")
    return wallets


def _apply(wallets: dict[int, Wallet], deltas: dict[int, Decimal]) -> None:
    for wallet_id, delta in deltas.items():
        if delta:
            wallets[wallet_id].current_balance += delta


def _check_references(db: Session, user_id: int, data: TransactionData) -> None:
    if data.category_id is not None:
        category = db.get(Category, data.category_id)
        if category is None or category.user_id not in (None, user_id):
            raise NotFoundError("Không tìm thấy danh mục")
        if category.type != data.type:
            raise InvalidInputError("Loại danh mục không khớp loại giao dịch")
    if data.recurring_bill_id is not None:
        bill = db.get(RecurringBill, data.recurring_bill_id)
        if bill is None or bill.user_id != user_id:
            raise NotFoundError("Không tìm thấy hóa đơn định kỳ")


def add_transaction(db: Session, user_id: int, data: TransactionCreate) -> Transaction:
    """Insert and apply to balances. Caller holds the transaction."""
    effects = balance_effects(data)
    wallets = lock_wallets(db, user_id, effects)
    _check_references(db, user_id, data)
    tx = Transaction(user_id=user_id, **data.model_dump())
    db.add(tx)
    _apply(wallets, effects)
    db.flush()
    return tx


def create_transaction(db: Session, user_id: int, data: TransactionCreate) -> Transaction:
    with db.begin():
        return add_transaction(db, user_id, data)


def wallet_ids_of(items: Iterable[TransactionData]) -> set[int]:
    return {wallet_id for item in items for wallet_id in balance_effects(item)}


def create_batch(db: Session, user_id: int, items: list[TransactionCreate]) -> list[Transaction]:
    """All or nothing, e.g. one supermarket receipt split across categories."""
    with db.begin():
        # Take every lock up front, in id order, so two batches cannot deadlock.
        lock_wallets(db, user_id, wallet_ids_of(items))
        return [add_transaction(db, user_id, item) for item in items]


def _owned_transaction(db: Session, user_id: int, tx_id: int, *, lock: bool) -> Transaction:
    query = select(Transaction).where(Transaction.id == tx_id, Transaction.user_id == user_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    tx = db.scalar(query)
    if tx is None:
        raise NotFoundError("Không tìm thấy giao dịch")
    return tx


def _merge(tx: Transaction, patch: TransactionUpdate) -> TransactionData:
    changes = patch.changes()
    merged = {name: getattr(tx, name) for name in TransactionData.model_fields}
    new_type = changes.get("type", tx.type)
    if new_type != tx.type:
        # Drop fields that cannot exist on the new type unless the client sent them.
        if new_type == TransactionType.TRANSFER:
            merged["category_id"] = None
        else:
            merged["to_wallet_id"] = None
            merged["category_id"] = None
        if new_type != TransactionType.EXPENSE:
            merged["recurring_bill_id"] = None
    merged.update(changes)
    try:
        return TransactionData.model_validate(merged)
    except ValidationError as error:
        raise InvalidInputError("; ".join(e["msg"] for e in error.errors())) from error


def update_transaction(
    db: Session, user_id: int, tx_id: int, patch: TransactionUpdate
) -> Transaction:
    with db.begin():
        tx = _owned_transaction(db, user_id, tx_id, lock=True)
        data = _merge(tx, patch)

        old_effects = balance_effects(tx)
        new_effects = balance_effects(data)
        net: defaultdict[int, Decimal] = defaultdict(Decimal)
        for wallet_id, delta in old_effects.items():
            net[wallet_id] -= delta
        for wallet_id, delta in new_effects.items():
            net[wallet_id] += delta

        wallets = lock_wallets(db, user_id, net)
        _check_references(db, user_id, data)
        for name, value in data.model_dump().items():
            setattr(tx, name, value)
        _apply(wallets, net)
        db.flush()
        return tx


def delete_transaction(db: Session, user_id: int, tx_id: int) -> None:
    with db.begin():
        tx = _owned_transaction(db, user_id, tx_id, lock=True)
        reversal = {wallet_id: -delta for wallet_id, delta in balance_effects(tx).items()}
        wallets = lock_wallets(db, user_id, reversal)
        db.delete(tx)
        _apply(wallets, reversal)


def get_transaction(db: Session, user_id: int, tx_id: int) -> Transaction:
    with db.begin():
        return _owned_transaction(db, user_id, tx_id, lock=False)


def list_transactions(
    db: Session,
    user_id: int,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    wallet_id: int | None = None,
    category_id: int | None = None,
    type: TransactionType | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Transaction], int]:
    filters = [Transaction.user_id == user_id]
    if date_from:
        filters.append(Transaction.transaction_date >= date_from)
    if date_to:
        filters.append(Transaction.transaction_date <= date_to)
    if wallet_id is not None:
        filters.append(
            or_(Transaction.wallet_id == wallet_id, Transaction.to_wallet_id == wallet_id)
        )
    if category_id is not None:
        filters.append(Transaction.category_id == category_id)
    if type is not None:
        filters.append(Transaction.type == type)

    with db.begin():
        total = db.scalar(select(func.count()).select_from(Transaction).where(*filters))
        items = db.scalars(
            select(Transaction)
            .where(*filters)
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return list(items), total
