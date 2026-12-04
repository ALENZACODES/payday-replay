"""Tests for the Haunt All odds count (docs/py/odds.py).

Requirements 2.2, 2.4. Haunt All delays each paycheck that can be late by 0 to 5 days,
independently, and counts the late-payday combinations whose lowest balance stays at or
above the bar (the cushion, or zero when none is set).
"""
import json
import pathlib
from dataclasses import replace
from itertools import product

from hypothesis import given, settings

import odds
from engine import simulate
from model import parse_scenario

# Reuse the month generator from the property-test module without editing it.
from test_properties import scenarios

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _scenario(which):
    data = json.loads((ROOT / "docs" / "scenarios.json").read_text())
    for x in data:
        if x["id"] == which:
            return x["scenario"]
    raise KeyError(which)


def _delayable_paychecks(sc):
    return [t for t in sc.transactions if t.kind == "income" and t.delayable is not False]


def brute_force_safe(data: dict) -> int:
    """Independent count: enumerate every delay combination, shift each delayable paycheck's
    day, call engine.simulate with delay 0, count combinations with worst >= bar."""
    sc = parse_scenario(data)
    pays = _delayable_paychecks(sc)
    bar = sc.buffer_cents
    count = 0
    for combo in product(range(6), repeat=len(pays)):
        by_id = {p.id: d for p, d in zip(pays, combo)}
        newtxs = tuple(
            replace(t, day=t.day + by_id[t.id]) if t.id in by_id else t
            for t in sc.transactions
        )
        tl = simulate(sc.start_cents, newtxs, sc.horizon, 0)
        if tl.worst >= bar:
            count += 1
    return count


def test_not_offered_for_one_paycheck():
    out = odds.haunt(_scenario("student"))
    assert out["ok"] is True
    assert out["offered"] is False


def test_two_paychecks_match_a_brute_force_loop():
    data = _scenario("multiple-paychecks")  # exactly two delayable paychecks
    sc = parse_scenario(data)
    assert len(_delayable_paychecks(sc)) == 2
    out = odds.haunt(data)
    assert out["ok"] is True
    assert out["offered"] is True
    assert out["paychecks"] == 2
    assert out["combinations"] == 36
    assert out["as_entered_safe"] == brute_force_safe(data)


def _made_up(n_paychecks):
    """A month with n delayable paychecks (and nothing else that overflows the window)."""
    txs = [{"id": "rent", "label": "Rent", "amount": "-200.00", "day": 1, "kind": "fixed"}]
    for i in range(n_paychecks):
        txs.append({"id": f"pay{i}", "label": f"Pay {i}", "amount": "100.00",
                    "day": 2 + i, "kind": "income", "delayable": True})
    return {"start_balance": "50.00", "horizon_days": 30, "ghost_delay_days": 0,
            "transactions": txs}


def test_combinations_is_six_to_the_n():
    # 2 and 3 from real scenarios, 4 from a real scenario, backed up by made-up months.
    for which, n in (("multiple-paychecks", 2), ("hourly-worker", 4)):
        data = _scenario(which)
        out = odds.haunt(data)
        assert out["offered"] is True
        assert out["combinations"] == 6 ** n, (which, out["combinations"])
        assert out["paychecks"] == n
    for n in (2, 3, 4):
        out = odds.haunt(_made_up(n))
        assert out["combinations"] == 6 ** n
        assert out["offered"] is True
        assert out["paychecks"] == n


def test_replay_safe_is_null_without_moves():
    # The student month has no flexible purchases, so Replay never has moves. For a month with
    # two paychecks and no flexibles, replay_safe is null.
    data = _made_up(2)
    out = odds.haunt(data)
    assert out["replay_safe"] is None


def test_input_is_not_changed():
    data = _scenario("multiple-paychecks")
    before = json.dumps(data, sort_keys=True)
    odds.haunt(data)
    assert json.dumps(data, sort_keys=True) == before


def test_bad_month_returns_errors_not_an_exception():
    out = json.loads(odds.run_haunt('{"transactions": 5}'))
    assert out["ok"] is False
    assert "errors" in out
    out2 = json.loads(odds.run_haunt("}{not json"))
    assert out2["ok"] is False
    assert "errors" in out2


# ---------------------------------------------------------------------------
# HA-1 Hypothesis property: counts never rise when the cushion rises
# ---------------------------------------------------------------------------

def _to_input(sc, buffer_cents=0):
    def amt(c):
        sign = "-" if c < 0 else ""
        c = abs(c)
        return f"{sign}{c // 100}.{c % 100:02d}"
    rows = []
    for t in sc.transactions:
        r = {"id": t.id, "label": t.label, "amount": amt(t.cents), "day": t.day, "kind": t.kind}
        if t.kind == "flexible":
            r["alt_day"] = t.alt_day
        if t.kind == "income":
            r["delayable"] = t.delayable
        rows.append(r)
    d = {"start_balance": amt(sc.start_cents), "horizon_days": sc.horizon,
         "ghost_delay_days": sc.ghost_delay, "transactions": rows}
    if buffer_cents:
        d["min_buffer"] = amt(buffer_cents)
    return d


@settings(max_examples=150, deadline=None)
@given(scenarios())
def test_counts_never_rise_with_the_cushion(sc):
    n = len(_delayable_paychecks(sc))
    if n not in (2, 3, 4):
        return
    low = odds.haunt(_to_input(sc, 0))
    high = odds.haunt(_to_input(sc, 10000))  # $100.00 cushion
    assert low["combinations"] == 6 ** n
    assert 0 <= low["as_entered_safe"] <= low["combinations"]
    assert 0 <= high["as_entered_safe"] <= high["combinations"]
    # A bigger bar can only rule combinations out, never in.
    assert high["as_entered_safe"] <= low["as_entered_safe"]
