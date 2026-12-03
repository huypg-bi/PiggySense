from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.schemas.wallet import WalletCreate, WalletOut, WalletUpdate
from app.services import wallets as service

router = APIRouter(prefix="/wallets", tags=["wallets"])


@router.get("", response_model=list[WalletOut])
def list_wallets(user: CurrentUser, db: DB):
    return service.list_wallets(db, user.id)


@router.post("", response_model=WalletOut, status_code=201)
def create_wallet(data: WalletCreate, user: CurrentUser, db: DB):
    return service.create_wallet(db, user.id, data)


@router.patch("/{wallet_id}", response_model=WalletOut)
def update_wallet(wallet_id: int, patch: WalletUpdate, user: CurrentUser, db: DB):
    return service.update_wallet(db, user.id, wallet_id, patch)


@router.delete("/{wallet_id}", status_code=204)
def delete_wallet(wallet_id: int, user: CurrentUser, db: DB):
    service.delete_wallet(db, user.id, wallet_id)
