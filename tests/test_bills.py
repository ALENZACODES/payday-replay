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
    ("12.5", 1250), ("-950,00", -95000), ("950,00", 95000), ("1.234,56", 123456), ("(1.234,56)", -123456),
    ("12,5", 1250), ("1,234", 123400), ("-1,234,567.89", -123456789), ("950,00 DR", -95000), ("88.50 DR", -8850), ("30.00 CR", 3000), ("abc", None), ("", None), ("1e5", None),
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
    ambiguous = find_bills(CHASE.format(rows=rows), "csv")
    assert ambiguous.get("needs_date_format"), ambiguous      # 01/05/2026 could be Jan 5 or May 1, so it asks
    out = find_bills(CHASE.format(rows=rows), "csv", date_format="mdy")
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


# ---------- regrade defects: sign direction, transfers, ambiguous dates, merged bills ----------

def csv_rows(rows, head="Date,Description,Amount"):
    return head + "\n" + "\n".join(",".join(str(c) for c in r) for r in rows)


def names(out):
    return {b["name"]: b for b in out.get("bills", [])}


def test_credit_heavy_export_does_not_hide_the_rent():
    rows = [(f"2026-0{m}-05", "ELMWOOD PROPERTY RENT", "-1000.00") for m in (1, 2, 3)]
    rows += [(f"2026-0{m}-{d}", "TRANSFER FROM SAVINGS", "200.00") for m in (1, 2) for d in (10, 24)]
    out = find_bills(csv_rows(rows), "csv")
    assert out["ok"], out
    rent = names(out)["Elmwood Property Rent"]
    assert rent["amount"] == "1000.00" and rent["confidence"] == "high" and rent["day"] == 5
    assert not any("Transfer" in n for n in names(out)), "an incoming transfer became a bill"


def test_credit_heavy_export_with_neutral_credit_names_still_finds_the_rent():
    rows = [(f"2026-0{m}-05", "ELMWOOD PROPERTY RENT", "-1000.00") for m in (1, 2, 3)]
    rows += [(f"2026-0{m}-{d}", "ACCOUNT TOP UP", "200.00") for m in (1, 2, 3) for d in (8, 22)]
    out = find_bills(csv_rows(rows), "csv")
    assert out["ok"] and out["money_out"] == "negative"
    assert names(out)["Elmwood Property Rent"]["amount"] == "1000.00"


def test_the_user_can_say_which_sign_means_money_out():
    # a card export whose charges are positive and whose credits are small and frequent
    rows = [(f"2026-0{m}-05", "GYM MEMBERSHIP", "45.00") for m in (1, 2, 3)]
    rows += [(f"2026-0{m}-{d}", "STATEMENT CREDIT", "-3.00") for m in (1, 2, 3) for d in (9, 11, 13, 17, 21)]
    text = csv_rows(rows)
    assert names(find_bills(text, "csv", sign="positive"))["Gym Membership"]["amount"] == "45.00"
    # forcing the other reading is respected, and the screen can say what it assumed
    forced = find_bills(text, "csv", sign="negative")
    assert forced["money_out"] == "negative" and "Gym Membership" not in names(forced)


def test_text_statement_with_cr_and_dr_keeps_credits_as_credits():
    lines = []
    for m, name in enumerate(("Jan", "Feb", "Mar"), 1):
        lines.append(f"{name} 05  ELMWOOD PROPERTY RENT  1,000.00 DR")
    for name in ("Jan", "Feb"):
        for d in (10, 24):
            lines.append(f"{name} {d}  TRANSFER FROM SAVINGS  200.00 CR")
    out = find_bills("\n".join(lines), "text")
    assert out["ok"] and out["money_out"] == "marked"
    assert names(out)["Elmwood Property Rent"]["amount"] == "1000.00"
    assert not any("Transfer" in n for n in names(out))


def test_text_statement_with_only_credits_marked_treats_the_rest_as_charges():
    lines = [f"{n} 05  ELMWOOD PROPERTY RENT  1,000.00" for n in ("Jan", "Feb", "Mar")]
    lines += [f"{n} {d}  TRANSFER FROM SAVINGS  200.00 CR" for n in ("Jan", "Feb") for d in (10, 24)]
    out = find_bills("\n".join(lines), "text")
    assert out["ok"] and names(out)["Elmwood Property Rent"]["amount"] == "1000.00"
    assert not any("Transfer" in n for n in names(out))


def test_unmarked_text_with_credits_does_not_flip_the_rent():
    lines = [f"2026-0{m}-05  ELMWOOD PROPERTY RENT  -1,000.00" for m in (1, 2, 3)]
    lines += [f"2026-0{m}-{d}  TRANSFER FROM SAVINGS  200.00" for m in (1, 2) for d in (10, 24)]
    out = find_bills("\n".join(lines), "text")
    assert out["ok"] and not any("Transfer" in n for n in names(out))
    assert names(out)["Elmwood Property Rent"]["confidence"] == "high"


def test_a_monthly_transfer_out_is_never_high_confidence():
    rows = [(f"2026-0{m}-12", "TRANSFER TO SAVINGS", "-200.00") for m in (1, 2, 3, 4)]
    out = find_bills(csv_rows(rows + [("2026-01-25", "BRIGHTWAVE WIRELESS", "-65.00")]), "csv")
    t = names(out).get("Transfer To Savings")
    assert t is None or t["confidence"] == "low"


AMBIGUOUS = ["05/01/2026", "05/02/2026", "05/03/2026"]


def test_ambiguous_slash_dates_are_not_guessed():
    text = csv_rows([(d, "ELMWOOD PROPERTY RENT", "-1000.00") for d in AMBIGUOUS])
    out = find_bills(text, "csv")
    assert out["ok"] is False and out["needs_date_format"] is True
    assert "bills" not in out
    assert "Elmwood Property Rent $1000.00 on day 5" in out["choices"]["dmy"]
    assert "day 2" in out["choices"]["mdy"] or "no bills" in out["choices"]["mdy"]
    assert "day/month/year" in out["errors"][0]


def test_choosing_the_date_format_resolves_the_ambiguity():
    text = csv_rows([(d, "ELMWOOD PROPERTY RENT", "-1000.00") for d in AMBIGUOUS])
    day_first = find_bills(text, "csv", date_format="dmy")
    rent = names(day_first)["Elmwood Property Rent"]
    assert rent["day"] == 5 and rent["confidence"] == "high"      # Jan 5, Feb 5, Mar 5
    month_first = find_bills(text, "csv", date_format="mdy")      # May 1, 2 and 3: not monthly
    assert names(month_first)["Elmwood Property Rent"]["confidence"] == "low"


def test_ambiguity_is_also_caught_in_statement_text():
    text = "\n".join(f"{d}  ELMWOOD PROPERTY RENT  1,000.00 DR" for d in AMBIGUOUS)
    assert find_bills(text, "text")["needs_date_format"] is True
    assert names(find_bills(text, "text", date_format="dmy"))["Elmwood Property Rent"]["day"] == 5


def test_dates_that_can_only_be_read_one_way_need_no_question():
    from bills import date_order
    assert date_order(["25/01/2026", "05/01/2026"]) == "dmy"
    assert date_order(["01/25/2026", "05/01/2026"]) == "mdy"
    assert date_order(["01/25/2026", "25/01/2026"]) == "conflict"
    assert date_order(["05/01/2026"]) == "ambiguous"
    assert date_order(["05/05/2026"]) == "none"             # same either way
    assert date_order(["2026-05-01", "Jan 5, 2026"]) == "none"
    rows = [("25/01/2026", "ELMWOOD PROPERTY RENT", "-1000.00"), ("25/02/2026", "ELMWOOD PROPERTY RENT", "-1000.00"),
            ("25/03/2026", "ELMWOOD PROPERTY RENT", "-1000.00")]
    out = find_bills(csv_rows(rows), "csv")
    assert out["ok"] and out["date_order"] == "dmy"
    iso = find_bills(csv_rows([(f"2026-0{m}-05", "ELMWOOD PROPERTY RENT", "-1000.00") for m in (1, 2, 3)]), "csv")
    assert iso["ok"] and "needs_date_format" not in iso


def test_ambiguous_dates_that_read_the_same_either_way_do_not_ask():
    rows = [(f"0{m}/0{m}/2026", "ELMWOOD PROPERTY RENT", "-1000.00") for m in (1, 2, 3)]
    out = find_bills(csv_rows(rows), "csv")
    assert out["ok"] and "needs_date_format" not in out


def test_two_bills_to_the_same_landlord_are_not_merged():
    rows = []
    for m in (1, 2, 3):
        rows.append((f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT UNIT 1", "-500.00"))
        rows.append((f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT UNIT 2", "-500.00"))
    out = find_bills(csv_rows(rows), "csv")
    got = names(out)
    assert len(got) == 2, out["bills"]
    assert {n for n in got} == {"Abc Property Management Unit 1", "Abc Property Management Unit 2"}
    assert all(b["amount"] == "500.00" and b["confidence"] == "high" for b in got.values())


def test_same_payee_twice_a_month_that_cannot_be_split_is_flagged_not_collapsed():
    rows = []
    for m in (1, 2, 3):
        rows.append((f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT", "-500.00"))
        rows.append((f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT", "-500.00"))
    out = find_bills(csv_rows(rows), "csv")
    b = out["bills"][0]
    assert b["confidence"] == "low" and "2 charges in one month" in b["why"]
    assert b["count"] == 6


def test_two_rows_never_share_a_name():
    rows = []
    for m in (1, 2, 3):
        rows.append((f"2026-0{m}-01", "SOUTHSIDE STORAGE LTD UNIT 1 RENTAL", "-90.00"))
        rows.append((f"2026-0{m}-15", "SOUTHSIDE STORAGE LTD UNIT 1 RENTAL INS", "-12.00"))
    out = find_bills(csv_rows(rows), "csv")
    ns = [b["name"].lower() for b in out["bills"]]
    assert len(ns) == len(set(ns))


def test_both_bills_land_in_the_register(sample):
    rows = []
    for m in (1, 2, 3):
        rows.append((f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT UNIT 1", "-500.00"))
        rows.append((f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT UNIT 2", "-500.00"))
    out = find_bills(csv_rows(rows), "csv")
    res = add_bills(json.dumps(sample), json.dumps([{"label": b["name"], "amount": b["amount"], "day": b["day"]} for b in out["bills"]]))
    assert res["ok"] and res["added"] == 2 and not res["skipped"]


# ---------- decimal comma exports (made outside Kiro, after the third review) ----------

def test_decimal_comma_amount_is_not_read_a_hundred_times_too_big():
    text = "Date;Description;Amount\n" + "".join(f"2026-{m:02d}-05;ELMWOOD PROPERTY RENT;-950,00\n" for m in (1, 2, 3))
    out = find_bills(text, "csv")
    assert len(out["bills"]) == 1 and out["bills"][0]["amount"] == "950.00"
    assert all(float(b["amount"]) < 5000 for b in out["bills"]), "an amount was read 100 times too big"


def test_european_and_american_exports_give_the_same_bills():
    rows = [(m, "NORTHLIGHT HYDRO", 1234.56) for m in (1, 2, 3, 4)]
    us = "Date,Description,Amount\n" + "".join(f'2026-{m:02d}-09,{d},"-{a:,.2f}"\n' for m, d, a in rows)
    eu_amt = lambda a: f"{a:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    eu = "Date;Description;Amount\n" + "".join(f"2026-{m:02d}-09;{d};-{eu_amt(a)}\n" for m, d, a in rows)
    a, b = find_bills(us, "csv"), find_bills(eu, "csv")
    assert [(x["name"], x["amount"], x["day"]) for x in a["bills"]] == [(x["name"], x["amount"], x["day"]) for x in b["bills"]]
    assert a["bills"][0]["amount"] == "1234.56"


# ---------- one amount grammar for CSV, PDF text, OCR text and single invoices (made outside Kiro, after the fifth review) ----------

@pytest.mark.parametrize("text", ["-12,3456", "12,3456", "1,23,456", "1.234,5678", "1,2345.00", "1.2345", ".50", "950.", "12,34,56", "1.23.456,78"])
def test_malformed_amounts_are_refused(text):
    assert parse_amount(text) is None


@pytest.mark.parametrize("text,cents", [("-1.234,56", -123456), ("1.234.567,89", 123456789), ("950,00", 95000), ("(950,00)", -95000), ("1,234,567.89", 123456789)])
def test_well_formed_amounts_either_way(text, cents):
    assert parse_amount(text) == cents


def _lines(desc, amount, months=(1, 2, 3), day=5):
    return "\n".join(f"2026-{m:02d}-{day:02d} {desc} {amount}" for m in months)


@pytest.mark.parametrize("amount,expected", [("-950,00", "950.00"), ("-1.234,56", "1234.56"), ("-950.00", "950.00"), ("-1,234.56", "1234.56")])
def test_statement_text_reads_decimal_commas_and_points(amount, expected):
    out = find_bills(_lines("ELMWOOD PROPERTY RENT", amount), "text")
    assert out["ok"], out
    assert [(b["amount"], b["confidence"]) for b in out["bills"]] == [(expected, "high")]


def test_statement_text_never_reads_1_234_56_as_1_23():
    out = find_bills(_lines("NORTHLIGHT HYDRO", "-1.234,56"), "text")
    assert all(b["amount"] != "1.23" for b in out.get("bills", []))


def test_malformed_amount_in_text_is_skipped_and_said_so():
    out = find_bills(_lines("ELMWOOD PROPERTY RENT", "-12,3456"), "text")
    assert out["ok"] is False
    assert "could not be read safely" in out["errors"][0]


def test_malformed_amount_in_csv_is_skipped_and_said_so():
    text = "Date,Description,Amount\n" + "\n".join(f'2026-0{m}-05,ELMWOOD PROPERTY RENT,"-12,3456"' for m in (1, 2, 3)) + "\n"
    out = find_bills(text, "csv")
    assert out["ok"] is False and "could not be read safely" in out["errors"][0]


def test_one_bad_row_does_not_hide_the_good_ones():
    rows = [f"2026-0{m}-05,ELMWOOD PROPERTY RENT,-950.00" for m in (1, 2, 3)] + ["2026-02-09,ODD CHARGE,-12,3456"]
    out = find_bills("Date,Description,Amount\n" + "\n".join(rows) + "\n", "csv")
    assert out["ok"] and out["bills"][0]["amount"] == "950.00"


def test_single_invoice_uses_the_same_grammar():
    ok = find_bills("ACME HYDRO\nAmount due: $1.234,56\nDue date: 2026-03-14\n", "text")
    assert ok["ok"] and ok["bills"][0]["amount"] == "1234.56" and ok["bills"][0]["day"] == 14
    bad = find_bills("ACME HYDRO\nAmount due: 12,3456\nDue date: 2026-03-14\n", "text")
    assert bad["ok"] is False


# ---------- duplicates use the due day and direction (made outside Kiro, after the fifth review) ----------

def _blank(start="1500.00"):
    return {"name": "Two rents", "start_balance": start, "horizon_days": 30, "ghost_delay_days": 0, "transactions": []}


def test_two_950_rents_on_different_days_are_both_kept():
    from api import analyze
    bills = [{"label": "Elmwood Property Rent", "amount": "950.00", "day": 5},
             {"label": "Elmwood Property Rent", "amount": "950.00", "day": 20}]
    res = add_bills(json.dumps(_blank()), json.dumps(bills))
    assert res["ok"] and res["added"] == 2 and res["skipped"] == []
    out = analyze(res["scenario"])
    assert out["baseline"][0]["ending"] == -40000, "1,500 minus two 950 rents ends at -400, not +550"
    assert out["baseline"][0]["worst"] == -40000


def test_same_name_amount_and_day_is_skipped_and_named():
    bills = [{"label": "Elmwood Property Rent", "amount": "950.00", "day": 5}] * 2
    res = add_bills(json.dumps(_blank()), json.dumps(bills))
    assert res["ok"] and res["added"] == 1 and res["skipped"] == ["Elmwood Property Rent"]


def test_an_income_with_the_same_name_and_amount_does_not_block_an_expense():
    sc = _blank()
    sc["transactions"] = [{"id": "r", "label": "Rent", "amount": "950.00", "day": 5, "kind": "income", "delayable": False}]
    res = add_bills(json.dumps(sc), json.dumps([{"label": "Rent", "amount": "950.00", "day": 5}]))
    assert res["ok"] and res["added"] == 1


def test_a_bill_already_in_the_register_on_its_day_is_still_skipped(sample):
    existing = sample["transactions"][0]
    res = add_bills(json.dumps(sample), json.dumps([{"label": existing["label"], "amount": existing["amount"].lstrip("-"), "day": existing["day"]}]))
    assert not res["ok"] and "already" in res["errors"][0]


# ---------- QIF import (Requirement 7.23) ----------
# QIF is parsed into rows in docs/bills.js (qifToRows); the amount strings it returns are converted
# to cents only in Python (bills.extract / to_cents), so no money math happens in JavaScript.
import shutil  # noqa: E402
import subprocess  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")


def qif_to_rows(text: str):
    """Run docs/bills.js qifToRows(text) in Node and return its rows (date, desc, amount-as-written)."""
    script = (
        f"import {{ qifToRows }} from {json.dumps((ROOT / 'docs' / 'bills.js').as_uri())};\n"
        f"console.log(JSON.stringify(qifToRows({json.dumps(text)})));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def rows_to_csv(rows):
    """Turn qifToRows output into the CSV the importer feeds Python, exactly as docs/bills.js does."""
    import csv
    import io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Date", "Description", "Amount"])
    for r in rows:
        w.writerow([r["date"], r["desc"], r["amount"]])
    return buf.getvalue()


@needs_node
def test_qif_fixture_imports_through_the_same_csv_harness():
    """The .qif fixture, parsed in JS then fed to the Python importer as CSV, finds its monthly bills."""
    text = (FIX / "sample.qif").read_text()
    rows = qif_to_rows(text)
    assert len(rows) == 8, rows
    out = find_bills(rows_to_csv(rows), "csv")
    assert out["ok"], out
    names = by_name(out)
    rent = names["Elmwood Property Rent"]
    assert (rent["amount"], rent["day"]) == ("1450.00", 3), rent
    wireless = names["Brightwave Wireless"]
    assert (wireless["amount"], wireless["day"]) == ("65.00", 9), wireless
    # Payroll is money in, never a bill.
    assert not any("Payroll" in n or "Northbank" in n for n in names), names


@needs_node
def test_qif_record_amount_parses_to_cents_in_python_only():
    """A single QIF record's amount, as returned by qifToRows, is parsed to cents by the Python parser."""
    one = "!Type:Bank\nD1/3'26\nT-1,234.56\nPSome Landlord\n^\n"
    rows = qif_to_rows(one)
    assert rows[0]["amount"] == "-1,234.56"
    assert parse_amount(rows[0]["amount"]) == -123456


@needs_node
def test_qif_records_round_trip_to_the_same_cents():
    """Property 14: valid QIF records round trip to the same cents through the Python amount parser,
    with the sign following T (positive income, negative money out). Money math is in Python only."""
    import csv
    import io
    import random

    rng = random.Random(1212)
    payees = ["ELMWOOD RENT", "BRIGHTWAVE WIRELESS", "NORTHLIGHT HYDRO", "CITY WATER", "PAYROLL DEPOSIT"]
    for _ in range(200):
        cents = rng.randint(1, 9_999_999)            # 1 cent up to just under $100,000
        income = rng.random() < 0.3
        payee = rng.choice(payees)
        # Build the amount string as a QIF export would: thousands commas, two decimals, a leading
        # minus for money out, none for money in.
        whole, frac = divmod(cents, 100)
        amt_str = f"{whole:,}.{frac:02d}"
        signed = amt_str if income else f"-{amt_str}"
        year_two = rng.random() < 0.5
        mo, dy = rng.randint(1, 12), rng.randint(1, 28)
        date_field = f"{mo}/{dy}'26" if year_two else f"{mo}/{dy}/2026"
        qif = f"!Type:Bank\nD{date_field}\nT{signed}\nP{payee}\n^\n"
        rows = qif_to_rows(qif)
        assert len(rows) == 1, (qif, rows)
        got = parse_amount(rows[0]["amount"])
        want = cents if income else -cents
        assert got == want, (signed, rows[0]["amount"], got, want)
        assert rows[0]["date"] == f"2026-{mo:02d}-{dy:02d}", (date_field, rows[0]["date"])


# ---------- QIF padded Quicken dates and skip counting (Requirements 7.24, 7.25) ----------

def qif_scan(text: str):
    """Run docs/bills.js qifScan(text) in Node and return {rows, skipped}."""
    script = (
        f"import {{ qifScan }} from {json.dumps((ROOT / 'docs' / 'bills.js').as_uri())};\n"
        f"console.log(JSON.stringify(qifScan({json.dumps(text)})));"
    )
    out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@needs_node
def test_qif_padded_quicken_dates_are_read():
    """Dates as Quicken pads them: spaces inside the field, and a one-digit year after an apostrophe."""
    cases = [
        ("D6/ 1/94", "1994-06-01"),
        ("D12/ 5'03", "2003-12-05"),
        ("D3/ 1' 8", "2008-03-01"),
        ("D1/ 1' 0", "2000-01-01"),
        # Two- and four-digit years keep their current meaning.
        ("D1/3'26", "2026-01-03"),
        ("D1/9/2026", "2026-01-09"),
    ]
    for date_field, iso in cases:
        text = f"!Type:Bank\n{date_field}\nT-10.00\nPSome Payee\n^\n"
        rows = qif_to_rows(text)
        assert len(rows) == 1, (date_field, rows)
        assert rows[0]["date"] == iso, (date_field, rows[0]["date"], iso)


@needs_node
def test_qif_scan_counts_skipped_records():
    """A file of 5 good records plus one bad-date and one no-payee record: 5 rows, 2 skipped."""
    good = "".join(
        f"D1/{d}'26\nT-10.00\nPPayee {d}\n^\n" for d in range(1, 6)
    )
    bad_date = "Dnot-a-date\nT-10.00\nPBad Date Payee\n^\n"
    no_payee = "D1/7'26\nT-10.00\n^\n"
    text = "!Type:Bank\n" + good + bad_date + no_payee
    got = qif_scan(text)
    assert len(got["rows"]) == 5, got
    assert got["skipped"] == 2, got
    # qifToRows returns the same 5 rows.
    rows = qif_to_rows(text)
    assert rows == got["rows"], (rows, got["rows"])


@needs_node
def test_qif_padded_fixture_finds_every_bill():
    """The padded fixture (15 records) runs through the same CSV harness and finds all four bills."""
    text = (FIX / "quicken-padded.qif").read_text()
    rows = qif_to_rows(text)
    assert len(rows) == 15, rows
    out = find_bills(rows_to_csv(rows), "csv")
    assert out["ok"], out
    names = by_name(out)
    assert any("Elmwood" in n and names[n]["day"] == 1 for n in names), names
    assert any("Brightwave" in n and names[n]["day"] == 5 for n in names), names
    assert any("Northlight" in n and names[n]["day"] == 12 for n in names), names
    assert any("City Water" in n and names[n]["day"] == 21 for n in names), names
    # Payroll is money in, never a bill.
    assert not any("Payroll" in n or "Northbank" in n for n in names), names
