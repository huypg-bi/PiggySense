from datetime import date
from typing import Annotated

from fastapi import APIRouter, Body, File, Form, Query, UploadFile

from app.api.deps import DB, CurrentUser
from app.models.enums import TransactionType
from app.schemas.statement import ImportCommit, ImportPreview, ImportResult
from app.schemas.transaction import (
    TransactionCreate,
    TransactionOut,
    TransactionPage,
    TransactionUpdate,
)
from app.services import accounting as service
from app.services import statement_import
from app.services.statement_parser import MAX_FILE_BYTES

router = APIRouter(prefix="/transactions", tags=["transactions"])


@router.get("", response_model=TransactionPage)
def list_transactions(
    user: CurrentUser,
    db: DB,
    date_from: date | None = None,
    date_to: date | None = None,
    wallet_id: int | None = None,
    category_id: int | None = None,
    type: TransactionType | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = service.list_transactions(
        db,
        user.id,
        date_from=date_from,
        date_to=date_to,
        wallet_id=wallet_id,
        category_id=category_id,
        type=type,
        limit=limit,
        offset=offset,
    )
    return TransactionPage(
        items=[TransactionOut.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=TransactionOut, status_code=201)
def create_transaction(data: TransactionCreate, user: CurrentUser, db: DB):
    """Income, expense or internal transfer. Balances change in the same DB transaction."""
    return service.create_transaction(db, user.id, data)


@router.post("/batch", response_model=list[TransactionOut], status_code=201)
def create_batch(
    items: Annotated[list[TransactionCreate], Body(min_length=1, max_length=50)],
    user: CurrentUser,
    db: DB,
):
    """Save several transactions atomically (e.g. a split receipt)."""
    return service.create_batch(db, user.id, items)


@router.post("/import-csv", response_model=ImportPreview)
def preview_statement(
    user: CurrentUser,
    db: DB,
    file: Annotated[UploadFile, File()],
    wallet_id: Annotated[int, Form()],
):
    """Parse a CSV/Excel statement and return a preview. Nothing is saved."""
    content = file.file.read(MAX_FILE_BYTES + 1)
    name = (file.filename or "sao-ke.csv")[:255]
    return statement_import.preview_import(db, user.id, wallet_id, name, content)


@router.post("/import-csv/commit", response_model=ImportResult, status_code=201)
def commit_statement(data: ImportCommit, user: CurrentUser, db: DB):
    """Save the rows the user confirmed, in one database transaction."""
    return statement_import.commit_import(db, user.id, data)


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(transaction_id: int, user: CurrentUser, db: DB):
    return service.get_transaction(db, user.id, transaction_id)


@router.patch("/{transaction_id}", response_model=TransactionOut)
def update_transaction(transaction_id: int, patch: TransactionUpdate, user: CurrentUser, db: DB):
    return service.update_transaction(db, user.id, transaction_id, patch)


@router.delete("/{transaction_id}", status_code=204)
def delete_transaction(transaction_id: int, user: CurrentUser, db: DB):
    service.delete_transaction(db, user.id, transaction_id)
