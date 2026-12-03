from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class CategorySlice(BaseModel):
    category_id: int
    name: str
    color: str
    total: Decimal
    percent: Decimal


class CategoryBreakdown(BaseModel):
    month: int
    year: int
    total: Decimal
    items: list[CategorySlice]


class MonthFlow(BaseModel):
    month: date  # first day of the month
    income: Decimal
    expense: Decimal
    net: Decimal


class DayFlow(BaseModel):
    day: date
    income: Decimal
    expense: Decimal


class Cashflow(BaseModel):
    monthly: list[MonthFlow]
    daily: list[DayFlow]


class Merchant(BaseModel):
    name: str
    occurrences: int
    total: Decimal


class Leak(BaseModel):
    kind: Literal["frequent_small", "subscription"]
    title: str
    category_name: str
    occurrences: int
    total_in_window: Decimal
    average_amount: Decimal
    monthly_estimate: Decimal
    projected_yearly_cost: Decimal
    merchants: list[Merchant] = []


class LeakReport(BaseModel):
    window_days: int
    analysed_days: int
    max_small_amount: Decimal
    total_projected_yearly_cost: Decimal
    items: list[Leak]
