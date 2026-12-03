"""Turn parsed statement rows into a preview (read-only), then commit it atomically."""

import hashlib
from collections import Counter
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, InvalidInputError, NotFoundError
from app.models import Category, RecurringBill, Transaction, Wallet
from app.models.enums import CategoryType, TransactionType, WalletType
from app.schemas.statement import (
    ImportCommit,
    ImportPreview,
    ImportResult,
    PreviewRow,
    SkippedRow,
)
from app.schemas.transaction import TransactionCreate, TransactionData
from app.services.accounting import add_transaction, balance_effects, lock_wallets, wallet_ids_of
from app.services.categories import visible_to
from app.services.statement_parser import ParsedStatement, StatementRow, parse_statement
from app.services.text import contains_word, format_vnd, normalize

# Category name -> keywords found in statement descriptions (accent-free). A rule applies when
# the user can see a category of that name, whether built in or their own.
EXPENSE_RULES = {
    "Phí giao hàng": ("phi ship", "phi giao hang", "ahamove"),
    "Cà phê & Trà sữa": ("highlands", "phuc long", "coffee", "ca phe", "cafe", "tra sua",
                         "gong cha", "starbucks", "katinat", "phe la"),
    # Bare "com"/"pho" are avoided: they match "netflix.com" and "thanh pho".
    "Ăn uống": ("shopeefood", "grabfood", "befood", "an trua", "an toi", "an sang", "com tam",
                "com trua", "an com", "pho bo", "an pho", "bun", "pizza", "kfc", "lotteria",
                "jollibee", "nha hang", "quan an"),
    "Đi chợ & Siêu thị": ("winmart", "coopmart", "co.opmart", "bach hoa xanh", "lotte mart",
                          "aeon", "sieu thi", "circle k", "gs25", "ministop"),
    "Đi lại": ("grab", "gojek", "xanh sm", "petrolimex", "xang", "gui xe", "vetc", "epass",
               "ve xe", "ve may bay", "vietjet", "vietnam airlines"),
    "Mua sắm": ("shopee", "lazada", "tiki", "tiktok shop", "uniqlo", "zara", "the gioi di dong",
                "dien may xanh"),
    "Đăng ký dịch vụ": ("netflix", "spotify", "youtube premium", "icloud", "google one",
                        "chatgpt", "apple.com", "canva"),
    "Hóa đơn & Tiện ích": ("tien dien", "tien nuoc", "dien nuoc", "evn", "internet", "fpt telecom",
                           "viettel", "vnpt", "mobifone", "nap dien thoai", "cuoc"),
    "Nhà ở": ("thue nha", "tien nha", "thue phong", "tien phong", "phong tro", "chung cu"),
    "Giải trí": ("cgv", "lotte cinema", "galaxy cinema", "game", "steam", "karaoke"),
    "Sức khỏe": ("nha thuoc", "pharmacity", "long chau", "benh vien", "phong kham", "gym"),
    "Giáo dục": ("hoc phi", "khoa hoc", "udemy", "sach", "fahasa"),
}
INCOME_RULES = {
    "Lương": ("luong", "salary", "payroll"),
    "Thưởng": ("tien thuong", "thuong thang", "thuong tet", "bonus"),
    "Làm thêm": ("freelance", "du an", "cong tac vien", "hoa hong"),
    "Đầu tư & Lãi": ("lai tien gui", "tra lai", "interest", "co tuc"),
}
E_WALLET_BRANDS = ("momo", "zalopay", "viettel money", "shopeepay", "vnpay")
CASH_KEYWORDS = ("rut tien", "atm", "nop tien mat", "rut tien mat")
CREDIT_KEYWORDS = ("thanh toan the tin dung", "tt the tin dung", "tra no the")
TRANSFER_WORDS = ("chuyen", "chuyen khoan", "nap", "rut", "ck", "cashin", "cashout", "transfer")
BANK_ALIASES = {"vietcombank": ("vcb",), "techcombank": ("tcb",), "vietinbank": ("ctg",),
                "mbbank": ("mb bank",), "bidv": ("bidv",), "acb": ("acb",)}
TRANSFER_DAYS = 2


def _has(text: str, words) -> bool:
    return any(contains_word(text, word) for word in words)


def suggest_category(text: str, incoming: bool) -> str | None:
    rules = INCOME_RULES if incoming else EXPENSE_RULES
    for name, keywords in rules.items():
        if _has(text, keywords):
            return name
    return None


def find_counterpart(text: str, source: Wallet, wallets: list[Wallet]) -> Wallet | None:
    """Another wallet of this user that the statement line seems to point at."""
    others = [w for w in wallets if w.id != source.id]
    for wallet in others:
        name = normalize(wallet.name)
        aliases = [name, *BANK_ALIASES.get(name.replace(" ", ""), ())]
        aliases += [brand for brand in E_WALLET_BRANDS if contains_word(name, brand)]
        if wallet.type != WalletType.CASH and _has(text, aliases):
            return wallet
    if _has(text, CREDIT_KEYWORDS):
        return next((w for w in others if w.type == WalletType.CREDIT), None)
    if source.type != WalletType.CASH and _has(text, CASH_KEYWORDS):
        return next((w for w in others if w.type == WalletType.CASH), None)
    return None


def fingerprint(wallet_id: int, row: StatementRow, occurrence: int) -> str:
    signed = row.amount if row.incoming else -row.amount
    key = (f"{wallet_id}|{row.when.isoformat()}|{signed}|{normalize(row.raw_description)}"
           f"|{row.reference}|{occurrence}")
    return hashlib.sha256(key.encode()).hexdigest()


def _imported_fingerprints(db: Session, user_id: int, prints: list[str]) -> set[str]:
    column = Transaction.raw_metadata["fingerprint"].astext
    return set(
        db.scalars(select(column).where(Transaction.user_id == user_id, column.in_(prints)))
    )


class PreviewContext:
    def __init__(self, db: Session, user_id: int, wallet_id: int, parsed: ParsedStatement):
        self.wallets = list(db.scalars(select(Wallet).where(Wallet.user_id == user_id)))
        self.wallet = next((w for w in self.wallets if w.id == wallet_id), None)
        if self.wallet is None:
            raise NotFoundError("Không tìm thấy ví")
        categories = list(db.scalars(select(Category).where(visible_to(user_id))))
        self.category_ids = {(c.name, c.type): c.id for c in categories}
        self.bills = list(
            db.scalars(
                select(RecurringBill).where(
                    RecurringBill.user_id == user_id, RecurringBill.is_active
                )
            )
        )
        margin = timedelta(days=TRANSFER_DAYS)
        first = min(row.when for row in parsed.rows)
        last = max(row.when for row in parsed.rows)
        self.existing = list(
            db.scalars(
                select(Transaction).where(
                    Transaction.user_id == user_id,
                    Transaction.transaction_date.between(
                        first.replace(day=1) - margin, last + timedelta(days=31)
                    ),
                )
            )
        )
        # What the user chose before for the same description wins over keyword rules.
        history = db.execute(
            select(Transaction.note, Transaction.type, Transaction.category_id)
            .where(
                Transaction.user_id == user_id,
                Transaction.category_id.is_not(None),
                Transaction.note.is_not(None),
            )
            .order_by(Transaction.id)
        )
        self.history = {(normalize(note), type_): category for note, type_, category in history}
        self.used: set[int] = set()
        self.paid_bills = {
            (t.recurring_bill_id, t.transaction_date.year, t.transaction_date.month)
            for t in self.existing
            if t.recurring_bill_id
        }

    def claim(self, row: StatementRow, predicate) -> Transaction | None:
        """First unclaimed existing record with the same amount, near the date."""
        for tx in self.existing:
            if (
                tx.id not in self.used
                and tx.amount == row.amount
                and abs((tx.transaction_date - row.when).days) <= TRANSFER_DAYS
                and predicate(tx)
            ):
                self.used.add(tx.id)
                return tx
        return None


def _preview_row(ctx: PreviewContext, row: StatementRow, print_: str, seen: set[str]) -> PreviewRow:
    wallet = ctx.wallet
    text = normalize(f"{row.raw_description} {row.description}")
    type_ = TransactionType.INCOME if row.incoming else TransactionType.EXPENSE
    flags: list[str] = []
    messages: list[str] = []
    selected = True
    wallet_id, to_wallet_id, bill_id, replaces = wallet.id, None, None, None

    category_name = suggest_category(text, row.incoming)
    category_id = ctx.history.get((normalize(row.description), type_)) or ctx.category_ids.get(
        (category_name, type_)
    )

    counterpart = find_counterpart(text, wallet, ctx.wallets)
    # "MOMO SHOPEEFOOD" is a purchase through MoMo, not a top-up.
    if counterpart and category_name and not _has(text, TRANSFER_WORDS):
        counterpart = None

    def same_direction_transfer(tx):
        mine, theirs = (
            (tx.to_wallet_id, tx.wallet_id) if row.incoming else (tx.wallet_id, tx.to_wallet_id)
        )
        return (
            tx.type == TransactionType.TRANSFER
            and mine == wallet.id
            # "Top up MoMo" must not match a cash withdrawal of the same amount.
            and (counterpart is None or theirs == counterpart.id)
        )

    def same_record(tx):
        return tx.type == type_ and tx.wallet_id == wallet.id and tx.transaction_date == row.when

    opposite = TransactionType.EXPENSE if row.incoming else TransactionType.INCOME

    def mirror_record(tx):
        return (
            tx.type == opposite
            and tx.wallet_id != wallet.id
            and tx.recurring_bill_id is None
            and (counterpart is None or tx.wallet_id == counterpart.id)
        )

    if print_ in seen:
        flags.append("duplicate")
        messages.append("Dòng sao kê này đã được nhập trước đó")
        selected = False
    elif recorded := ctx.claim(row, same_direction_transfer):
        type_, category_id = TransactionType.TRANSFER, None
        wallet_id, to_wallet_id = recorded.wallet_id, recorded.to_wallet_id
        flags.append("already_recorded_transfer")
        messages.append("Khoản chuyển giữa các ví này đã được ghi, nhập nữa sẽ bị tính hai lần")
        selected = False
    elif ctx.claim(row, same_record):
        flags.append("possible_duplicate")
        messages.append("Đã có giao dịch cùng ngày, cùng số tiền trong ví này")
        selected = False
    else:
        mirror = None
        if counterpart or _has(text, TRANSFER_WORDS):
            mirror = ctx.claim(row, mirror_record)
        if mirror and counterpart is None:
            counterpart = next(w for w in ctx.wallets if w.id == mirror.wallet_id)
        if counterpart:
            type_ = TransactionType.TRANSFER
            category_id = None
            wallet_id, to_wallet_id = (
                (counterpart.id, wallet.id) if row.incoming else (wallet.id, counterpart.id)
            )
            flags.append("internal_transfer")
            messages.append(f"Có vẻ là chuyển tiền nội bộ với ví “{counterpart.name}”")
            if mirror:
                replaces = mirror.id
                flags.append("merge_existing")
                kind = "chi" if mirror.type == TransactionType.EXPENSE else "thu"
                messages.append(
                    f"Ví “{counterpart.name}” đã ghi khoản {kind} {format_vnd(mirror.amount)}; "
                    "chọn dòng này để gộp hai khoản thành một lần chuyển"
                )
                selected = False  # replacing a record needs an explicit tick

    if type_ != TransactionType.TRANSFER:
        if category_id is None:
            fallback = "Thu nhập khác" if row.incoming else "Chi phí khác"
            category_type = CategoryType.INCOME if row.incoming else CategoryType.EXPENSE
            category_id = ctx.category_ids.get((fallback, category_type))
            flags.append("needs_category")
        if type_ == TransactionType.EXPENSE and selected:
            bill = next(
                (
                    b
                    for b in ctx.bills
                    if (b.id, row.when.year, row.when.month) not in ctx.paid_bills
                    and (
                        contains_word(text, normalize(b.name))
                        or (b.amount == row.amount and b.category_id == category_id)
                    )
                ),
                None,
            )
            if bill:
                bill_id, category_id = bill.id, bill.category_id
                ctx.paid_bills.add((bill.id, row.when.year, row.when.month))
                flags = [f for f in flags if f != "needs_category"] + ["matches_bill"]
                messages.append(f"Khớp hóa đơn định kỳ “{bill.name}”")

    return PreviewRow(
        row_number=row.row_number,
        transaction_date=row.when,
        amount=row.amount,
        direction="in" if row.incoming else "out",
        description=row.description,
        raw_description=row.raw_description,
        reference=row.reference,
        type=type_,
        wallet_id=wallet_id,
        to_wallet_id=to_wallet_id,
        category_id=category_id,
        recurring_bill_id=bill_id,
        replaces_transaction_id=replaces,
        fingerprint=print_,
        selected=selected,
        flags=flags,
        messages=messages,
    )


def preview_import(
    db: Session, user_id: int, wallet_id: int, filename: str, content: bytes
) -> ImportPreview:
    """Reads the file and the ledger; writes nothing."""
    parsed = parse_statement(filename, content)
    occurrences: Counter = Counter()
    prints = []
    for row in parsed.rows:
        key = (row.when, row.amount, row.incoming, row.raw_description, row.reference)
        prints.append(fingerprint(wallet_id, row, occurrences[key]))
        occurrences[key] += 1

    with db.begin():
        ctx = PreviewContext(db, user_id, wallet_id, parsed)
        seen = _imported_fingerprints(db, user_id, prints)
        rows = [
            _preview_row(ctx, row, print_, seen)
            for row, print_ in zip(parsed.rows, prints, strict=True)
        ]
    zero = Decimal(0)
    return ImportPreview(
        filename=filename,
        wallet_id=wallet_id,
        rows=rows,
        skipped=[SkippedRow(row_number=n, reason=reason) for n, reason in parsed.skipped],
        total_in=sum((r.amount for r in rows if r.direction == "in"), zero),
        total_out=sum((r.amount for r in rows if r.direction == "out"), zero),
    )


def commit_import(db: Session, user_id: int, data: ImportCommit) -> ImportResult:
    """Every selected row, or none of them."""
    replaced_ids = [r.replaces_transaction_id for r in data.rows if r.replaces_transaction_id]
    if len(replaced_ids) != len(set(replaced_ids)):
        raise InvalidInputError("Một giao dịch cũ chỉ được gộp một lần")

    with db.begin():
        # Same lock order as everywhere else: transaction rows, then wallets by id.
        replaced = {
            tx.id: tx
            for tx in db.scalars(
                select(Transaction)
                .where(Transaction.user_id == user_id, Transaction.id.in_(replaced_ids))
                .order_by(Transaction.id)
                .with_for_update()
            )
        }
        wallet_ids = wallet_ids_of(data.rows)
        wallet_ids |= {w for tx in replaced.values() for w in balance_effects(tx)}
        wallets = lock_wallets(db, user_id, wallet_ids)
        # Checked after locking, so a double submit cannot import the same lines twice.
        seen = _imported_fingerprints(db, user_id, [r.fingerprint for r in data.rows])

        created = merged = duplicates = 0
        for row in data.rows:
            if row.fingerprint in seen:
                duplicates += 1
                continue
            seen.add(row.fingerprint)
            if row.replaces_transaction_id:
                old = replaced.get(row.replaces_transaction_id)
                if (
                    old is None
                    or old.type == TransactionType.TRANSFER
                    or row.type != TransactionType.TRANSFER
                    or old.amount != row.amount
                    or old.wallet_id not in (row.wallet_id, row.to_wallet_id)
                ):
                    raise ConflictError("Giao dịch cần gộp đã thay đổi, hãy xem trước lại file")
                for wallet_id, delta in balance_effects(old).items():
                    wallets[wallet_id].current_balance -= delta
                db.delete(old)
                merged += 1
            fields = row.model_dump(include=set(TransactionData.model_fields))
            add_transaction(
                db,
                user_id,
                TransactionCreate(
                    **fields,
                    raw_metadata={
                        "source": "statement",
                        "file": data.filename,
                        "raw_description": row.raw_description,
                        "fingerprint": row.fingerprint,
                    },
                ),
            )
            created += 1
        return ImportResult(created=created, merged=merged, skipped_duplicates=duplicates)
