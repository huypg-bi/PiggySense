from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import Name, NonNegativeMoney, ORMModel, PatchModel


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: Name
    monthly_savings_target: NonNegativeMoney = Decimal("0")

    @field_validator("password")
    @classmethod
    def fits_bcrypt(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Mật khẩu quá dài (tối đa 72 byte)")
        return value


class UserUpdate(PatchModel):
    full_name: Name | None = None
    monthly_savings_target: NonNegativeMoney | None = None


class UserOut(ORMModel):
    id: int
    email: str
    full_name: str
    currency: str
    monthly_savings_target: Decimal
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
