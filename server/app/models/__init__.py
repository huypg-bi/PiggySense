"""Importing this package registers every table on Base.metadata."""

from app.models.base import Base
from app.models.budget import Budget
from app.models.category import Category
from app.models.recurring_bill import RecurringBill
from app.models.transaction import Transaction
from app.models.user import User
from app.models.wallet import Wallet

__all__ = ["Base", "Budget", "Category", "RecurringBill", "Transaction", "User", "Wallet"]
