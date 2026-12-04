"""Tests for the Extra Life rescue search (docs/py/rescue.py).

Requirements 1.2, 1.3, 1.4, 1.8. The rescue search looks at every fixed bill moved
1 to 14 days later, one bill at a time, and reports the single move that makes Replay
feasible with the fewest days moved.
"""
import json
from dataclasses import replace

from hypothesis import given, settings

import rescue
from api import analyze
from model import MAX_FLEXIBLE, fmt, parse_scenario
from optimizer import replay

# Reuse the month generator from the property-test module without editing that file.
from test_properties import scenarios


# ---------------------------------------------------------------------------
# Independent brute-force oracle for the rescue search (Requirement 1.2, 1.3)
# ---------------------------------------------------------------------------

def oracle_rescue(data: dict):
    """Return the winning (bill_id, from_day, to_day, days_later, worst_after) or None.

    Enumerates every fixed bill moved 1..14 days later, never past the horizon, runs the
    real optimizer.replay on each candidate, and picks the feasible candidate with the
    fewest days moved, breaking ties by (-worst_after, |amount|, original_day, index)."""
    sc = parse_scenario(data)
    base = replay(sc)
    if base.feasible:
        return None  # not needed
    by_index = {t.id: i for i, t in enumerate(sc.transactions)}
    best = None
    for shift in range(1, 15):
        for t in sc.transactions:
            if t.kind != "fixed" or t.cents >= 0:
                continue
            nd = t.day + shift
            if nd > sc.horizon:
                continue
            newtxs = tuple(replace(x, day=nd) if x.id == t.id else x
                           for x in sc.transactions)
            cand = replay(replace(sc, transactions=newtxs))
            if not cand.feasible:
                continue
            key = (shift, -cand.worst, abs(t.cents), t.day, by_index[t.id])
            entry = (key, t.id, t.day, nd, shift, cand.worst)
            if best is None or entry[0] < best[0]:
                best = entry
    if best is None:
        return None
    _, tid, frm, to, days_later, worst = best
    return (tid, frm, to, days_later, worst)


def _demo(delay):
    data = json.loads(
        __import__("pathlib").Path(__file__).resolve().parents[1]
        .joinpath("docs", "sample.json").read_text())
    data["ghost_delay_days"] = delay
    return data


def test_demo_month_three_days_late():
    out = rescue.rescue(_demo(3))
    assert out["ok"] is True
    assert out["needed"] is True
    assert out["found"] is True
    assert out["stopped_early"] is False
    s = out["suggestion"]
    assert s["id"] == "food2"
    assert s["label"] == "Groceries"
    assert s["from_day"] == 9
    assert s["to_day"] == 12
    assert s["days_later"] == 3
    assert s["worst_after"] == 1500
    assert s["worst_after_text"] == "$15.00"
    assert s["amount"] == -4500
    assert s["amount_text"] == fmt(-4500)
    assert s["can_try"] is True


def test_not_needed_when_replay_is_clear():
    out = rescue.rescue(_demo(2))
    assert out["ok"] is True
    assert out["needed"] is False
    assert out["found"] is False
    assert "suggestion" not in out


def test_never_past_the_last_day():
    # A fixed bill near the end of the month can only move within the horizon.
    data = {
        "start_balance": "0.00", "horizon_days": 10, "ghost_delay_days": 0,
        "transactions": [
            {"id": "a", "label": "A", "amount": "-100.00", "day": 9, "kind": "fixed"},
            {"id": "pay", "label": "Pay", "amount": "100.00", "day": 10, "kind": "income"},
        ],
    }
    out = rescue.rescue(data)
    # Base is infeasible (worst -100 on day 9). Moving A to day 10 (shift 1) keeps it at
    # or above zero because outflows post before inflows... check against the oracle.
    assert out["needed"] is True
    oracle = oracle_rescue(data)
    if oracle is None:
        assert out["found"] is False
    else:
        assert out["found"] is True
        s = out["suggestion"]
        assert s["to_day"] <= 10
        assert (s["id"], s["from_day"], s["to_day"], s["days_later"], s["worst_after"]) == oracle


def test_only_fixed_money_out_entries_are_candidates():
    # Income and flexible entries are never rescue candidates; only fixed expenses.
    data = {
        "start_balance": "0.00", "horizon_days": 20, "ghost_delay_days": 0,
        "transactions": [
            {"id": "pay", "label": "Pay", "amount": "50.00", "day": 1, "kind": "income"},
            {"id": "flex", "label": "Flex buy", "amount": "-200.00", "day": 2,
             "kind": "flexible", "alt_day": 15},
            {"id": "fix", "label": "Fixed bill", "amount": "-100.00", "day": 3, "kind": "fixed"},
            {"id": "pay2", "label": "Pay 2", "amount": "500.00", "day": 10, "kind": "income"},
        ],
    }
    out = rescue.rescue(data)
    if out["found"]:
        assert out["suggestion"]["id"] == "fix"


def test_ties_follow_the_stated_order():
    # Two fixed bills that both rescue at the same minimum shift: the one with the higher
    # worst balance after replay wins first (criterion 1.3).
    data = {
        "start_balance": "0.00", "horizon_days": 15, "ghost_delay_days": 0,
        "transactions": [
            {"id": "b1", "label": "Bill one", "amount": "-100.00", "day": 3, "kind": "fixed"},
            {"id": "b2", "label": "Bill two", "amount": "-100.00", "day": 3, "kind": "fixed"},
            {"id": "pay", "label": "Pay", "amount": "150.00", "day": 2, "kind": "income"},
            {"id": "pay2", "label": "Pay late", "amount": "500.00", "day": 8, "kind": "income"},
        ],
    }
    out = rescue.rescue(data)
    oracle = oracle_rescue(data)
    if oracle is None:
        assert out["found"] is False
    else:
        s = out["suggestion"]
        assert (s["id"], s["from_day"], s["to_day"], s["days_later"], s["worst_after"]) == oracle

    # Smaller bill amount breaks a worst-balance tie: two bills whose rescues reach the
    # same worst balance at the same shift pick the smaller amount.
    data2 = {
        "start_balance": "0.00", "horizon_days": 15, "ghost_delay_days": 0,
        "transactions": [
            {"id": "big", "label": "Big", "amount": "-80.00", "day": 4, "kind": "fixed"},
            {"id": "small", "label": "Small", "amount": "-40.00", "day": 4, "kind": "fixed"},
            {"id": "pay", "label": "Pay", "amount": "120.00", "day": 3, "kind": "income"},
            {"id": "pay2", "label": "Pay late", "amount": "500.00", "day": 9, "kind": "income"},
        ],
    }
    out2 = rescue.rescue(data2)
    oracle2 = oracle_rescue(data2)
    if oracle2 is not None:
        s2 = out2["suggestion"]
        assert (s2["id"], s2["from_day"], s2["to_day"], s2["days_later"], s2["worst_after"]) == oracle2


def test_cushion_is_the_bar():
    data = _demo(3)
    data["min_buffer"] = "100.00"
    out = rescue.rescue(data)
    oracle = oracle_rescue(data)
    if out["found"]:
        assert out["suggestion"]["worst_after"] >= 10000
        s = out["suggestion"]
        assert (s["id"], s["from_day"], s["to_day"], s["days_later"], s["worst_after"]) == oracle
    else:
        assert oracle is None


def test_stops_at_the_budget():
    # 10 flexible purchases means every candidate's replay checks 2**10 = 1024 schedules,
    # and nothing can save the month, so the search blows the 20,000 budget.
    txs = []
    for i in range(10):
        txs.append({"id": f"f{i}", "label": f"Flex {i}", "amount": "-500.00",
                    "day": 1, "kind": "flexible", "alt_day": 2})
    for i in range(20):
        txs.append({"id": f"x{i}", "label": f"Bill {i}", "amount": "-500.00",
                    "day": 1 + i, "kind": "fixed"})
    data = {"start_balance": "0.00", "horizon_days": 30, "ghost_delay_days": 0,
            "transactions": txs}
    out = rescue.rescue(data)
    assert out["stopped_early"] is True
    assert out["found"] is False
    assert "suggestion" not in out
    assert out["simulations"] < 21100


def test_input_is_not_changed():
    data = _demo(3)
    before = json.dumps(data, sort_keys=True)
    rescue.rescue(data)
    assert json.dumps(data, sort_keys=True) == before


def test_bad_month_returns_errors_not_an_exception():
    out = json.loads(rescue.run_rescue('{"transactions": "not a list"}'))
    assert out["ok"] is False
    assert "errors" in out
    # Garbage text, too.
    out2 = json.loads(rescue.run_rescue("not json at all"))
    assert out2["ok"] is False
    assert "errors" in out2


# ---------------------------------------------------------------------------
# EL-1 and EL-2 Hypothesis properties (design.md)
# ---------------------------------------------------------------------------

def _to_input(sc):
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
    if sc.buffer_cents:
        d["min_buffer"] = amt(sc.buffer_cents)
    return d


@settings(max_examples=150, deadline=None)
@given(scenarios())
def test_rescue_matches_the_oracle(sc):
    if len(sc.transactions) > 8:
        return
    data = _to_input(sc)
    out = rescue.rescue(data)
    oracle = oracle_rescue(data)
    if out.get("stopped_early"):
        return  # the budget stopped us before the full search; the oracle is exhaustive
    if oracle is None:
        assert out["found"] is False
    else:
        assert out["found"] is True
        s = out["suggestion"]
        assert (s["id"], s["from_day"], s["to_day"], s["days_later"], s["worst_after"]) == oracle


@settings(max_examples=150, deadline=None)
@given(scenarios())
def test_suggestion_makes_replay_clear(sc):
    if len(sc.transactions) > 8:
        return
    data = _to_input(sc)
    out = rescue.rescue(data)
    if not out.get("found") or not out["suggestion"].get("can_try"):
        return
    s = out["suggestion"]
    # Mark that bill flexible with the suggested alternative day and re-run the full analyze.
    patched = {k: (list(v) if isinstance(v, list) else v) for k, v in data.items()}
    patched["transactions"] = [dict(t) for t in data["transactions"]]
    for t in patched["transactions"]:
        if t["id"] == s["id"]:
            t["kind"] = "flexible"
            t["alt_day"] = s["to_day"]
    res = analyze(patched)
    assert res["ok"] is True
    assert res["verdict"] == "REPLAY CLEAR"
