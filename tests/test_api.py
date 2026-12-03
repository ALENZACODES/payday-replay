import json

from api import analyze, run


def test_run_sample(sample):
    out = json.loads(run(json.dumps(sample)))
    assert out["ok"] and out["verdict"] == "REPLAY CLEAR"
    assert out["worst_before"] == -13000
    assert out["message"] == "2 authorized changes lift the worst balance from -$130.00 to $65.00."


def test_run_bad_json_and_bad_data():
    assert json.loads(run("{nope"))["errors"] == ["Save file is not valid JSON"]
    out = json.loads(run(json.dumps({"start_balance": "x"})))
    assert out["ok"] is False and out["errors"]


def test_clear_and_no_safe_verdicts():
    clear = analyze({"start_balance": "100", "transactions": [
        {"id": "a", "label": "A", "amount": "-5", "day": 3, "kind": "fixed"}]})
    assert clear["verdict"] == "CLEAR"
    bad = analyze({"start_balance": "0", "transactions": [
        {"id": "a", "label": "A", "amount": "-5", "day": 3, "kind": "fixed"}]})
    assert bad["verdict"] == "NO SAFE REPLAY" and "-$5.00" in bad["message"]


# ---------- task 13: outside_window_labels ----------

def test_outside_window_labels_absent_when_no_ghost(sample):
    # With no ghost delay every timeline has an empty outside_window.
    no_ghost = dict(sample, ghost_delay_days=0)
    out = analyze(no_ghost)
    for tl in out["baseline"]:
        assert tl["outside_window_labels"] == []


def test_outside_window_labels_present_when_deposit_pushed_past_horizon():
    # Paycheck on day 29 with a 2-day delay lands on day 31, past the 30-day horizon.
    sc = {
        "start_balance": "500",
        "horizon_days": 30,
        "ghost_delay_days": 2,
        "transactions": [
            {"id": "pay", "label": "Paycheck", "amount": "600", "day": 29,
             "kind": "income", "delayable": True},
        ],
    }
    out = analyze(sc)
    on_time, ghost = out["baseline"]
    assert on_time["outside_window_labels"] == []
    assert ghost["outside_window_labels"] == ["Paycheck"]


def test_outside_window_labels_multiple_excluded():
    # Two deposits both pushed past a 7-day horizon.
    sc = {
        "start_balance": "1000",
        "horizon_days": 7,
        "ghost_delay_days": 3,
        "transactions": [
            {"id": "p1", "label": "Paycheck A", "amount": "300", "day": 6,
             "kind": "income", "delayable": True},
            {"id": "p2", "label": "Paycheck B", "amount": "400", "day": 7,
             "kind": "income", "delayable": True},
        ],
    }
    out = analyze(sc)
    ghost = out["baseline"][1]
    assert set(ghost["outside_window_labels"]) == {"Paycheck A", "Paycheck B"}


# ---------- task 14: save-file round-trip (req 5.2) ----------

def test_save_file_roundtrip_gives_fresh_numbers(sample):
    """Loading a save file and re-running analyze must produce the same numbers
    as a fresh run, even if the stored replay summary in the save file is wrong."""
    fresh = analyze(sample)

    # Build a save file as app.js would write it, with deliberately wrong
    # stored replay numbers that must be ignored on import.
    save_file = {
        "format": "payday-replay-save",
        "version": 1,
        "saved": "2026-01-01T00:00:00.000Z",
        "scenario": sample,
        "replay": {
            "verdict": "WRONG",
            "moves": [],
            "worst": 999999999,  # intentionally wrong
        },
    }

    # The browser calls analyze(data["scenario"] or data) on import.
    imported = analyze(save_file.get("scenario") or save_file)

    assert imported["ok"]
    assert imported["verdict"] == fresh["verdict"]
    assert imported["worst_before"] == fresh["worst_before"]
    assert imported["replay"]["worst"] == fresh["replay"]["worst"]
    assert imported["replay"]["changes"] == fresh["replay"]["changes"]
    assert imported["replay"]["moves"] == fresh["replay"]["moves"]
