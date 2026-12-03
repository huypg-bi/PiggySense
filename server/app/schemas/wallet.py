from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models.enums import WalletType
from app.schemas.common import Color, Icon, Money, Name, ORMModel, PatchModel


class WalletCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")  # current_balance can never be set by a client

    name: Name
    type: WalletType
    initial_balance: Money = Decimal("0")
    icon: Icon = "wallet"
    color: Color = "#EC7A92"


class WalletUpdate(PatchModel):
    name: Name | None = None
    type: WalletType | None = None
    initial_balance: Money | None = None
    icon: Icon | None = None
    color: Color | None = None


class WalletOut(ORMModel):
    id: int
    name: str
    type: WalletType
    initial_balance: Decimal
    current_balance: Decimal
    icon: str
    color: str
