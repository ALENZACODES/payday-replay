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


def test_csv_variable_utility_is_medium_and_uses_an_amount_that_was_charged(csv_text):
    hydro = by_name(find_bills(csv_text, "csv"))["Northlight Hydro"]
    assert hydro["confidence"] == "medium" and hydro["day"] == 8
    # the lower middle of 112.40, 98.15, 121.87, 109.02 is a real charge, not an average
    assert hydro["amount"] == "109.02"
    assert hydro["amount"] in {"112.40", "98.15", "121.87", "109.02"}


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


# ---------- real export shapes (found by an outside review) ----------

CHASE = """Transaction Date,Post Date,Description,Category,Type,Amount,Memo
{rows}
"""


def test_transaction_date_header_is_the_date_not_the_description():
    rows = "\n".join(f"{m:02d}/05/2026,{m:02d}/06/2026,BRIGHTWAVE WIRELESS,Bills,Sale,-65.00," for m in (1, 2, 3))
    out = find_bills(CHASE.format(rows=rows), "csv")
    assert out["ok"], out
    assert out["bills"][0]["name"] == "Brightwave Wireless" and out["bills"][0]["amount"] == "65.00"
    assert out["bills"][0]["day"] == 5


def test_card_export_with_positive_charges_ignores_the_payment_thank_you():
    lines = []
    for m in (1, 2, 3, 4):
        lines.append(f"2026-{m:02d}-03,STREAMLY SUBSCRIPTION,15.99")
        lines.append(f"2026-{m:02d}-09,CORNER CAFE,{7 + m}.40")
        lines.append(f"2026-{m:02d}-20,RECEIVED THANK YOU,-500.00")
    out = find_bills("Date,Description,Amount\n" + "\n".join(lines), "csv")
    assert out["ok"]
    names = [b["name"] for b in out["bills"]]
    assert "Streamly Subscription" in names
    assert not any("Thank" in n for n in names)
    assert out["bills"][0]["amount"] == "15.99"
    assert any("positive" in n for n in out["notes"])


def test_payment_received_in_a_card_export_is_never_a_bill():
    lines = [f"2026-{m:02d}-20,PAYMENT RECEIVED THANK YOU,500.00" for m in (1, 2, 3)]
    lines += [f"2026-{m:02d}-02,GYM CLUB,30.00" for m in (1, 2, 3)]
    out = find_bills("Date,Description,Amount\n" + "\n".join(lines), "csv")
    names = [b["name"] for b in out["bills"]]
    assert names == ["Gym Club"], names


def test_statement_text_without_minus_signs_still_finds_charges():
    text = "\n".join([
        "Oct 01  RENT ELMWOOD PROPERTY  1,450.00  1,750.00",
        "Oct 15  BRIGHTWAVE WIRELESS  65.00  1,685.00",
        "Nov 01  RENT ELMWOOD PROPERTY  1,450.00  235.00",
        "Nov 15  BRIGHTWAVE WIRELESS  65.00  170.00",
        "Nov 20  PAYROLL DEPOSIT  1,900.00  2,070.00",
    ])
    out = find_bills(text, "text")
    assert out["ok"]
    got = {b["name"]: b["amount"] for b in out["bills"]}
    assert got == {"Rent Elmwood Property": "1450.00", "Brightwave Wireless": "65.00"}


def test_nov_dec_jan_lines_without_a_year_are_three_months_not_one_sighting():
    text = "\n".join(f"{m} 05  FASTNET INTERNET  -79.00  100.00" for m in ("Nov", "Dec", "Jan"))
    out = find_bills(text, "text")
    assert out["ok"] and out["bills"][0]["confidence"] == "high"
    assert out["bills"][0]["count"] == 3 and "3 months" in out["bills"][0]["why"]


def test_newest_first_files_without_a_year_also_count_as_three_months():
    text = "\n".join(f"{m} 05  FASTNET INTERNET  -79.00  100.00" for m in ("Jan", "Dec", "Nov"))
    out = find_bills(text, "text")
    assert out["ok"] and out["bills"][0]["count"] == 3 and "3 months" in out["bills"][0]["why"]


def test_suggested_amounts_are_always_amounts_that_were_charged():
    amounts = ["112.40", "98.15", "121.87", "109.02", "130.31"]
    text = "Date,Payee,Amount\n" + "\n".join(f"2026-{i + 1:02d}-08,NORTHLIGHT HYDRO,-{a}" for i, a in enumerate(amounts))
    out = find_bills(text, "csv")
    assert out["bills"][0]["amount"] in amounts
    assert out["bills"][0]["amount"] == "112.40"   # lower middle of the five


def test_sample_statement_file_from_the_dialog_reads_cleanly():
    out = find_bills((Path(__file__).parent.parent / "docs" / "sample-statement.csv").read_text(), "csv")
    assert out["ok"]
    assert {b["name"] for b in out["bills"] if b["confidence"] != "low"} >= {
        "Elmwood Property Rent", "Brightwave Wireless", "Maple Mutual Insurance", "Northlight Hydro"}


def test_sample_statement_paired_with_the_sample_month_clears_with_replay():
    docs = Path(__file__).parent.parent / "docs"
    base = json.loads((docs / "sample-month.json").read_text())
    found = find_bills((docs / "sample-statement.csv").read_text(), "csv")
    ticked = [{"label": b["name"], "amount": b["amount"], "day": b["day"]} for b in found["bills"] if b["confidence"] != "low"]
    res = add_bills(json.dumps(base), json.dumps(ticked))
    assert res["ok"] and res["added"] == 4
    assert res["verdict"] == "REPLAY CLEAR"
    assert res["worst_before"] == -56402            # -$564.02 with the paycheck two days late
    assert res["replay"]["worst"] == 4098           # $40.98 after moving the flexible purchases
    assert res["replay"]["schedules_checked"] == 256 and res["replay"]["feasible_count"] == 2
    assert res["replay"]["changes"] == 7
    # a paycheck three days late is the dead end
    late = dict(res["scenario"], ghost_delay_days=3)
    from api import analyze
    assert analyze(late)["verdict"] == "NO SAFE REPLAY"
