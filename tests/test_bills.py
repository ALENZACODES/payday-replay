"""Bill import: CSV and text parsing, recurring detection and merging into a scenario. Made up data only."""
import json
from pathlib import Path

import pytest

from api import add_bills, find_bills, load_save, run_add_bills, run_bills
from bills import find_dates, parse_amount, payee_key

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture
def csv_text():
    return (FIX / "bank-sample.csv").read_text()


@pytest.fixture
def sample():
    return json.loads((Path(__file__).parent.parent / "docs" / "sample.json").read_text())


def by_name(out):
    return {b["name"]: b for b in out["bills"]}


# ---------- amounts, dates, payees ----------

@pytest.mark.parametrize("text,cents", [
    ("-1,450.00", -145000), ("(45.10)", -4510), ("$12.00", 1200), ("45.00-", -4500),
    ("12.5", 1250), ("88.50 DR", -8850), ("30.00 CR", 3000), ("abc", None), ("", None), ("1e5", None),
])
def test_parse_amount(text, cents):
    assert parse_amount(text) == cents


def test_find_dates_formats():
    assert find_dates("2026-03-09")[:3] == (3, 9, 2026)
    assert find_dates("03/09/2026")[:3] == (3, 9, 2026)
    assert find_dates("13/03/2026")[:3] == (3, 13, 2026)
    assert find_dates("Mar 9, 2026")[:3] == (3, 9, 2026)
    assert find_dates("9 Mar 2026")[:3] == (3, 9, 2026)
    assert find_dates("2026-02-31") is None
    assert find_dates("no date here") is None


def test_payee_key_drops_noise():
    assert payee_key("POS PURCHASE GREENFIELD GROCERS #123") == "GREENFIELD GROCERS"
    assert payee_key("PRE-AUTH PAYMENT ELMWOOD PROPERTY RENT 8812") == "ELMWOOD PROPERTY RENT"


# ---------- CSV ----------

def test_csv_finds_the_monthly_bills(csv_text):
    out = find_bills(csv_text, "csv")
    assert out["ok"]
    names = by_name(out)
    rent = names["Elmwood Property Rent"]
    assert (rent["amount"], rent["day"], rent["confidence"]) == ("1450.00", 1, "high")
    assert names["Brightwave Wireless"]["amount"] == "65.00" and names["Brightwave Wireless"]["day"] == 15
    assert names["Maple Mutual Insurance"]["confidence"] == "high"


def test_csv_variable_utility_is_medium_with_the_middle_amount(csv_text):
    hydro = by_name(find_bills(csv_text, "csv"))["Northlight Hydro"]
    assert hydro["confidence"] == "medium" and hydro["day"] == 8
    assert hydro["amount"] == "110.71"   # median of 112.40, 98.15, 121.87, 109.02


def test_csv_leaves_out_income_and_ordinary_spending(csv_text):
    names = by_name(find_bills(csv_text, "csv"))
    assert not any("Payroll" in n or "Cafe" in n or "Grocers" in n or "Bookshop" in n for n in names)


def test_csv_single_keyword_charge_is_low_confidence(csv_text):
    fee = by_name(find_bills(csv_text, "csv"))["Annual Fee Card"]
    assert fee["confidence"] == "low" and fee["count"] == 1


def test_csv_without_header_and_semicolons():
    text = "\n".join(f"2026-{m:02d}-05;PHONE PLAN NORTHCOM;-55,00" for m in (1, 2, 3)).replace(",00", ".00")
    out = find_bills(text, "csv")
    assert out["ok"] and out["bills"][0]["amount"] == "55.00" and out["bills"][0]["day"] == 5
    assert any("header" in n for n in out["notes"])


def test_csv_single_amount_column_all_positive_is_treated_as_charges():
    text = "Date,Payee,Amount\n" + "\n".join(f"2026-{m:02d}-20,COMMUNITY GYM,30.00" for m in (4, 5, 6))
    out = find_bills(text, "csv")
    assert out["ok"] and out["bills"][0]["amount"] == "30.00"
    assert any("positive" in n for n in out["notes"])


def test_csv_day_first_dates_are_read_from_the_file():
    text = "Date,Description,Amount\n" + "\n".join(f"{d}/{m:02d}/2026,INTERNET BRIGHTWAVE,-70.00" for d, m in ((13, 1), (13, 2), (13, 3)))
    out = find_bills(text, "csv")
    assert out["ok"] and out["bills"][0]["day"] == 13


# ---------- text from PDF or photo ----------

def test_text_lines_find_the_same_bills():
    out = find_bills((FIX / "statement-lines.txt").read_text(), "text")
    assert out["ok"]
    names = by_name(out)
    assert names["Rent Elmwood Property"]["amount"] == "1450.00"
    assert names["Brightwave Wireless"]["day"] == 15
    assert all(b["confidence"] == "medium" for b in out["bills"])   # only two months of lines
    assert not any("Balance" in n for n in names)


def test_single_invoice_text():
    text = "NORTHLIGHT HYDRO\nAccount 000-111\nAmount due: $96.40\nDue date: Jan 18, 2027\n"
    out = find_bills(text, "text")
    assert out["ok"] and out["bills"][0]["amount"] == "96.40" and out["bills"][0]["day"] == 18
    assert out["bills"][0]["confidence"] == "low"


# ---------- bad input ----------

@pytest.mark.parametrize("text,kind", [
    ("", "csv"), ("   \n  ", "csv"), ("just words\nno numbers", "csv"), ("a,b,c\n1,2,3", "csv"),
    ("hello there", "text"), ("\x00\x01\x02", "text"), ("Date,Description,Amount\n", "csv"),
])
def test_bad_files_fail_with_a_message(text, kind):
    out = find_bills(text, kind)
    assert out["ok"] is False and out["errors"] and all(isinstance(e, str) for e in out["errors"])


def test_run_bills_never_raises():
    assert json.loads(run_bills(None, "csv"))["ok"] is False
    assert json.loads(run_bills("x" * 3_000_000, "text"))["ok"] is False


# ---------- merging into a scenario ----------

def picked(out, *names):
    return [{"label": b["name"], "amount": b["amount"], "day": b["day"]} for b in out["bills"] if b["name"] in names]


def test_add_bills_merges_and_validates(sample, csv_text):
    out = find_bills(csv_text, "csv")
    res = add_bills(json.dumps(sample), json.dumps(picked(out, "Elmwood Property Rent", "Brightwave Wireless")))
    assert res["ok"] and res["added"] == 2
    labels = [t["label"] for t in res["scenario"]["transactions"]]
    assert labels[-2:] == ["Elmwood Property Rent", "Brightwave Wireless"]
    new = [t for t in res["scenario"]["transactions"] if t["id"].startswith("bill")]
    assert [t["amount"] for t in new] == ["-1450.00", "-65.00"] and all(t["kind"] == "fixed" for t in new)
    assert len(res["scenario"]["transactions"]) == len(sample["transactions"]) + 2
    assert "baseline" in res   # the merged month was analysed by the engine


def test_add_bills_result_matches_a_save_file_load(sample, csv_text):
    out = find_bills(csv_text, "csv")
    res = add_bills(json.dumps(sample), json.dumps(picked(out, "Northlight Hydro")))
    again = load_save(json.dumps(res["scenario"]))
    assert again["ok"] and again["worst_before"] == res["worst_before"]


def test_add_bills_skips_duplicates(sample):
    existing = sample["transactions"][0]
    bill = [{"label": existing["label"], "amount": existing["amount"].lstrip("-"), "day": existing["day"]}]
    res = add_bills(json.dumps(sample), json.dumps(bill))
    assert not res["ok"] and "already" in res["errors"][0]


def test_add_bills_moves_a_late_day_to_the_last_day(sample):
    res = add_bills(json.dumps(dict(sample, horizon_days=30)), json.dumps([{"label": "Car loan", "amount": "250", "day": 31}]))
    assert res["ok"] and res["moved"] == ["Car loan"]
    assert res["scenario"]["transactions"][-1]["day"] == 30


@pytest.mark.parametrize("bill", [
    {"label": "X", "amount": "abc", "day": 5}, {"label": "X", "amount": "10", "day": "soon"},
    {"label": "X", "amount": "10", "day": 0}, {"label": "X", "amount": "10", "day": True},
    {"label": "X", "amount": "0", "day": 5}, {"label": "", "amount": "10", "day": 5},
    {"label": "X", "amount": "99999999999", "day": 5},
])
def test_add_bills_rejects_bad_rows_and_changes_nothing(sample, bill):
    before = json.dumps(sample, sort_keys=True)
    res = add_bills(json.dumps(sample), json.dumps([bill]))
    assert res["ok"] is False and res["errors"]
    assert json.dumps(sample, sort_keys=True) == before


def test_add_bills_enforces_the_transaction_limit(sample):
    many = [{"label": f"Bill {i}", "amount": "5", "day": 3} for i in range(250)]
    res = add_bills(json.dumps(sample), json.dumps(many))
    assert res["ok"] is False


def test_run_add_bills_bad_input_never_raises():
    for a, b in (("", ""), ("{}", "[]"), ("[]", "[]"), ('{"transactions": []}', "{}"), (None, None)):
        assert json.loads(run_add_bills(a, b))["ok"] is False
