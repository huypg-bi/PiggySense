from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TransactionType
from app.schemas.transaction import TransactionData

Flag = Literal[
    "duplicate",  # this exact statement line was imported before
    "possible_duplicate",  # a similar record exists (e.g. typed by hand)
    "already_recorded_transfer",
    "internal_transfer",  # looks like money moving between the user's own wallets
    "merge_existing",  # importing it replaces the one-sided record in the other wallet
    "needs_category",
    "matches_bill",
]


class PreviewRow(BaseModel):
    row_number: int
    transaction_date: date
    amount: Decimal
    direction: Literal["in", "out"]
    description: str
    raw_description: str
    reference: str
    type: TransactionType
    wallet_id: int
    to_wallet_id: int | None
    category_id: int | None
    recurring_bill_id: int | None
    replaces_transaction_id: int | None
    fingerprint: str
    selected: bool
    flags: list[Flag]
    messages: list[str]


class SkippedRow(BaseModel):
    row_number: int
    reason: str


class ImportPreview(BaseModel):
    filename: str
    wallet_id: int
    rows: list[PreviewRow]
    skipped: list[SkippedRow]
    total_in: Decimal
    total_out: Decimal


class ImportRow(TransactionData):
    fingerprint: str = Field(pattern=r"^[0-9a-f]{64}$")
    raw_description: str = Field(default="", max_length=1000)
    replaces_transaction_id: int | None = None


class ImportCommit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filename: str = Field(max_length=255)
    rows: list[ImportRow] = Field(min_length=1, max_length=1000)


class ImportResult(BaseModel):
    created: int
    merged: int
    skipped_duplicates: int
