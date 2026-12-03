from decimal import Decimal
from enum import StrEnum

from sqlalchemy import MetaData, Numeric
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# The only column type allowed for money. Never Float.
Money = Numeric(15, 2)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map = {Decimal: Money}
    # Fetch server-generated values on flush, since sessions never lazy-load after commit.
    __mapper_args__ = {"eager_defaults": True}


def values_sql(enum: type[StrEnum]) -> str:
    """Render an enum as a SQL list for CHECK constraints."""
    return ", ".join(f"'{member.value}'" for member in enum)
