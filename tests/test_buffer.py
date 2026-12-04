"""Minimum cash buffer: buffer 0 changes nothing; a cushion raises the bar."""
import json
import pathlib

import pytest

import api
from model import ValidationError, parse_scenario

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "scenarios"
SNAP = ROOT / "tests" / "fixtures" / "buffer0_snapshot.json"


def _scenario(data):
    return data.get("scenario", data)


# ---------- buffer 0 leaves every fixture identical ----------

def test_buffer_zero_matches_snapshot():
    snapshot = json.loads(SNAP.read_text())
    for name, expected in snapshot.items():
        data = json.loads((FIX / name).read_text())
        out = api.analyze(_scenario(data))
        assert out == expected, f"{name} changed with implicit buffer 0"


def test_explicit_buffer_zero_matches_implicit():
    for f in sorted(FIX.glob("*.json")):
        scenario = _scenario(json.loads(f.read_text()))
        implicit = api.analyze(scenario)
        explicit = api.analyze({**scenario, "min_buffer": "0.00"})
        assert explicit == implicit, f"{f.name} differs when buffer 0 is explicit"


def test_buffer_zero_adds_no_shortfall_when_feasible(sample):
    out = api.analyze({**sample, "min_buffer": "0"})
    assert "shortfall" not in out


# ---------- the demo month with a cushion ----------

def test_demo_buffer_50_is_replay_clear(sample):
    out = api.analyze({**sample, "ghost_delay_days": 2, "min_buffer": "50.00"})
    assert out["verdict"] == "REPLAY CLEAR"
    assert out["replay"]["worst"] == 6500          # low $65.00
    assert "shortfall" not in out


def test_demo_buffer_100_is_no_safe_replay(sample):
    out = api.analyze({**sample, "ghost_delay_days": 2, "min_buffer": "100.00"})
    assert out["verdict"] == "NO SAFE REPLAY"
    sf = out["shortfall"]
    assert sf["lowest"] == 6500                     # lowest achievable $65.00
    assert sf["cash_needed"] == 3500                # $35.00 = 100.00 - 65.00
    assert sf["buffer"] == 10000


# ---------- shortfall fields are complete and sane ----------

def test_shortfall_fields_present(sample):
    out = api.analyze({**sample, "ghost_delay_days": 2, "min_buffer": "100.00"})
    sf = out["shortfall"]
    for key in ("lowest", "first_day", "days", "cash_needed", "buffer"):
        assert key in sf
    assert sf["first_day"] >= 1
    assert sf["days"] >= 1
    assert sf["cash_needed"] == max(0, sf["buffer"] - sf["lowest"])


# ---------- the explanation never names a borrowing product ----------

def test_shortfall_text_never_suggests_borrowing(sample):
    out = api.analyze({**sample, "ghost_delay_days": 2, "min_buffer": "100.00"})
    haystack = json.dumps(out).lower()
    for word in ("loan", "borrow", "credit", "overdraft"):
        assert word not in haystack, f"message contains {word!r}"


def test_buffer_named_in_message(sample):
    out = api.analyze({**sample, "ghost_delay_days": 2, "min_buffer": "100.00"})
    assert "100.00" in out["message"]


# ---------- validation ----------

@pytest.mark.parametrize("bad", ["-5.00", "1000.01", "5000", "12.345", "abc", "$1,0"])
def test_buffer_validation_rejects(sample, bad):
    out = api.analyze({**sample, "min_buffer": bad})
    assert out["ok"] is False
    assert out["errors"]
    # the error should be readable and name the buffer / cushion field
    joined = " ".join(out["errors"]).lower()
    assert "buffer" in joined or "cushion" in joined


def test_buffer_validation_messages_are_readable(sample):
    out = api.analyze({**sample, "min_buffer": "-5.00"})
    assert any("buffer" in e.lower() or "cushion" in e.lower() for e in out["errors"])


def test_buffer_parsed_as_cents():
    sc = parse_scenario({"start_balance": "0", "min_buffer": "25.00",
                         "transactions": [{"label": "x", "amount": "-1.00", "day": 1, "kind": "fixed"}]})
    assert sc.buffer_cents == 2500


def test_buffer_default_zero():
    sc = parse_scenario({"start_balance": "0",
                         "transactions": [{"label": "x", "amount": "-1.00", "day": 1, "kind": "fixed"}]})
    assert sc.buffer_cents == 0


def test_buffer_upper_bound_ok():
    sc = parse_scenario({"start_balance": "0", "min_buffer": "1000.00",
                         "transactions": [{"label": "x", "amount": "-1.00", "day": 1, "kind": "fixed"}]})
    assert sc.buffer_cents == 100000


def test_buffer_above_bound_rejected():
    with pytest.raises(ValidationError):
        parse_scenario({"start_balance": "0", "min_buffer": "1000.01",
                        "transactions": [{"label": "x", "amount": "-1.00", "day": 1, "kind": "fixed"}]})


# ---------- buffer round-trips in save files ----------

def test_buffer_round_trips_in_save(sample):
    loaded = api.load_save(json.dumps({**sample, "min_buffer": "50.00"}))
    assert loaded["ok"] is True
    assert loaded["scenario"].get("min_buffer") == "50.00"


def test_buffer_zero_not_written_to_save(sample):
    loaded = api.load_save(json.dumps({**sample, "min_buffer": "0"}))
    assert loaded["ok"] is True
    assert "min_buffer" not in loaded["scenario"]
    # and a scenario with no buffer at all also omits it
    loaded2 = api.load_save(json.dumps(sample))
    assert "min_buffer" not in loaded2["scenario"]
