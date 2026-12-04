"""Part C (Requirement 6.54): the bundled 1986 QIF, read through the real import path, produces a
month whose on-time low, ghost low, replay low and ending balance are pinned here and computed by
the Python engine. The numbers are never hand-typed into the page; this test is their only source.

The browser reads docs/sample-1986.qif with qifToRows (docs/bills.js), turns the rows into a small
CSV, runs api.run_bills to find the recurring bills, then api.run_add_bills against the paired base
month docs/sample-1986.json. This test walks the same path: qifToRows in Node for the parse, then the
Python engine for every money number, so no cents are computed in JavaScript.
"""
import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")

import api  # noqa: E402  (docs/py is on sys.path via conftest)


def _qif_rows_via_node(qif_text):
    """Parse the QIF with the browser's qifToRows so the test uses the same reader the app does."""
    script = (f"import {{ qifToRows }} from {json.dumps((ROOT / 'docs' / 'bills.js').as_uri())};\n"
              f"console.log(JSON.stringify(qifToRows({json.dumps(qif_text)})))")
    out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _rows_to_csv(rows):
    def esc(v):
        s = str(v)
        return '"' + s.replace('"', '""') + '"' if any(c in s for c in ',"\n') else s
    lines = ["Date,Description,Amount"]
    for r in rows:
        lines.append(",".join(esc(x) for x in (r["date"], r["desc"], r["amount"])))
    return "\n".join(lines)


def _resulting_month():
    qif_text = (ROOT / "docs" / "sample-1986.qif").read_text()
    rows = _qif_rows_via_node(qif_text)
    csv_text = _rows_to_csv(rows)
    bills = json.loads(api.run_bills(csv_text, "csv", "auto", "auto"))
    assert bills["ok"], bills
    picked = [{"label": b["name"], "amount": b["amount"], "day": b["day"]} for b in bills["bills"]]
    base = json.loads((ROOT / "docs" / "sample-1986.json").read_text())
    merged = json.loads(api.run_add_bills(json.dumps(base), json.dumps(picked)))
    assert merged["ok"], merged
    return merged["scenario"], bills["bills"]


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_1986_sample_pinned_numbers():
    scenario, bills = _resulting_month()
    res = api.analyze(scenario)
    # Pinned, all in integer cents, every number from the Python engine.
    assert res["baseline"][0]["worst"] == 2000, res["baseline"][0]["worst"]      # on-time low  $20.00
    assert res["baseline"][1]["worst"] == -500, res["baseline"][1]["worst"]      # ghost low   -$5.00
    assert res["verdict"] == "REPLAY CLEAR", res["verdict"]
    assert res["replay"]["worst"] == 21500, res["replay"]["worst"]               # replay low  $215.00
    assert res["baseline"][0]["ending"] == 109500, res["baseline"][0]["ending"]  # ending     $1,095.00
    # The replay moves exactly the one flexible purchase, to its authorized alt day.
    moves = [(m["label"], m["from_day"], m["to_day"]) for m in res["replay"]["moves"]]
    assert moves == [("Record Player", 4, 12)], moves


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_1986_sample_imports_three_bills_and_two_paychecks():
    scenario, bills = _resulting_month()
    # The QIF carries recurring rent, hydro and phone; the importer returns exactly those three.
    assert len(bills) == 3, bills
    names = {b["name"] for b in bills}
    assert any("Maple Grove" in n for n in names), names
    assert any("Hydro" in n for n in names), names
    assert any("Bell" in n for n in names), names
    # Payroll deposits are income words, so they are never returned as bills.
    assert not any("Payroll" in b["name"] or "Acme" in b["name"] for b in bills), bills


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_1986_qif_record_and_paycheck_counts():
    """The status line reports N QIF records, B bills and P recurring paycheck day-streams."""
    qif_text = (ROOT / "docs" / "sample-1986.qif").read_text()
    rows = _qif_rows_via_node(qif_text)
    assert len(rows) == 20, len(rows)   # N
    # P: distinct day-of-month among income rows (positive amount) that recur in >= 2 months.
    by_day = {}
    for r in rows:
        amt = float(str(r["amount"]).replace(",", ""))
        if amt > 0:
            day = int(r["date"][8:10])
            by_day.setdefault(day, set()).add(r["date"][:7])
    paycheck_days = [d for d, months in by_day.items() if len(months) >= 2]
    assert sorted(paycheck_days) == [3, 17], paycheck_days   # P = 2


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_1986_qif_is_quicken_style_bank_file():
    text = (ROOT / "docs" / "sample-1986.qif").read_text()
    assert text.startswith("!Type:Bank"), text[:40]
    # Quicken padded dates, D.../ T amount / P payee / ^ terminator.
    assert "D12/ 1'85" in text or "D10/ 1'85" in text, "padded Quicken dates expected"
    assert "^" in text and "\nT" in text and "\nP" in text
