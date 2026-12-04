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
    assert got == {"sample": None, "delay": None, "buffer": None, "replay": False, "evidence": False, "start": None, "ignored": []}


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
    # Part A (Requirement 10.18): any whole dollar 0 to 1000 is accepted, not only the four presets.
    for b in (0, 25, 50, 75, 100, 1, 999, 1000):
        assert deeplink(f"?buffer={b}")["buffer"] == b


def test_deeplink_buffer_75_is_a_custom_whole_dollar():
    got = deeplink("?buffer=75&delay=2&replay=1")
    assert got["buffer"] == 75 and got["delay"] == 2 and got["replay"] is True and got["ignored"] == []


def test_deeplink_buffer_out_of_range_or_not_whole_is_ignored_and_named():
    # 1001 (over 1000), -1 (negative) and 12.5 (not whole) are each ignored and named (Requirement 10.18).
    for bad in ("1001", "-1", "12.5"):
        got = deeplink(f"?buffer={bad}")
        assert got["buffer"] is None, (bad, got)
        ig = got["ignored"][0]
        assert ig["param"] == "buffer" and ig["value"] == bad, (bad, got)
        assert "whole dollar" in ig["reason"] and "0 to 1000" in ig["reason"], (bad, got)


def test_deeplink_invalid_delay_is_ignored_and_named():
    got = deeplink("?delay=9")
    assert got["delay"] is None
    assert len(got["ignored"]) == 1
    ig = got["ignored"][0]
    assert ig["param"] == "delay" and ig["value"] == "9"
    assert "0 to 5" in ig["reason"]


def test_deeplink_invalid_buffer_is_ignored_and_named():
    # 33 is a whole dollar in range, so under the new rule (10.18) it is now ACCEPTED as a custom cushion.
    assert deeplink("?buffer=33")["buffer"] == 33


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
    assert got == {"sample": None, "delay": None, "buffer": None, "replay": False, "evidence": False, "start": None, "ignored": []}
    got2 = deeplink("?v=14&delay=2")
    assert got2["delay"] == 2 and got2["ignored"] == [] and got2["sample"] == "demo"


def test_deeplink_repeated_parameter_first_wins():
    assert deeplink("?delay=2&delay=4")["delay"] == 2
    assert deeplink("?sample=student&sample=freelancer")["sample"] == "student"
    assert deeplink("?buffer=25&buffer=100")["buffer"] == 25


# ---- start parameter (Requirement 10.14) ----

def test_deeplink_start_accepts_a_real_iso_date():
    got = deeplink("?start=2026-12-04&delay=2")
    assert got["start"] == "2026-12-04" and got["ignored"] == [], got


def test_deeplink_start_absent_is_null():
    assert deeplink("")["start"] is None
    assert deeplink("?delay=2").get("start") is None


def test_deeplink_start_leap_day_is_accepted():
    assert deeplink("?start=2028-02-29")["start"] == "2028-02-29"


def test_deeplink_start_invalid_is_ignored_and_named():
    for bad in ("2026-13-40", "2026-02-30", "not-a-date", "12/04/2026", "2026-2-4"):
        got = deeplink(f"?start={bad}")
        assert got["start"] is None, (bad, got)
        assert any(ig["param"] == "start" and ig["value"] == bad for ig in got["ignored"]), (bad, got)


# ---- buildDeepLink (Requirement 10.13) ----

def build_then_parse(state):
    """Round trip: buildDeepLink(state) -> parseDeepLink(the url's query) and return the parsed settings."""
    body = (f"const u = R.buildDeepLink({json.dumps(state)});"
            f"const q = new URL(u).search;"
            f"console.log(JSON.stringify([u, R.parseDeepLink(q)]))")
    return run_js(body)


def test_build_deep_link_points_at_the_live_site_and_round_trips():
    url, parsed = build_then_parse({"sample": "demo", "delay": 3, "buffer": 100, "replay": True, "start": None})
    assert url.startswith("https://alenza.dev/payday-replay/"), url
    assert parsed["sample"] == "demo" and parsed["delay"] == 3 and parsed["buffer"] == 100 and parsed["replay"] is True
    assert parsed["ignored"] == [], parsed


def test_build_deep_link_only_uses_accepted_parameters():
    url, _ = build_then_parse({"sample": "demo", "delay": 2, "buffer": 0, "replay": False, "start": "2026-12-04"})
    from urllib.parse import urlparse, parse_qs
    keys = set(parse_qs(urlparse(url).query).keys())
    assert keys <= {"sample", "delay", "buffer", "replay", "start"}, keys


def test_build_deep_link_round_trips_every_sample_and_setting():
    # buildDeepLink omits default-equal values (delay 0, buffer 0, replay false) to keep links short;
    # parseDeepLink returns None for an absent delay/buffer, which the app reads as that default. So a
    # round trip is checked against the default when a value was omitted.
    for sid in ("demo", "student", "hourly-worker", "freelancer", "multiple-paychecks", "bills-exceed-funds", "deposit-outside-window"):
        for delay in (0, 2, 5):
            for buffer in (0, 25, 100):
                for replay in (False, True):
                    st = {"sample": sid, "delay": delay, "buffer": buffer, "replay": replay, "start": None}
                    _, parsed = build_then_parse(st)
                    assert parsed["sample"] == sid, (st, parsed)
                    assert (parsed["delay"] if parsed["delay"] is not None else 0) == delay, (st, parsed)
                    assert (parsed["buffer"] if parsed["buffer"] is not None else 0) == buffer, (st, parsed)
                    assert parsed["replay"] == replay, (st, parsed)
                    assert parsed["ignored"] == [], (st, parsed)


def test_build_deep_link_carries_the_start_date():
    _, parsed = build_then_parse({"sample": "demo", "delay": 0, "buffer": 0, "replay": False, "start": "2028-02-29"})
    assert parsed["start"] == "2028-02-29", parsed


def test_build_deep_link_carries_a_custom_whole_dollar_buffer():
    # Part A (Requirement 10.18): a non-preset whole dollar cushion round-trips.
    for b in (75, 1, 333, 1000):
        url, parsed = build_then_parse({"sample": "demo", "delay": 0, "buffer": b, "replay": False, "start": None})
        assert f"buffer={b}" in url, (b, url)
        assert parsed["buffer"] == b, (b, parsed)
        assert parsed["ignored"] == [], (b, parsed)


def test_build_deep_link_omits_the_start_when_empty():
    url, parsed = build_then_parse({"sample": "demo", "delay": 0, "buffer": 0, "replay": False, "start": None})
    assert "start=" not in url, url
    assert parsed["start"] is None, parsed


# ---- dayLabel (Requirement 6.42) ----

def day_label(day, start):
    return run_js(f"console.log(JSON.stringify(R.dayLabel({json.dumps(day)}, {json.dumps(start)})))")


def test_day_label_empty_start_is_plain_day():
    assert day_label(1, "") == "day 1"
    assert day_label(9, None) == "day 9"
    assert day_label(30, "") == "day 30"


def test_day_label_day_one_is_the_start_date():
    assert day_label(1, "2026-12-04") == "day 1 (Dec 4)"


def test_day_label_counts_forward_in_local_time():
    # day 9 is 8 days after Dec 4 2026 -> Dec 12.
    assert day_label(9, "2026-12-04") == "day 9 (Dec 12)"


def test_day_label_crosses_a_month_end():
    # Start Jan 31 2026; day 2 is Feb 1.
    assert day_label(2, "2026-01-31") == "day 2 (Feb 1)"
    # Start Dec 30 2026; day 3 is Jan 1 2027.
    assert day_label(3, "2026-12-30") == "day 3 (Jan 1)"


def test_day_label_leap_day_2028():
    # Start Feb 28 2028 (a leap year); day 2 is Feb 29, day 3 is Mar 1.
    assert day_label(2, "2028-02-28") == "day 2 (Feb 29)"
    assert day_label(3, "2028-02-28") == "day 3 (Mar 1)"


def test_day_label_invalid_start_falls_back_to_plain_day():
    for bad in ("2026-13-40", "not-a-date", "2026-02-30"):
        assert day_label(5, bad) == "day 5", bad


# ---- qifToRows (Requirement 7.23) ----

def qif_rows(text):
    script = (f"import {{ qifToRows }} from {json.dumps((ROOT / 'docs' / 'bills.js').as_uri())};\n"
              f"console.log(JSON.stringify(qifToRows({json.dumps(text)})))")
    out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


QIF_ONE = "!Type:Bank\nD1/3'26\nT-1,450.00\nPElmwood Property Rent\n^\n"


def test_qif_parses_a_single_record():
    rows = qif_rows(QIF_ONE)
    assert len(rows) == 1, rows
    r = rows[0]
    assert r["date"] == "2026-01-03", r
    assert r["desc"] == "Elmwood Property Rent", r
    assert r["amount"] == "-1,450.00", r  # amount as written, no cents math in JS


def test_qif_reads_both_date_forms():
    two = "!Type:Bank\nD1/9/2026\nT-65.00\nPBrightwave Wireless\n^\nD2/9'26\nT-65.00\nPBrightwave Wireless\n^\n"
    rows = qif_rows(two)
    assert [r["date"] for r in rows] == ["2026-01-09", "2026-02-09"], rows


def test_qif_positive_amount_is_income_sign_preserved():
    pay = "!Type:Bank\nD1/14'26\nT2,100.00\nPNorthbank Payroll Deposit\n^\n"
    r = qif_rows(pay)[0]
    assert r["amount"] == "2,100.00", r   # positive T -> money in, sign kept as written
    assert r["desc"] == "Northbank Payroll Deposit", r


def test_qif_uses_memo_when_payee_missing():
    rec = "!Type:Bank\nD3/1/2026\nT-40.00\nMCity Water Utility\n^\n"
    assert qif_rows(rec)[0]["desc"] == "City Water Utility", qif_rows(rec)


def test_qif_ignores_blank_and_header_only_records():
    assert qif_rows("!Type:Bank\n") == []
    assert qif_rows("") == []


def test_qif_fixture_round_trips_record_count():
    text = (ROOT / "tests" / "fixtures" / "sample.qif").read_text()
    rows = qif_rows(text)
    assert len(rows) == 8, rows
    assert all(set(r) >= {"date", "desc", "amount"} for r in rows), rows
    # Two-digit apostrophe years and four-digit years both normalise to 2026.
    assert all(r["date"].startswith("2026-") for r in rows), rows


def test_qif_1986_sample_file_reads_bills_and_paychecks():
    # Part C (Requirement 6.54): the bundled 1986 QIF is read by qifToRows the same way the app reads it.
    text = (ROOT / "docs" / "sample-1986.qif").read_text()
    rows = qif_rows(text)
    assert len(rows) == 20, len(rows)
    descs = [r["desc"] for r in rows]
    assert any("Maple Grove" in d for d in descs), descs
    assert any("Hydro" in d for d in descs), descs
    assert any("Bell" in d for d in descs), descs
    assert any("Payroll" in d for d in descs), descs
    # Dates are in 1985/1986 (five months), parsed from padded Quicken forms.
    assert all(r["date"].startswith(("1985-", "1986-")) for r in rows), rows


# ---- resultScrollTarget (Requirement 6.50) ----

def result_scroll_target(result_h, viewport_h):
    return run_js(f"console.log(JSON.stringify(R.resultScrollTarget({result_h}, {viewport_h})))")


def test_result_scroll_target_prefers_verdict_for_tall_boxes():
    # Taller than the viewport minus 24 px: scroll the verdict to the top instead of centring.
    assert result_scroll_target(768, 640) == "verdict"
    assert result_scroll_target(617, 640) == "verdict"
    # At or under the viewport minus 24 px: centre the box as before.
    assert result_scroll_target(616, 640) == "result"
    assert result_scroll_target(364, 640) == "result"


# ---- slotWriteAllowed (Requirement 10.16) ----

def slot_write_allowed(checked, deep_active, held):
    body = (f"console.log(JSON.stringify(R.slotWriteAllowed("
            f"{{checked: {json.dumps(checked)}, deepActive: {json.dumps(deep_active)}, held: {json.dumps(held)}}})))")
    return run_js(body)


def test_slot_write_allowed_truth_table():
    # Writing is allowed only when the box is ticked, no deep link is active, and the slot is not held.
    for checked in (True, False):
        for deep_active in (True, False):
            for held in (True, False):
                got = slot_write_allowed(checked, deep_active, held)
                want = checked is True and deep_active is False and held is False
                assert got is want, (checked, deep_active, held, got)
    # Spell out the named cases from the spec.
    assert slot_write_allowed(False, False, False) is False   # never when unchecked
    assert slot_write_allowed(True, False, True) is False      # never while held
    assert slot_write_allowed(True, True, False) is False      # never while a deep link is active
    assert slot_write_allowed(True, False, False) is True      # the only true case


# ---- rowsKey (Requirement 10.17) ----

SAMPLE_SCENARIO = {
    "name": "Student month",
    "start_balance": "540.00",
    "horizon_days": 30,
    "ghost_delay_days": 2,
    "min_buffer": "0.00",
    "transactions": [
        {"id": "rent", "label": "Rent share", "amount": "-350.00", "day": 2, "kind": "fixed"},
        {"id": "phones", "label": "Headphones", "amount": "-95.00", "day": 3, "kind": "flexible", "alt_day": 11},
        {"id": "pay", "label": "Paycheck", "amount": "600.00", "day": 8, "kind": "income", "delayable": True},
    ],
}


def rows_key(scenario):
    return run_js(f"console.log(JSON.stringify(R.rowsKey({json.dumps(scenario)})))")


def test_rows_key_ignores_settings_and_name():
    import copy
    base = rows_key(SAMPLE_SCENARIO)
    # Differing only by ghost_delay_days, min_buffer and name gives the same key.
    other = copy.deepcopy(SAMPLE_SCENARIO)
    other["ghost_delay_days"] = 5
    other["min_buffer"] = "100.00"
    other["name"] = "Renamed month"
    assert rows_key(other) == base, (rows_key(other), base)

    # A changed transaction amount gives a different key.
    amt = copy.deepcopy(SAMPLE_SCENARIO)
    amt["transactions"][0]["amount"] = "-351.00"
    assert rows_key(amt) != base

    # A changed alt_day gives a different key.
    alt = copy.deepcopy(SAMPLE_SCENARIO)
    alt["transactions"][1]["alt_day"] = 12
    assert rows_key(alt) != base

    # A changed start_balance gives a different key.
    sb = copy.deepcopy(SAMPLE_SCENARIO)
    sb["start_balance"] = "541.00"
    assert rows_key(sb) != base

    # A changed horizon_days gives a different key.
    hz = copy.deepcopy(SAMPLE_SCENARIO)
    hz["horizon_days"] = 29
    assert rows_key(hz) != base


# ---- customBufferProblem (Requirement 9.11) ----

def custom_buffer_problem(value):
    return run_js(f"console.log(JSON.stringify(R.customBufferProblem({json.dumps(value)})))")


def test_custom_buffer_whole_numbers_in_range_have_no_problem():
    for v in ("0", "1", "25", "750", "1000", 0, 500, 1000):
        assert custom_buffer_problem(v) is None, v


def test_custom_buffer_out_of_range_has_a_readable_problem():
    for v in ("1001", "-1", "2000", 1001, -5):
        msg = custom_buffer_problem(v)
        assert isinstance(msg, str) and msg, v
        assert "0 to 1000" in msg, (v, msg)


def test_custom_buffer_non_whole_or_empty_has_a_readable_problem():
    for v in ("12.5", "", "abc", "1.00", "10.5", "  "):
        msg = custom_buffer_problem(v)
        assert isinstance(msg, str) and msg, v
        assert "whole" in msg.lower() or "dollar" in msg.lower(), (v, msg)


# ---- buildPlanText (Requirement 6.53) ----

def build_plan_text(ctx):
    return run_js(f"console.log(JSON.stringify(R.buildPlanText({json.dumps(ctx)})))")


def _plan_ctx(**over):
    ctx = {
        "name": "Student month",
        "delayDays": 2,
        "cushionLabel": "$0",
        "verdict": "REPLAY CLEAR",
        "onTimeLow": "-$85.00",
        "ghostLow": "-$130.00",
        "replayLow": "$65.00",
        "ending": "$470.00",
        "moves": [
            {"label": "Headphones", "fromDay": 3, "toDay": 11, "fromLabel": "day 3", "toLabel": "day 11"},
            {"label": "Equipment", "fromDay": 5, "toDay": 12, "fromLabel": "day 5", "toLabel": "day 12"},
        ],
    }
    ctx.update(over)
    return ctx


def test_plan_text_has_the_demo_month_strings():
    text = build_plan_text(_plan_ctx())
    for s in ("Headphones", "day 3 to day 11", "Equipment", "day 5 to day 12", "-$130.00", "$65.00"):
        assert s in text, (s, text)
    # Title names the month, the delay and the cushion.
    assert "Student month" in text
    assert "2 day" in text
    assert "$0" in text
    # The four tile strings appear.
    assert "-$85.00" in text and "$470.00" in text
    # The verdict sentence appears.
    assert "REPLAY CLEAR" in text
    # The closing honest-model line appears.
    low = text.lower()
    assert "no fees" in low and "interest" in low and ("pending holds" in low or "pending" in low)


def test_plan_text_move_line_wording():
    text = build_plan_text(_plan_ctx())
    assert "Move Headphones from day 3 to day 11" in text, text
    assert "Move Equipment from day 5 to day 12" in text, text


def test_plan_text_uses_calendar_date_labels_when_given():
    ctx = _plan_ctx(moves=[{"label": "Headphones", "fromDay": 3, "toDay": 11,
                            "fromLabel": "day 3 (Dec 6)", "toLabel": "day 11 (Dec 14)"}])
    text = build_plan_text(ctx)
    assert "Move Headphones from day 3 (Dec 6) to day 11 (Dec 14)" in text, text


def test_plan_text_one_line_per_move():
    ctx = _plan_ctx()
    text = build_plan_text(ctx)
    move_lines = [ln for ln in text.splitlines() if ln.startswith("Move ")]
    assert len(move_lines) == 2, move_lines
