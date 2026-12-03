from enum import StrEnum


class WalletType(StrEnum):
    CASH = "cash"
    BANK = "bank"
    E_WALLET = "e_wallet"
    CREDIT = "credit"


# Money that can be spent today. Credit lines are debt, not liquidity.
LIQUID_WALLET_TYPES = (WalletType.CASH, WalletType.BANK, WalletType.E_WALLET)


class CategoryType(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"


class TransactionType(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class MascotMood(StrEnum):
    HAPPY = "happy"
    WORRIED = "worried"
    CRYING = "crying"
