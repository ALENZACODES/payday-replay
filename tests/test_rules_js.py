"""Checks the small pure helpers in docs/rules.js by running them in Node (skipped when Node is missing)."""
import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def run_js(body: str):
    script = f"import * as R from {json.dumps((ROOT / 'docs' / 'rules.js').as_uri())};\n{body}"
    out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def tl(short, lows=None):
    return {"shortfall_days": short, "lows": lows or []}


def test_shortfall_days_are_reported_per_timeline_not_summed():
    got = run_js(f"console.log(JSON.stringify(R.replayShortNote({json.dumps([tl(2), tl(3)])})))")
    assert got == " Replay is below zero for 2 days on time and 3 days with the late paycheck."
    assert "5 days" not in got


def test_shortfall_note_single_timeline_and_singular():
    assert run_js(f"console.log(JSON.stringify(R.replayShortNote({json.dumps([tl(1)])})))") == " Replay is below zero for 1 day on time."
    assert run_js(f"console.log(JSON.stringify(R.replayShortNote({json.dumps([tl(0), tl(4)])})))") == " Replay is below zero for 4 days with the late paycheck."


def test_shortfall_note_empty_when_safe():
    assert run_js(f"console.log(JSON.stringify(R.replayShortNote({json.dumps([tl(0), tl(0)])})))") == ""


def test_overlapping_days_never_double_counted_with_real_engine(engine_mods):
    """Same calendar days short in both timelines: the note lists each count, the total of distinct days is smaller than the sum."""
    model, engine = engine_mods
    sc = model.parse_scenario({
        "name": "overlap", "start_balance": "100.00", "horizon_days": 10, "ghost_delay_days": 2,
        "transactions": [
            {"id": "r", "label": "Rent", "amount": "-300.00", "day": 2, "kind": "fixed"},
            {"id": "p", "label": "Pay", "amount": "500.00", "day": 5, "kind": "income"},
        ]})
    on, ghost = engine.timelines(sc)
    days_on = {i for i, v in enumerate(on.lows) if v < 0}
    days_gh = {i for i, v in enumerate(ghost.lows) if v < 0}
    assert days_on & days_gh, "the test needs days that are short in both timelines"
    note = run_js(f"console.log(JSON.stringify(R.replayShortNote({json.dumps([on.to_dict(), ghost.to_dict()])})))")
    assert f"{on.shortfall_days} days on time" in note and f"{ghost.shortfall_days} days with the late paycheck" in note
    assert str(on.shortfall_days + ghost.shortfall_days) + " days" not in note


def test_pdf_page_limit_refuses_long_files_and_says_why():
    assert run_js("console.log(JSON.stringify([R.MAX_PDF_PAGES, R.pdfPageProblem(1), R.pdfPageProblem(30)]))") == [30, None, None]
    msg = run_js("console.log(JSON.stringify(R.pdfPageProblem(31)))")
    assert "31 pages" in msg and "up to 30 pages" in msg and "will not read only part" in msg
    assert run_js("console.log(JSON.stringify(R.pdfPageProblem(0)))") == "This PDF has no pages that can be read."


def test_bills_js_uses_the_limit_and_reads_every_page():
    src = (ROOT / "docs" / "bills.js").read_text()
    assert "pdfPageProblem(doc.numPages)" in src
    assert "Math.min(doc.numPages" not in src, "the reader must never stop part way through a PDF without saying so"
    assert "p <= doc.numPages" in src


def test_daily_rows_follow_python_timelines(engine_mods):
    model, engine = engine_mods
    import api
    data = json.loads((ROOT / "docs" / "sample.json").read_text())
    res = api.analyze(data)
    out = run_js(f"const r = {json.dumps(res)}; console.log(JSON.stringify([R.dailyRows(r, false), R.dailyRows(r, true)]))")
    orig, rep = out
    assert [c["label"] for c in orig["columns"]] == ["On time", "Paycheck 2 days late"]
    assert [c["label"] for c in rep["columns"]] == ["On time", "Paycheck 2 days late", "Replay, on time", "Replay, paycheck late"]
    assert len(orig["rows"]) == res["horizon"] == 30
    for i, row in enumerate(rep["rows"]):
        assert row["day"] == i + 1
        assert row["cells"] == [res["baseline"][0]["lows"][i], res["baseline"][1]["lows"][i],
                                res["replay"]["timelines"][0]["lows"][i], res["replay"]["timelines"][1]["lows"][i]]
    assert min(r["cells"][1] for r in orig["rows"]) == -13000
    assert min(r["cells"][3] for r in rep["rows"]) == 6500
