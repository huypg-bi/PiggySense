"""Statement import, leak detector, charts, quick-log and coach. Gemini is always faked."""

import io
import json
from datetime import timedelta
from decimal import Decimal

import openpyxl
import pytest

from app.core.errors import ServiceUnavailableError
from app.services import ai_coach, quick_log
from app.services.statement_parser import clean_description, parse_date, parse_money
from tests.conftest import TODAY
from tests.test_accounting import assert_no_drift, transaction_count


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("55000", "55000"),
        ("-55.000", "-55000"),
        ("1,234,567", "1234567"),
        ("1.234.567,50", "1234567.50"),
        ("1,234,567.5", "1234567.5"),
        ("+2.000.000 VND", "2000000"),
        ("55.000đ", "55000"),
        ("(120,000)", "-120000"),
        (55000.0, "55000.0"),
        ("", None),
        ("abc", None),
    ],
)
def test_parse_money(raw, expected):
    assert parse_money(raw) == (None if expected is None else Decimal(expected))


def test_dates_are_read_day_first():
    assert parse_date("03/06/2026 14:22:05").isoformat() == "2026-06-03"
    assert parse_date("2026-06-03T10:00:00").isoformat() == "2026-06-03"
    assert parse_date("31/02/2026") is None


def test_bank_noise_is_removed():
    cleaned = clean_description("MBVCB.1234567890.987654.NGUYEN VAN A chuyen tien an trua")
    assert "MBVCB" not in cleaned and "1234567890" not in cleaned
    assert "chuyen tien an trua" in cleaned
    momo = clean_description("MOMO-CASHIN-0912345678-OQCH000123456 nap tien")
    assert momo.startswith("MoMo") and "0912345678" not in momo
    assert clean_description("NETFLIX.COM") == "Netflix.com"


STATEMENT = """SAO KÊ TÀI KHOẢN
Số tài khoản: 0123
Ngày giao dịch;Mã giao dịch;Số tiền ghi nợ;Số tiền ghi có;Số dư;Nội dung
01/06/2026;FT001;;18.000.000;33.000.000;Cong ty ABC tra LUONG thang 6
02/06/2026;FT002;55.000;;32.945.000;HIGHLANDS COFFEE 123456789012
03/06/2026;FT003;2.000.000;;30.945.000;Nap tien vi MOMO
04/06/2026;FT004;260.000;;30.685.000;NETFLIX.COM
05/06/2026;FT005;55.000;;30.630.000;HIGHLANDS COFFEE
05/06/2026;FT005;55.000;;30.575.000;HIGHLANDS COFFEE
Tổng cộng;;;;;
"""


def upload(api, wallet, content: bytes, name="saoke.csv"):
    return api.post(
        "/transactions/import-csv",
        data={"wallet_id": str(wallet)},
        files={"file": (name, content, "application/octet-stream")},
    )


def commit(api, preview, rows=None):
    rows = [r for r in preview["rows"] if r["selected"]] if rows is None else rows
    keys = (
        "type", "wallet_id", "to_wallet_id", "category_id", "recurring_bill_id", "amount",
        "transaction_date", "fingerprint", "raw_description", "replaces_transaction_id",
    )
    payload = [{**{k: r[k] for k in keys}, "note": r["description"]} for r in rows]
    return api.post(
        "/transactions/import-csv/commit", json={"filename": preview["filename"], "rows": payload}
    )


def test_statement_preview_then_commit(api):
    bank = api.wallet("Vietcombank", "bank", "15000000")
    momo = api.wallet("MoMo", "e_wallet", "0")
    # Keyword rules also apply to categories the user created under the same name.
    api.category("Cà phê & Trà sữa")
    api.category("Đăng ký dịch vụ")
    response = upload(api, bank, STATEMENT.encode("utf-8-sig"))
    assert response.status_code == 200, response.text
    preview = response.json()

    assert transaction_count() == 0  # preview writes nothing
    rows = preview["rows"]
    assert len(rows) == 6
    assert preview["skipped"][0]["reason"] == "Không có ngày hợp lệ"
    salary, coffee, topup, netflix = rows[:4]
    assert salary["type"] == "income" and salary["category_id"] == api.categories["Lương"]
    assert coffee["category_id"] == api.categories["Cà phê & Trà sữa"]
    assert (topup["type"], topup["wallet_id"], topup["to_wallet_id"]) == ("transfer", bank, momo)
    assert "internal_transfer" in topup["flags"] and topup["category_id"] is None
    assert netflix["category_id"] == api.categories["Đăng ký dịch vụ"]
    assert rows[4]["fingerprint"] != rows[5]["fingerprint"]  # two real, identical purchases

    result = commit(api, preview)
    assert result.status_code == 201, result.text
    assert result.json() == {"created": 6, "merged": 0, "skipped_duplicates": 0}
    assert api.balance(momo) == 2_000_000
    assert api.balance(bank) == 15_000_000 + 18_000_000 - 55_000 * 3 - 2_000_000 - 260_000

    # Same file again: everything is recognised, and a forced re-commit changes nothing.
    again = upload(api, bank, STATEMENT.encode()).json()
    assert all("duplicate" in r["flags"] and not r["selected"] for r in again["rows"])
    assert commit(api, preview).json()["skipped_duplicates"] == 6
    assert transaction_count() == 6
    assert_no_drift()


def test_other_side_of_a_transfer_is_not_counted_twice(api):
    bank = api.wallet("Vietcombank", "bank", "15000000")
    momo = api.wallet("MoMo", "e_wallet", "0")
    api.transfer(bank, momo, "2000000", transaction_date="2026-06-03")

    momo_file = "Ngày,Số tiền,Nội dung\n03/06/2026,+2000000,Nap tien tu Vietcombank\n"
    row = upload(api, momo, momo_file.encode()).json()["rows"][0]
    assert row["flags"] == ["already_recorded_transfer"] and not row["selected"]
    assert (row["type"], row["wallet_id"], row["to_wallet_id"]) == ("transfer", bank, momo)


def test_same_amount_transfer_to_another_wallet_is_not_a_match(api):
    bank = api.wallet("Vietcombank", "bank", "15000000")
    cash, momo = api.wallet("Tiền mặt"), api.wallet("MoMo", "e_wallet", "0")
    api.transfer(bank, cash, "2000000", transaction_date="2026-06-02")

    content = "Ngày,Số tiền,Nội dung\n01/06/2026,-2000000,Nap tien vi MOMO\n"
    row = upload(api, bank, content.encode()).json()["rows"][0]
    assert row["flags"] == ["internal_transfer"] and row["selected"]
    assert (row["wallet_id"], row["to_wallet_id"]) == (bank, momo)


def test_one_sided_record_can_be_merged_into_a_transfer(api):
    bank = api.wallet("Vietcombank", "bank", "15000000")
    momo = api.wallet("MoMo", "e_wallet", "0")
    income = api.income(momo, "2000000", transaction_date="2026-06-03").json()

    bank_file = "Ngày,Số tiền,Nội dung\n03/06/2026,-2000000,Chuyen tien nap vi MOMO\n"
    preview = upload(api, bank, bank_file.encode()).json()
    row = preview["rows"][0]
    assert row["replaces_transaction_id"] == income["id"] and not row["selected"]

    assert commit(api, preview, [row]).json() == {"created": 1, "merged": 1, "skipped_duplicates": 0}
    assert (api.balance(bank), api.balance(momo)) == (13_000_000, 2_000_000)
    assert transaction_count() == 1
    assert_no_drift()


def test_commit_is_all_or_nothing(api):
    bank = api.wallet("Bank", "bank", "1000000")
    content = "Ngày,Số tiền,Nội dung\n01/06/2026,-1000,a\n02/06/2026,-2000,b\n"
    preview = upload(api, bank, content.encode()).json()
    preview["rows"][1]["category_id"] = 999999
    assert commit(api, preview).status_code == 404
    assert transaction_count() == 0 and api.balance(bank) == 1_000_000


def test_xlsx_statement_and_bad_files(api):
    bank = api.wallet("Bank", "bank")
    api.category("Sức khỏe")
    book = openpyxl.Workbook()
    book.active.append(["Date", "Description", "Amount"])
    book.active.append([TODAY, "Pharmacity", -125000])
    buffer = io.BytesIO()
    book.save(buffer)
    row = upload(api, bank, buffer.getvalue(), "a.xlsx").json()["rows"][0]
    assert Decimal(row["amount"]) == 125000 and row["category_id"] == api.categories["Sức khỏe"]

    assert upload(api, bank, b"abc", "a.pdf").status_code == 422
    assert upload(api, bank, b"x,y\n1,2\n").status_code == 422
    assert upload(api, bank, b"not a zip", "a.xlsx").status_code == 422
    assert upload(api, 999999, buffer.getvalue(), "a.xlsx").status_code == 404


def test_batch_is_atomic(api):
    cash = api.wallet()
    good = {"type": "expense", "wallet_id": cash, "category_id": api.categories["Ăn uống"],
            "amount": "1000"}
    assert api.post("/transactions/batch", json=[good, {**good, "category_id": 999999}]).status_code == 404
    assert transaction_count() == 0
    assert api.post("/transactions/batch", json=[good, good]).status_code == 201
    assert api.balance(cash) == 998_000


def test_charts_and_leaks(api):
    cash = api.wallet(initial="50000000")
    api.category("Cà phê & Trà sữa")
    api.category("Giải trí")
    for offset in range(0, 60, 3):  # 20 coffees of 40k
        day = (TODAY - timedelta(days=offset)).isoformat()
        api.expense(cash, "40000", "Cà phê & Trà sữa", transaction_date=day, note="Highlands")
    for month in (4, 5, 6):
        api.expense(cash, "260000", "Giải trí", transaction_date=f"2026-0{month}-02", note="Netflix")
    for offset in range(8):  # essentials are not leaks
        api.expense(cash, "40000", transaction_date=(TODAY - timedelta(days=offset)).isoformat())
    api.income(cash, "10000000", transaction_date="2026-06-01")

    breakdown = api.get("/analytics/category-breakdown").json()
    assert sum(Decimal(i["total"]) for i in breakdown["items"]) == Decimal(breakdown["total"])

    folded = api.get("/analytics/category-breakdown", params={"top": 1}).json()
    assert [i["category_id"] == 0 for i in folded["items"]] == [False, True]
    assert sum(Decimal(i["total"]) for i in folded["items"]) == Decimal(folded["total"])

    flow = api.get("/analytics/cashflow").json()
    assert len(flow["monthly"]) == 6 and len(flow["daily"]) == 30
    assert Decimal(flow["monthly"][-1]["income"]) == 10_000_000

    report = api.get("/analytics/leaks").json()
    by_kind = {item["kind"]: item for item in report["items"]}
    coffee = by_kind["frequent_small"]
    assert coffee["category_name"] == "Cà phê & Trà sữa" and coffee["occurrences"] == 20
    assert report["analysed_days"] == 71  # since 02/04
    assert Decimal(coffee["projected_yearly_cost"]) == round(Decimal(800000) * 365 / 71)
    assert by_kind["subscription"]["title"] == "Netflix"
    assert Decimal(by_kind["subscription"]["projected_yearly_cost"]) == 3_120_000
    assert len(report["items"]) == 2


def test_a_well_known_service_bill_is_a_subscription_in_any_category(api):
    cash = api.wallet(initial="50000000")
    for name in ("Netflix", "Tiền điện"):
        bill = {"name": name, "amount": "260000", "due_day": 5, "wallet_id": cash,
                "category_id": api.categories["Hóa đơn & Tiện ích"]}
        assert api.post("/recurring-bills", json=bill).status_code == 201

    items = api.get("/analytics/leaks").json()["items"]
    assert [(i["kind"], i["title"]) for i in items] == [("subscription", "Netflix")]


def test_without_a_matching_category_the_row_asks_for_one(api):
    bank = api.wallet("Bank", "bank", "1000000")
    content = "Ngày,Số tiền,Nội dung\n01/06/2026,-55000,HIGHLANDS COFFEE\n"
    row = upload(api, bank, content.encode()).json()["rows"][0]
    assert row["category_id"] == api.categories["Chi phí khác"]
    assert row["flags"] == ["needs_category"]


def fake_extraction(**overrides):
    data = {
        "is_transaction": True, "amount": "55000", "type": "expense", "category": "Ăn uống",
        "wallet": "momo", "to_wallet": "", "transaction_date": TODAY.isoformat(),
        "note": "Bún bò", "splits": [],
    }
    return quick_log.Extraction(**{**data, **overrides})


def test_quick_log_prefills_without_saving(api, monkeypatch):
    api.wallet("Tiền mặt")
    momo = api.wallet("Ví MoMo", "e_wallet")
    monkeypatch.setattr(quick_log, "generate_structured", lambda *a, **k: fake_extraction())

    response = api.post("/ai/quick-log", data={"text": "trưa ăn bún bò 55k ví momo"})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["draft"]["wallet_id"] == momo
    assert data["draft"]["category_id"] == api.categories["Ăn uống"]
    assert data["warnings"] == [] and data["splits"] == []
    assert transaction_count() == 0

    # The draft is accepted as-is by the normal create endpoint.
    assert api.post("/transactions", json=data["draft"]).status_code == 201
    assert api.balance(momo) == 945_000


def test_quick_log_never_trusts_the_model(api, monkeypatch):
    cash = api.wallet("Tiền mặt")
    bad = fake_extraction(
        amount="-5", wallet="Ngân hàng lạ", category="Bịa", transaction_date="2031-01-01",
        splits=[
            {"category": "Ăn uống", "amount": "10000", "note": "a"},
            {"category": "Mua sắm", "amount": "20000", "note": "b"},
        ],
    )
    monkeypatch.setattr(quick_log, "generate_structured", lambda *a, **k: bad)
    data = api.post("/ai/quick-log", data={"text": "x"}).json()
    assert data["amount"] is None and data["draft"]["wallet_id"] == cash
    assert data["draft"]["category_id"] == api.categories["Chi phí khác"]
    assert data["transaction_date"] == TODAY.isoformat()
    assert Decimal(data["splits_total"]) == 30_000 and len(data["splits"]) == 2
    assert len(data["warnings"]) == 4


def test_quick_log_input_checks(api):
    api.wallet()
    assert api.post("/ai/quick-log", data={}).status_code == 422
    fake = {"image": ("a.png", b"<html>", "image/png")}
    assert api.post("/ai/quick-log", files=fake).status_code == 422


def test_coach_uses_database_figures_and_survives_ai_outage(api, monkeypatch):
    cash = api.wallet(initial="50000000")
    api.income(cash, "1", transaction_date="2026-01-01")  # a user with full history
    for week in range(1, 5):
        day = (TODAY - timedelta(days=7 * week)).isoformat()
        api.expense(cash, "100000", "Mua sắm", transaction_date=day)
    api.expense(cash, "600000", "Mua sắm")
    seen = {}

    def fake(instruction, contents, schema, temperature=0.1):
        seen["facts"] = json.loads(contents[0])
        seen["instruction"] = instruction
        return ai_coach.Narrative(headline="h", feedback=["f"], tips=["t"])

    monkeypatch.setattr(ai_coach, "generate_structured", fake)
    data = api.get("/ai/weekly-coach", params={"tone": "roast"}).json()
    assert data["ai_generated"] and data["headline"] == "h"
    assert "khịa" in seen["instruction"]
    assert seen["facts"]["tong_chi_tuan"] == "600.000₫"
    assert Decimal(data["stats"]["weekly_average_expense"]) == 100_000
    assert data["stats"]["categories"][0]["is_anomaly"]

    def down(*args, **kwargs):
        raise ServiceUnavailableError("down")

    monkeypatch.setattr(ai_coach, "generate_structured", down)
    data = api.get("/ai/weekly-coach").json()
    assert not data["ai_generated"] and "600.000₫" in data["headline"]
    assert api.get("/ai/weekly-coach", params={"tone": "x"}).status_code == 422
