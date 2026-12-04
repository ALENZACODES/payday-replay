"""Part C of "Files in and out": build_month in docs/py/bills.py builds a 30-day month from a bank
file. Money is parsed to cents with decimal.Decimal by the model; nothing here uses float.

A made-up three-month CSV fixture (rent, phone and insurance each month, payroll twice a month from
one payer, plus one-off purchases) drives the main case. Adding build_month must not change what
extract returns for any input (F-5, the importer benchmark), checked here as a test too.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "py"))

import bills  # noqa: E402
import model  # noqa: E402


FIXTURE = """Date,Description,Amount
2026-09-01,RENT PAYMENT MAPLE APTS,-950.00
2026-09-03,PHONE CO WIRELESS,-60.00
2026-09-05,ACME INSURANCE PREMIUM,-120.00
2026-09-07,COFFEE HUT,-4.50
2026-09-15,PAYROLL GLOBOCORP INC,1500.00
2026-09-20,GROCERY MART,-82.13
2026-09-30,PAYROLL GLOBOCORP INC,1500.00
2026-10-01,RENT PAYMENT MAPLE APTS,-950.00
2026-10-03,PHONE CO WIRELESS,-60.00
2026-10-05,ACME INSURANCE PREMIUM,-120.00
2026-10-11,BOOKSTORE,-31.00
2026-10-15,PAYROLL GLOBOCORP INC,1500.00
2026-10-30,PAYROLL GLOBOCORP INC,1500.00
2026-11-01,RENT PAYMENT MAPLE APTS,-950.00
2026-11-03,PHONE CO WIRELESS,-60.00
2026-11-05,ACME INSURANCE PREMIUM,-120.00
2026-11-09,CINEMA PALACE,-18.00
2026-11-14,PAYROLL GLOBOCORP INC,1500.00
2026-11-28,PAYROLL GLOBOCORP INC,1500.00
"""

# Deposits in only one month: no recurring payer, so no paychecks.
ONE_MONTH_DEPOSIT = """Date,Description,Amount
2026-11-01,RENT PAYMENT MAPLE APTS,-950.00
2026-11-03,PHONE CO WIRELESS,-60.00
2026-11-05,ACME INSURANCE PREMIUM,-120.00
2026-10-01,RENT PAYMENT MAPLE APTS,-950.00
2026-10-03,PHONE CO WIRELESS,-60.00
2026-10-05,ACME INSURANCE PREMIUM,-120.00
2026-09-01,RENT PAYMENT MAPLE APTS,-950.00
2026-09-03,PHONE CO WIRELESS,-60.00
2026-09-05,ACME INSURANCE PREMIUM,-120.00
2026-11-14,PAYROLL GLOBOCORP INC,1500.00
"""


def _build(text, start="1000.00"):
    return bills.build_month(text, "csv", "auto", "auto", start)


def test_build_month_returns_bills_and_two_paychecks_on_last_month_days():
    sc = _build(FIXTURE, "1000.00")
    # Passes the real validator.
    parsed = model.parse_scenario(sc)
    assert parsed.horizon == 30
    # The on-screen start balance is kept verbatim.
    assert sc["start_balance"] == "1000.00"
    txs = sc["transactions"]
    bills_tx = [t for t in txs if t["kind"] == "fixed"]
    income_tx = [t for t in txs if t["kind"] == "income"]
    flex_tx = [t for t in txs if t["kind"] == "flexible"]
    # Three monthly bills at high/medium confidence: rent, phone, insurance.
    assert len(bills_tx) == 3, [t["label"] for t in bills_tx]
    labels = " ".join(t["label"].lower() for t in bills_tx)
    assert "rent" in labels and "phone" in labels and "insurance" in labels, labels
    # Two paychecks from the one payer in the most recent calendar month (November): days 14 and 28.
    assert len(income_tx) == 2, income_tx
    assert all(t.get("delayable") is True for t in income_tx), income_tx
    assert sorted(t["day"] for t in income_tx) == [14, 28], [t["day"] for t in income_tx]
    assert all(t["amount"] == "1500.00" for t in income_tx), income_tx
    # No flexible purchase is ever added.
    assert flex_tx == [], flex_tx


def test_build_month_adds_no_flexible_entry_and_is_a_30_day_month():
    sc = _build(FIXTURE, "250.00")
    assert sc["horizon_days"] == 30
    assert sc["start_balance"] == "250.00"
    assert all(t["kind"] != "flexible" for t in sc["transactions"])


def test_deposits_in_one_month_give_no_paychecks():
    sc = _build(ONE_MONTH_DEPOSIT, "500.00")
    model.parse_scenario(sc)   # still valid
    income_tx = [t for t in sc["transactions"] if t["kind"] == "income"]
    assert income_tx == [], income_tx


def test_run_build_month_wrapper_never_raises_and_returns_json():
    out = json.loads(bills.run_build_month("not a real csv at all", "csv", "auto", "auto", "100.00"))
    assert isinstance(out, dict)
    assert "ok" in out
    ok = json.loads(bills.run_build_month(FIXTURE, "csv", "auto", "auto", "100.00"))
    assert ok["ok"] is True
    model.parse_scenario(ok["scenario"])


def test_build_month_does_not_change_what_extract_returns():
    """F-5 in spirit: extract on the fixtures returns the same bills before and after build_month ran."""
    before = bills.extract(FIXTURE, "csv", "auto", "auto")
    _ = _build(FIXTURE)   # running the builder must not mutate shared state
    after = bills.extract(FIXTURE, "csv", "auto", "auto")
    assert before == after


def test_importer_benchmark_is_unchanged():
    """F-5: scripts/benchmark_importer.py output still equals evidence/importer-benchmark.json."""
    import subprocess
    res = subprocess.run([sys.executable, str(ROOT / "scripts" / "benchmark_importer.py")],
                         capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    got = json.loads(res.stdout)
    expected = json.loads((ROOT / "evidence" / "importer-benchmark.json").read_text())
    assert got == expected, "the importer benchmark moved"
