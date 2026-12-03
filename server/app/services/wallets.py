from sqlalchemy import exists, or_, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.models import RecurringBill, Transaction, Wallet
from app.schemas.wallet import WalletCreate, WalletUpdate
from app.services.accounting import lock_wallets


def list_wallets(db: Session, user_id: int) -> list[Wallet]:
    with db.begin():
        return list(
            db.scalars(select(Wallet).where(Wallet.user_id == user_id).order_by(Wallet.id))
        )


def add_wallet(db: Session, user_id: int, data: WalletCreate) -> Wallet:
    """Caller holds the transaction."""
    wallet = Wallet(user_id=user_id, current_balance=data.initial_balance, **data.model_dump())
    db.add(wallet)
    db.flush()
    return wallet


def create_wallet(db: Session, user_id: int, data: WalletCreate) -> Wallet:
    with db.begin():
        return add_wallet(db, user_id, data)


def update_wallet(db: Session, user_id: int, wallet_id: int, patch: WalletUpdate) -> Wallet:
    with db.begin():
        wallet = lock_wallets(db, user_id, [wallet_id])[wallet_id]
        changes = patch.changes()
        if "initial_balance" in changes:
            # Shift the running balance by the same amount to keep the invariant.
            wallet.current_balance += changes["initial_balance"] - wallet.initial_balance
        for name, value in changes.items():
            setattr(wallet, name, value)
        db.flush()
        return wallet


def delete_wallet(db: Session, user_id: int, wallet_id: int) -> None:
    with db.begin():
        wallet = lock_wallets(db, user_id, [wallet_id])[wallet_id]
        in_use = db.scalar(
            select(
                or_(
                    exists().where(
                        or_(
                            Transaction.wallet_id == wallet_id,
                            Transaction.to_wallet_id == wallet_id,
                        )
                    ),
                    exists().where(RecurringBill.wallet_id == wallet_id),
                )
            )
        )
        if in_use:
            raise ConflictError("Ví đang có giao dịch hoặc hóa đơn định kỳ nên không thể xóa")
        db.delete(wallet)
