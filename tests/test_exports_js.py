"""Checks the pure functions in docs/exports.js by running them in Node (skipped when Node is missing).

Part A of the "Files in and out" spec: the share link (encodeMonth/decodeMonth) and the QIF export
(scenarioToQif), read back through qifToRows from docs/bills.js. All money is parsed to cents with
decimal.Decimal on the Python side (api.run_save / model); no amount is ever a float here.
"""
import json
import pathlib
import random
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")

EXPORTS = (ROOT / "docs" / "exports.js").as_uri()
BILLS = (ROOT / "docs" / "bills.js").as_uri()

import sys  # noqa: E402
sys.path.insert(0, str(ROOT / "docs" / "py"))


def run_js(body: str, imports: str = "", stdin: str = ""):
    head = f"import * as X from {json.dumps(EXPORTS)};\n"
    if imports:
        head += imports + "\n"
    script = head + body
    out = subprocess.run([NODE, "--input-type=module", "-e", script], input=stdin,
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def _validate(scenario_envelope_text: str) -> dict:
    """Validate a save envelope with the real Python boundary, exactly as LOAD SAVE does."""
    import api
    return json.loads(api.run_save(scenario_envelope_text))


# ---------- Requirement 2: a link that carries the month ----------

def test_link_round_trip_for_the_sample_and_every_scenario():
    """F-1: decodeMonth(encodeMonth(m)) validated by api.run_save gives a scenario equal to m."""
    samples = [json.loads((ROOT / "docs" / "sample.json").read_text()),
               json.loads((ROOT / "docs" / "sample-month.json").read_text())]
    scenarios = json.loads((ROOT / "docs" / "scenarios.json").read_text())
    if isinstance(scenarios, dict):
        samples.extend(v for v in scenarios.values() if isinstance(v, dict) and "transactions" in v)
    elif isinstance(scenarios, list):
        samples.extend(v for v in scenarios if isinstance(v, dict) and "transactions" in v)

    for sc in samples:
        envelope = run_js(
            f"const sc = {json.dumps(sc)}; const link = X.encodeMonth(sc);"
            "const back = X.decodeMonth(link);"
            "console.log(JSON.stringify(back));")
        assert isinstance(envelope, dict), envelope
        assert envelope.get("format") == "payday-replay-save"
        assert envelope.get("version") == 1
        assert "scenario" in envelope
        # The decoded envelope must validate like a save file, and round-trip to the same scenario.
        res = _validate(json.dumps(envelope))
        assert res.get("ok"), res
        # Validate the original the same way; the normalised scenarios must match byte for byte.
        orig = _validate(json.dumps({"format": "payday-replay-save", "version": 1, "scenario": sc}))
        assert orig.get("ok"), orig
        assert res["scenario"] == orig["scenario"]


def test_link_has_the_live_address_and_no_padding():
    sc = json.loads((ROOT / "docs" / "sample.json").read_text())
    out = run_js(
        f"const sc = {json.dumps(sc)}; const link = X.encodeMonth(sc);"
        "console.log(JSON.stringify(link));")
    assert isinstance(out, str)
    # The payload only: encodeMonth returns the envelope encoded, the interface prefixes the address.
    assert "=" not in out, "base64url must have no padding"
    assert "+" not in out and "/" not in out, "base64url uses - and _"


def test_live_address_prefix_is_the_pinned_one():
    """The address the interface builds (checked in smoke) starts with the live Pages URL + #m=."""
    # exports.js exports the base so the interface and the test agree on the one address.
    out = run_js("console.log(JSON.stringify(X.SHARE_LINK_BASE));")
    assert out == "https://alenza.dev/payday-replay/#m="


def test_decode_rejects_garbage_without_throwing():
    """F-2: decodeMonth returns null (never throws) for anything that is not base64url JSON."""
    import base64

    def b64url(s: str) -> str:
        return base64.urlsafe_b64encode(s.encode("utf-8")).decode("ascii").rstrip("=")

    cases = [
        "",
        "!!!",
        b64url("not json"),
        b64url("[1,2]"),
        "a" * 200000,
    ]
    # The big string is passed on stdin so the Node argument list never overflows.
    out = run_js(
        "const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
        "const got = cases.map(c => { try { const r = X.decodeMonth(c); return r === null ? 'null' : typeof r; }"
        " catch (e) { return 'THREW:' + e.message; } });"
        "console.log(JSON.stringify(got));",
        imports="import { createRequire } from 'module';\nconst require = createRequire(import.meta.url);",
        stdin=json.dumps(cases))
    for c, g in zip(cases, out):
        assert not g.startswith("THREW"), (c[:40], g)
        assert g == "null", (c[:40], g)


# ---------- Requirement 3: QIF export ----------

def _rand_scenario(rng: random.Random) -> dict:
    n = rng.randint(1, 8)
    txs = []
    for i in range(n):
        day = rng.randint(1, 30)
        dollars = rng.randint(1, 5000)
        cents = rng.randint(0, 99)
        out = rng.random() < 0.7
        amt = f"{'-' if out else ''}{dollars}.{cents:02d}"
        label = rng.choice(["Rent share", "Groceries", "Pay\ncheck", "Odd^label", "Bus pass", "Café ☕"])
        kind = "fixed" if out else "income"
        tx = {"id": f"t{i}", "label": label, "amount": amt, "day": day, "kind": kind}
        if kind == "income":
            tx["delayable"] = True
        txs.append(tx)
    return {"name": "Made up", "start_balance": f"{rng.randint(0, 9999)}.00",
            "horizon_days": 30, "ghost_delay_days": rng.randint(0, 5), "transactions": txs}


def test_qif_export_reads_back_through_qif_to_rows():
    """F-3: 200 made-up months, reading the export back with qifToRows gives one row per entry
    with the same label text, the same amount text and the right ISO date."""
    import api
    rng = random.Random(1717)
    starts = ["2028-02-29", "2026-12-31", "1990-01-01", "2099-12-01",
              "2024-02-28", "2025-03-30", "2027-11-15", "2000-02-29"]
    for n in range(200):
        sc = _rand_scenario(rng)
        # Only validate-able months are exported; skip ones the model rejects.
        res = json.loads(api.run_save(json.dumps({"format": "payday-replay-save", "version": 1, "scenario": sc})))
        if not res.get("ok"):
            continue
        start = starts[n % len(starts)] if n < len(starts) else rng.choice(starts)
        rows = run_js(
            f"const sc = {json.dumps(sc)};"
            f"const qif = X.scenarioToQif(sc, {json.dumps(start)});"
            "console.log(JSON.stringify([qif.startsWith('!Type:Bank'), QB.qifToRows(qif)]));",
            imports=f"import {{ qifToRows }} from {json.dumps(BILLS)};\nconst QB = {{ qifToRows }};")
        begins_ok, back = rows
        assert begins_ok, "QIF must begin !Type:Bank"
        assert len(back) == len(sc["transactions"]), (len(back), len(sc["transactions"]))
        # Expected ISO date for each entry, counted locally from the start.
        import datetime
        y, m, d = (int(x) for x in start.split("-"))
        base = datetime.date(y, m, d)
        for tx, row in zip(sc["transactions"], back):
            expect_iso = (base + datetime.timedelta(days=tx["day"] - 1)).isoformat()
            assert row["date"] == expect_iso, (tx["day"], start, row["date"], expect_iso)
            # label cleaned of line breaks and carets
            clean = tx["label"].replace("\n", " ").replace("\r", " ").replace("^", " ")
            assert row["desc"] == clean.strip(), (tx["label"], row["desc"])
            # amount kept exactly as stored
            assert row["amount"] == tx["amount"], (tx["amount"], row["amount"])


def test_qif_export_cleans_line_breaks_and_carets_in_labels():
    sc = {"name": "clean", "start_balance": "100.00", "horizon_days": 30, "ghost_delay_days": 0,
          "transactions": [
              {"id": "a", "label": "Rent\nshare^two", "amount": "-50.00", "day": 1, "kind": "fixed"},
              {"id": "b", "label": "Pay\r\ncheck", "amount": "200.00", "day": 5, "kind": "income", "delayable": True}]}
    out = run_js(
        f"const sc = {json.dumps(sc)};"
        f"const qif = X.scenarioToQif(sc, '2026-01-01');"
        "console.log(JSON.stringify(qif));")
    assert "\nPRent share two\n" in out, out
    assert "\nPPay check\n" in out, out
    # No raw caret in the middle of a record field, and one terminating ^ per entry.
    assert out.count("\n^\n") + (1 if out.rstrip().endswith("^") else 0) >= 2, out
