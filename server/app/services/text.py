"""Small Vietnamese text and money helpers shared by services."""

import re
import unicodedata
from decimal import Decimal


def normalize(value: str) -> str:
    """Lowercase, accent-free, single-spaced: 'Phúc  Long' -> 'phuc long'."""
    text = unicodedata.normalize("NFD", value.lower().replace("đ", "d"))
    text = "".join(char for char in text if not unicodedata.combining(char))
    return " ".join(text.split())


def contains_word(haystack: str, needle: str) -> bool:
    """Whole-word match on already-normalized text."""
    return re.search(rf"(?<![a-z0-9]){re.escape(needle)}(?![a-z0-9])", haystack) is not None


def format_vnd(amount: Decimal) -> str:
    return f"{amount:,.0f}".replace(",", ".") + "₫"
