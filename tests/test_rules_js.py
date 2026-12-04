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


# ---- replayBalanceNote (Requirement 6.29) ----

def _result(feasible, tl0_worst, tl0_day, tl1_worst=None, tl1_day=None):
    """A minimal analyze()-shaped result: only the fields replayBalanceNote reads."""
    timelines = [{"worst": tl0_worst, "worst_day": tl0_day}]
    if tl1_worst is not None:
        timelines.append({"worst": tl1_worst, "worst_day": tl1_day})
    return {"replay": {"feasible": feasible, "timelines": timelines}}


def balance_note(result):
    return run_js(f"console.log(JSON.stringify(R.replayBalanceNote({json.dumps(result)})))")


def test_replay_balance_note_feasible_is_the_proposed_schedule_wording():
    note = balance_note(_result(True, 6500, 7, 6500, 7))
    assert note.startswith("Replay balance: the proposed schedule")
    assert "still short" not in note


def test_replay_balance_note_names_the_late_timeline_when_on_time_is_fine():
    """delay=3 demo month: on-time replay all >= 0, late timeline goes to -$30.00 on day 11."""
    note = balance_note(_result(False, 11000, 7, -3000, 11))
    assert note == ("Replay balance: the closest option, on time. "
                    "It goes short in the late-paycheck timeline (lowest -$30.00 on day 11).")
    assert "still short" not in note


def test_replay_balance_note_says_on_time_when_the_on_time_column_itself_goes_short():
    note = balance_note(_result(False, -8500, 7, -13000, 11))
    assert "on time" in note and "-$85.00" in note and "day 7" in note
    # It must point at the on-time balance (the column shown), not blame only the late timeline.
    assert "late-paycheck timeline" not in note


def test_replay_balance_note_single_timeline_short_on_time():
    note = balance_note(_result(False, -2000, 4))
    assert "-$20.00" in note and "day 4" in note


def _result_delay(feasible, tl0_worst, tl0_day, tl1_worst, tl1_day, ghost_delay):
    """A minimal analyze()-shaped result that also carries ghost_delay, for the under-cushion branch."""
    return {"ghost_delay": ghost_delay, "replay": {"feasible": feasible, "timelines": [
        {"worst": tl0_worst, "worst_day": tl0_day},
        {"worst": tl1_worst, "worst_day": tl1_day}]}}


def test_replay_balance_note_under_cushion_names_the_late_timeline_with_its_own_number():
    """buffer=100 delay=2 replay=1: on-time low is $110.00, but the $65.00 low belongs to the
    late-paycheck timeline. The caption must name that timeline and use its number, not call it on time."""
    note = balance_note(_result_delay(False, 11000, 7, 6500, 9, 2))
    assert "$65.00" in note and "day 9" in note, note
    assert "the late-paycheck timeline, 2 days late" in note, note
    # It must not attribute the $65.00 low to the on-time timeline.
    assert not note.rstrip(".").endswith("on time"), note
    assert "lowest $110.00" not in note, note


def test_replay_balance_note_under_cushion_names_on_time_when_on_time_holds_the_low():
    """When the on-time timeline itself holds the lowest (still at/above zero but under the cushion)."""
    note = balance_note(_result_delay(False, 5000, 6, 9000, 9, 3))
    assert "$50.00" in note and "day 6" in note and "on time" in note, note
    assert "late-paycheck timeline" not in note, note


# ---- cushionVerdictNote (Requirement 9.9) ----

def cushion_verdict(worst_before, buffer):
    return run_js(f"console.log(JSON.stringify(R.cushionVerdictNote({worst_before}, {buffer})))")


def test_cushion_verdict_above_cushion_is_not_a_warning():
    # Lowest $200.00, cushion $100.00: clear of the cushion, no warning.
    got = cushion_verdict(20000, 10000)
    assert got["warn"] is False, got


def test_cushion_verdict_below_cushion_but_above_zero_warns():
    # Lowest $70.00, cushion $100.00: under the cushion, must warn even though it is above zero.
    got = cushion_verdict(7000, 10000)
    assert got["warn"] is True, got
    assert "cushion" in got["verdict"].lower() or "cushion" in got["message"].lower(), got
    assert "$100.00" in got["message"], got
    assert "LOOKING SAFE" not in got["verdict"], got


def test_cushion_verdict_zero_cushion_never_warns():
    # With no cushion the pre-replay verdict behaves as before: $70.00 above zero is fine.
    got = cushion_verdict(7000, 0)
    assert got["warn"] is False, got


def test_cushion_verdict_below_zero_is_not_the_cushion_branch():
    # A real shortfall (below zero) is handled by the existing SHORTFALL path, not the cushion note.
    got = cushion_verdict(-3000, 10000)
    assert got["warn"] is True, got



# ---- ghostBoredNote (Requirement 6.30) ----

def ghost_bored(delay):
    return run_js(f"console.log(JSON.stringify(R.ghostBoredNote({delay})))")


def test_ghost_bored_delay_zero_keeps_the_original_sentence():
    assert ghost_bored(0) == "Nothing dips below zero. The ghost is bored. Try Ghost Mode to see a late paycheck."


def test_ghost_bored_delay_above_zero_names_the_delay():
    assert ghost_bored(3) == "Nothing dips below zero, even with the paycheck 3 days late. The ghost is bored."
    assert ghost_bored(1) == "Nothing dips below zero, even with the paycheck 1 day late. The ghost is bored."
    assert ghost_bored(5) == "Nothing dips below zero, even with the paycheck 5 days late. The ghost is bored."


# ---- parseDeepLink (Requirement 10) ----

def deeplink(search):
    body = f"console.log(JSON.stringify(R.parseDeepLink({json.dumps(search)})))"
    return run_js(body)


def test_deeplink_empty_has_no_sample_and_no_ignored():
    got = deeplink("")
    assert got == {"sample": None, "delay": None, "buffer": None, "replay": False, "evidence": False, "ignored": []}


def test_deeplink_defaults_sample_to_demo_when_any_recognised_param_present():
    assert deeplink("?delay=3&replay=1")["sample"] == "demo"
    assert deeplink("?evidence=1")["sample"] == "demo"
    assert deeplink("?buffer=100")["sample"] == "demo"


def test_deeplink_delay_3_replay():
    got = deeplink("?delay=3&replay=1")
    assert got["sample"] == "demo" and got["delay"] == 3 and got["replay"] is True
    assert got["evidence"] is False and got["buffer"] is None and got["ignored"] == []


def test_deeplink_delay_2_replay():
    got = deeplink("?delay=2&replay=1")
    assert got["delay"] == 2 and got["replay"] is True and got["ignored"] == []


def test_deeplink_delay_2_buffer_100_replay():
    got = deeplink("?delay=2&buffer=100&replay=1")
    assert got["delay"] == 2 and got["buffer"] == 100 and got["replay"] is True and got["ignored"] == []


def test_deeplink_sample_scenario_id():
    got = deeplink("?sample=bills-exceed-funds")
    assert got["sample"] == "bills-exceed-funds" and got["ignored"] == []
    for sid in ("student", "hourly-worker", "freelancer", "multiple-paychecks", "bills-exceed-funds", "deposit-outside-window", "demo"):
        assert deeplink(f"?sample={sid}")["sample"] == sid


def test_deeplink_evidence():
    got = deeplink("?evidence=1")
    assert got["evidence"] is True and got["sample"] == "demo" and got["ignored"] == []


def test_deeplink_every_delay_0_to_5():
    for d in range(6):
        assert deeplink(f"?delay={d}")["delay"] == d


def test_deeplink_every_valid_buffer():
    for b in (0, 25, 50, 100):
        assert deeplink(f"?buffer={b}")["buffer"] == b


def test_deeplink_invalid_delay_is_ignored_and_named():
    got = deeplink("?delay=9")
    assert got["delay"] is None
    assert len(got["ignored"]) == 1
    ig = got["ignored"][0]
    assert ig["param"] == "delay" and ig["value"] == "9"
    assert "0 to 5" in ig["reason"]


def test_deeplink_invalid_buffer_is_ignored_and_named():
    got = deeplink("?buffer=33")
    assert got["buffer"] is None
    assert got["ignored"][0]["param"] == "buffer" and got["ignored"][0]["value"] == "33"


def test_deeplink_invalid_sample_is_ignored_and_named():
    got = deeplink("?sample=nope")
    assert got["sample"] == "demo"  # falls back to the default, but the bad value is named
    assert got["ignored"][0]["param"] == "sample" and got["ignored"][0]["value"] == "nope"


def test_deeplink_invalid_replay_is_ignored_and_named():
    got = deeplink("?replay=yes")
    assert got["replay"] is False
    assert got["ignored"][0]["param"] == "replay" and got["ignored"][0]["value"] == "yes"


def test_deeplink_unknown_parameters_are_ignored_silently():
    got = deeplink("?v=14")
    assert got == {"sample": None, "delay": None, "buffer": None, "replay": False, "evidence": False, "ignored": []}
    got2 = deeplink("?v=14&delay=2")
    assert got2["delay"] == 2 and got2["ignored"] == [] and got2["sample"] == "demo"


def test_deeplink_repeated_parameter_first_wins():
    assert deeplink("?delay=2&delay=4")["delay"] == 2
    assert deeplink("?sample=student&sample=freelancer")["sample"] == "student"
    assert deeplink("?buffer=25&buffer=100")["buffer"] == 25
