"""Read bank / e-wallet statements (CSV, XLSX) into clean rows. No database access."""

import csv
import io
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pandas as pd

from app.core.errors import InvalidInputError
from app.services.text import contains_word, normalize

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_ROWS = 1000
HEADER_SCAN_ROWS = 40
MAX_AMOUNT = Decimal("9999999999999.99")

# Checked in this order; a column is claimed by the first role that matches.
HEADER_ROLES = {
    "balance": ("so du", "balance"),
    "date": ("ngay", "date", "thoi gian", "time"),
    "debit": ("ghi no", "debit", "tien ra", "rut ra", "phat sinh no", "chi ra"),
    "credit": ("ghi co", "credit", "tien vao", "gui vao", "phat sinh co", "thu vao"),
    "reference": ("so but toan", "ma giao dich", "so tham chieu", "reference", "so ct", "ma gd"),
    "description": ("mo ta", "noi dung", "dien giai", "description", "chi tiet", "ghi chu"),
    "amount": ("so tien", "amount", "gia tri"),
    "direction": ("loai", "type", "no/co"),
}


@dataclass
class StatementRow:
    row_number: int  # 1-based line in the file, for error messages
    when: date
    amount: Decimal  # always positive
    incoming: bool
    description: str
    raw_description: str
    reference: str


@dataclass
class ParsedStatement:
    rows: list[StatementRow]
    skipped: list[tuple[int, str]]


def parse_money(value) -> Decimal | None:
    """'-55.000', '1,234,567.50', '+2.000.000 VND', 55000.0 -> Decimal (sign kept)."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        if value != value:  # NaN
            return None
        return Decimal(str(value))
    text = normalize(str(value)).replace("vnd", "").replace("dong", "")
    text = text.replace("₫", "").rstrip("d").replace(" ", "")
    negative = text.startswith("-") or text.endswith("-") or text.startswith("(")
    text = text.strip("+-()")
    if not re.fullmatch(r"\d[\d.,]*", text):
        return None
    separators = [char for char in text if char in ".,"]
    if separators:
        last = max(text.rfind("."), text.rfind(","))
        tail = len(text) - last - 1
        mixed = "." in separators and "," in separators
        is_decimal = tail in (1, 2) if mixed or len(separators) == 1 else False
        whole = text[:last] if is_decimal else text
        whole = whole.replace(".", "").replace(",", "")
        text = f"{whole}.{text[last + 1:]}" if is_decimal else whole
    try:
        amount = Decimal(text)
    except InvalidOperation:
        return None
    return -amount if negative else amount


def parse_date(value) -> date | None:
    if isinstance(value, datetime):
        return None if pd.isna(value) else value.date()
    if isinstance(value, date):
        return value
    text = str(value or "").strip()
    match = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if match:
        year, month, day = map(int, match.groups())
    else:
        match = re.match(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2}|\d{4})(?!\d)", text)
        if not match:
            return None
        day, month, year = map(int, match.groups())  # Vietnamese order
        year += 2000 if year < 100 else 0
    try:
        parsed = date(year, month, day)
    except ValueError:
        return None
    return parsed if 2000 <= parsed.year <= 2100 else None


NOISE_PATTERNS = (
    r"\b(MBVCB|IBVCB|VCBPAY|SMLVCB)[.\-:]?[\w.]*?(?=\s|$|\.(?=[A-Za-z]))",
    r"\bMOMO[\-.:_]?(CASHIN|CASHOUT)?[\-.:_]?\d{4,}[\-.:_\d]*",
    r"\b(FT|TF|REF|TRACE|MGD|GD|CT)[\s:.#\-]*\d{6,}\w*",
    r"\bma\s*(gd|giao dich)\s*[:#]?\s*\w+",
    r"\b\d{8,}\b",
    r"\b\d{6}\.\d{6}\b",
)


def clean_description(raw: str) -> str:
    """Strip bank trace codes and separators, keeping the human-readable part."""
    text = " ".join(str(raw or "").split())
    has_momo = re.search(r"\bMOMO", text, re.IGNORECASE) is not None
    for pattern in NOISE_PATTERNS:
        text = re.sub(pattern, " ", text, flags=re.IGNORECASE)
    text = re.sub(r"[_;|*]+|\.{2,}|(?<=\s)[.\-:]+(?=\s|$)", " ", text)
    # Separators between words become spaces; domains such as "netflix.com" stay whole.
    text = re.sub(r"(?<=[A-Za-zÀ-ỹ])[.\-](?!(?:com|vn|net)\b)(?=[A-Za-zÀ-ỹ])", " ", text, flags=re.I)
    text = " ".join(text.split()).strip(" .-:,/")
    if has_momo and not contains_word(normalize(text), "momo"):
        text = f"MoMo {text}".strip()
    if text.isupper():
        text = text.capitalize()
    return text[:500] or "Giao dịch sao kê"


def _read_table(filename: str, content: bytes) -> list[list]:
    name = filename.lower()
    try:
        if name.endswith(".xlsx"):
            frame = pd.read_excel(
                io.BytesIO(content),
                header=None,
                dtype=object,
                engine="openpyxl",
                nrows=MAX_ROWS + HEADER_SCAN_ROWS + 1,
            )
        elif name.endswith(".csv"):
            text = _decode(content)
            sample = text[:5000]
            delimiter = max(",;\t", key=sample.count)
            width = max((len(row) for row in csv.reader(io.StringIO(text), delimiter=delimiter)),
                        default=0)
            if width == 0:
                raise InvalidInputError("File không có dữ liệu")
            frame = pd.read_csv(
                io.StringIO(text),
                sep=delimiter,
                header=None,
                names=range(width),
                dtype=str,
                engine="python",
                skip_blank_lines=False,
                keep_default_na=False,
            )
        else:
            raise InvalidInputError("Chỉ hỗ trợ file .csv hoặc .xlsx")
    except InvalidInputError:
        raise
    except Exception as error:
        raise InvalidInputError("Không đọc được file, hãy kiểm tra định dạng") from error
    frame = frame.astype(object).where(pd.notna(frame), None)
    return frame.values.tolist()


def _decode(content: bytes) -> str:
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return content.decode("utf-16")
    for encoding in ("utf-8-sig", "cp1258"):
        try:
            return content.decode(encoding)
        except UnicodeDecodeError:
            continue
    return content.decode("latin-1")


def _header_columns(row: list) -> dict[str, int]:
    columns: dict[str, int] = {}
    for index, cell in enumerate(row):
        label = normalize(str(cell or ""))
        if not label or len(label) > 60:
            continue
        for role, keywords in HEADER_ROLES.items():
            if any(contains_word(label, keyword) for keyword in keywords):
                columns.setdefault(role, index)
                break
    return columns


def _find_header(table: list[list]) -> tuple[int, dict[str, int]]:
    for index, row in enumerate(table[:HEADER_SCAN_ROWS]):
        columns = _header_columns(row)
        if "date" in columns and ({"amount", "debit", "credit"} & columns.keys()):
            return index, columns
    raise InvalidInputError(
        "Không tìm thấy dòng tiêu đề. File cần có cột Ngày và Số tiền (hoặc Ghi nợ / Ghi có)"
    )


def _signed_amount(cell, columns: dict[str, int]) -> Decimal | None:
    debit = parse_money(cell("debit"))
    credit = parse_money(cell("credit"))
    if debit:
        return -abs(debit)
    if credit:
        return abs(credit)
    amount = parse_money(cell("amount"))
    if amount is None:
        return None
    direction = normalize(str(cell("direction") or ""))
    if any(contains_word(direction, word) for word in ("no", "debit", "chi", "tien ra", "-")):
        return -abs(amount)
    return amount


def parse_statement(filename: str, content: bytes) -> ParsedStatement:
    if len(content) > MAX_FILE_BYTES:
        raise InvalidInputError("File tối đa 5 MB")
    table = _read_table(filename, content)
    header_index, columns = _find_header(table)
    body = table[header_index + 1 :]
    if len(body) > MAX_ROWS:
        raise InvalidInputError(f"Mỗi lần nhập tối đa {MAX_ROWS} dòng")

    rows: list[StatementRow] = []
    skipped: list[tuple[int, str]] = []
    for offset, values in enumerate(body):
        number = header_index + offset + 2
        if all(value in (None, "") for value in values):
            continue

        def cell(role: str, values=values):
            index = columns.get(role)
            return values[index] if index is not None and index < len(values) else None

        when = parse_date(cell("date"))
        if when is None:
            skipped.append((number, "Không có ngày hợp lệ"))
            continue
        signed = _signed_amount(cell, columns)
        if signed is None or signed == 0 or abs(signed) > MAX_AMOUNT:
            skipped.append((number, "Không có số tiền hợp lệ"))
            continue
        raw = " ".join(str(cell("description") or "").split())[:1000]
        rows.append(
            StatementRow(
                row_number=number,
                when=when,
                amount=abs(signed).quantize(Decimal("0.01")),
                incoming=signed > 0,
                description=clean_description(raw),
                raw_description=raw,
                reference=str(cell("reference") or "").strip()[:100],
            )
        )
    if not rows:
        raise InvalidInputError("Không đọc được giao dịch nào trong file")
    return ParsedStatement(rows=rows, skipped=skipped)
