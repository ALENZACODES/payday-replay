import json

import pytest

from api import analyze, load_save, run, run_save


def test_run_sample(sample):
    out = json.loads(run(json.dumps(sample)))
    assert out["ok"] and out["verdict"] == "REPLAY CLEAR"
    assert out["worst_before"] == -13000
    assert out["message"] == "2 authorized changes lift the worst balance from -$130.00 to $65.00."


def test_one_change_uses_singular_wording(sample):
    sample = dict(sample, ghost_delay_days=0)
    out = json.loads(run(json.dumps(sample)))
    assert out["ok"] and len(out["replay"]["moves"]) == 1
    assert out["message"].startswith("1 authorized change lifts the worst balance from -$85.00 to ")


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


# ---------- Defect 3: load_save / run_save ----------

def test_load_save_accepts_raw_scenario(sample):
    result = load_save(json.dumps(sample))
    assert result["ok"]
    assert result["verdict"] == "REPLAY CLEAR"


def test_load_save_accepts_save_object(sample):
    save_obj = {
        "format": "payday-replay-save",
        "version": 1,
        "saved": "2026-01-01T00:00:00Z",
        "scenario": sample,
        "replay": {"verdict": "WRONG", "worst": 0, "moves": []},
    }
    result = load_save(json.dumps(save_obj))
    assert result["ok"]
    # Must re-run engine, not trust stored replay.
    assert result["verdict"] == "REPLAY CLEAR"


def test_load_save_rejects_wrong_format(sample):
    bad = {"format": "some-other-app", "version": 1, "scenario": sample}
    result = load_save(json.dumps(bad))
    assert result["ok"] is False
    assert any("format" in e for e in result["errors"])


def test_load_save_rejects_unsupported_version(sample):
    bad = {"format": "payday-replay-save", "version": 2, "scenario": sample}
    result = load_save(json.dumps(bad))
    assert result["ok"] is False
    assert any("version" in e for e in result["errors"])


def test_load_save_rejects_non_object_root():
    result = load_save(json.dumps([1, 2, 3]))
    assert result["ok"] is False
    assert any("object" in e for e in result["errors"])


def test_load_save_rejects_missing_transactions():
    result = load_save(json.dumps({"start_balance": "100"}))
    assert result["ok"] is False


def test_load_save_rejects_non_list_transactions():
    result = load_save(json.dumps({"start_balance": "100", "transactions": "oops"}))
    assert result["ok"] is False


def test_load_save_rejects_oversized_text(sample):
    text = json.dumps(sample)
    big = text + " " * (201 * 1024)
    result = load_save(big)
    assert result["ok"] is False
    assert any("200" in e or "KB" in e for e in result["errors"])


def test_load_save_never_trusts_stored_replay(sample):
    save_obj = {
        "format": "payday-replay-save",
        "version": 1,
        "scenario": sample,
        "replay": {"worst": 999_999_999, "verdict": "CLEAR", "moves": []},
    }
    result = load_save(json.dumps(save_obj))
    assert result["ok"]
    # real worst_before is -130.00 = -13000 cents
    assert result["worst_before"] == -13000


def test_run_save_returns_json_string(sample):
    out = json.loads(run_save(json.dumps(sample)))
    assert out["ok"]


# ---------- save-import unwrapping must match what was validated ----------

def _nested(sample):
    """A valid raw scenario that also carries a stray nested 'scenario' object."""
    bad = dict(sample)
    bad["scenario"] = {"name": "oops", "transactions": []}
    return bad


def test_load_save_returns_the_validated_scenario(sample):
    out = load_save(json.dumps(sample))
    assert out["ok"]
    sc = out["scenario"]
    assert sc["name"] == sample["name"]
    assert len(sc["transactions"]) == len(sample["transactions"])
    # The returned scenario analyses to the same numbers as the original.
    again = analyze(sc)
    assert again["worst_before"] == out["worst_before"]
    assert again["replay"]["worst"] == out["replay"]["worst"]
    assert again["verdict"] == out["verdict"]


def test_nested_scenario_key_is_dropped_from_a_raw_scenario(sample):
    out = load_save(json.dumps(_nested(sample)))
    assert out["ok"]
    assert "scenario" in out and "scenario" not in out["scenario"]
    assert len(out["scenario"]["transactions"]) == len(sample["transactions"])
    assert out["scenario"]["name"] == sample["name"]


def test_envelope_returns_inner_scenario_only(sample):
    env = {"format": "payday-replay-save", "version": 1, "scenario": sample,
           "extra": {"transactions": []}, "replay": {"verdict": "WRONG"}}
    out = load_save(json.dumps(env))
    assert out["ok"]
    assert len(out["scenario"]["transactions"]) == len(sample["transactions"])
    assert set(out["scenario"]) == {"name", "start_balance", "horizon_days",
                                    "ghost_delay_days", "transactions"}


def test_returned_scenario_drops_unread_keys(sample):
    s = json.loads(json.dumps(sample))
    s["transactions"][0]["note"] = {"deep": [1, 2, 3]}
    out = load_save(json.dumps(s))
    assert out["ok"]
    assert all("note" not in t for t in out["scenario"]["transactions"])


@pytest.mark.parametrize("version", [True, False, 1.0, "1", [1], {"v": 1}, None, 2, 0, -1])
def test_malformed_save_versions_are_rejected(sample, version):
    env = {"format": "payday-replay-save", "version": version, "scenario": sample}
    out = load_save(json.dumps(env))
    assert not out["ok"], version
    assert any("version" in e for e in out["errors"])


def test_failed_import_returns_no_scenario(sample):
    env = {"format": "payday-replay-save", "version": True, "scenario": sample}
    assert "scenario" not in load_save(json.dumps(env))
    assert "scenario" not in load_save("{}")
    assert "scenario" not in load_save("[]")


def test_missing_version_is_rejected(sample):
    env = {"format": "payday-replay-save", "scenario": sample}
    assert not load_save(json.dumps(env))["ok"]
