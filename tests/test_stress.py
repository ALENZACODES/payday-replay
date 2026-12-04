"""Payday stress test: delays 0..5 in one call, with an independent oracle.

The oracle here enumerates the permitted schedules itself and never calls
optimizer.replay, so it is a genuine second opinion on Requirement 8.
"""
import itertools
import json
import pathlib

import pytest

import api
from engine import simulate
from model import parse_scenario

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIX = ROOT / "tests" / "fixtures" / "scenarios"


def _scenario(data):
    return data.get("scenario", data)


# ---------- independent oracle ----------

def oracle_row(sc, delay, buffer=0):
    """Enumerate every authorized schedule for one delay and pick the winner.

    Returns (safe, changes, worst, move_labels, outside_labels). This mirrors the
    ranking in the design but is written from scratch so it does not lean on
    optimizer.replay.
    """
    flex = sorted(sc.flexible, key=lambda t: t.id)
    by_id = {t.id: t for t in sc.transactions}
    best_ok = best_any = None
    for picks in itertools.product((False, True), repeat=len(flex)):
        moves = {t.id: t.alt_day for t, p in zip(flex, picks) if p}
        tls = [simulate(sc.start_cents, sc.transactions, sc.horizon, 0, moves, "on time")]
        if delay > 0:
            tls.append(simulate(sc.start_cents, sc.transactions, sc.horizon, delay, moves, "ghost"))
        worst = min(t.worst for t in tls)
        n = len(moves)
        shift = sum(abs(by_id[i].day - d) for i, d in moves.items())
        rank = (n, -worst, shift, tuple(sorted(moves)))
        if worst >= buffer:
            if best_ok is None or rank < best_ok[0]:
                best_ok = (rank, n, worst, moves, tls)
        below = [sum(1 for lo in t.lows if lo < buffer) for t in tls]
        k_any = (-worst, max(below), sum(below), n, shift, tuple(sorted(moves)))
        if best_any is None or k_any < best_any[0]:
            best_any = (k_any, n, worst, moves, tls)
    chosen = best_ok or best_any
    _, n, worst, moves, tls = chosen
    labels = [by_id[i].label for i in sorted(moves, key=lambda i: (by_id[i].day, i))]
    outside = set()
    for t in tls:
        outside |= set(t.outside_window)
    outside_labels = sorted(by_id[i].label for i in outside)
    return (best_ok is not None, n, worst, labels, outside_labels)


def oracle_stress(sc, buffer=0):
    rows = [oracle_row(sc, d, buffer) for d in range(6)]
    msd = None
    for d in range(6):
        if rows[d][0]:
            msd = d
        else:
            break
    return rows, msd


def _row(result, delay):
    for r in result["rows"]:
        if r["delay"] == delay:
            return r
    raise AssertionError(f"no row for delay {delay}")


# ---------- the demo month ----------

def test_demo_month_stress_matches_spec(sample):
    out = api.stress_test(sample)
    assert out["ok"] is True
    safe = [_row(out, d)["safe"] for d in range(6)]
    assert safe == [True, True, True, False, False, False]
    assert out["max_survivable_delay"] == 2
    assert _row(out, 0)["changes"] == 1
    assert _row(out, 0)["worst"] == 1500          # $15.00
    assert _row(out, 1)["changes"] == 2
    assert _row(out, 1)["worst"] == 6500          # $65.00
    assert _row(out, 2)["changes"] == 2
    assert _row(out, 2)["worst"] == 6500
    assert _row(out, 3)["worst"] == -3000         # closest option -$30.00


def test_demo_month_stress_matches_oracle(sample):
    sc = parse_scenario(sample)
    rows, msd = oracle_stress(sc)
    out = api.stress_test(sample)
    assert out["max_survivable_delay"] == msd
    for d in range(6):
        safe, n, worst, labels, outside = rows[d]
        r = _row(out, d)
        assert r["safe"] == safe
        assert r["changes"] == n
        assert r["worst"] == worst
        assert r["moves"] == labels
        assert r["outside_window_labels"] == outside


# ---------- fixed income only: every delay is the same ----------

def test_fixed_income_only_all_delays_identical():
    scenario = {
        "name": "No delayable deposit",
        "start_balance": "500.00",
        "horizon_days": 30,
        "transactions": [
            {"id": "pay", "label": "Fixed pay", "amount": "600.00", "day": 10,
             "kind": "income", "delayable": False},
            {"id": "rent", "label": "Rent", "amount": "-300.00", "day": 2, "kind": "fixed"},
            {"id": "food", "label": "Groceries", "amount": "-120.00", "day": 15, "kind": "fixed"},
        ],
    }
    out = api.stress_test(scenario)
    assert out["ok"] is True
    rows = [_row(out, d) for d in range(6)]
    first = {k: rows[0][k] for k in ("safe", "changes", "worst", "moves", "outside_window_labels")}
    for r in rows[1:]:
        got = {k: r[k] for k in ("safe", "changes", "worst", "moves", "outside_window_labels")}
        assert got == first
    # all safe, so max survivable delay is 5
    assert out["max_survivable_delay"] == 5


# ---------- fixtures at all six delays ----------

@pytest.mark.parametrize("name", ["multiple-paychecks", "deposit-outside-window"])
def test_fixture_stress_matches_oracle(name):
    data = json.loads((FIX / f"{name}.json").read_text())
    scenario = _scenario(data)
    sc = parse_scenario(scenario)
    rows, msd = oracle_stress(sc)
    out = api.stress_test(scenario)
    assert out["ok"] is True
    assert out["max_survivable_delay"] == msd
    for d in range(6):
        safe, n, worst, labels, outside = rows[d]
        r = _row(out, d)
        assert r["safe"] == safe, f"delay {d} safe"
        assert r["changes"] == n, f"delay {d} changes"
        assert r["worst"] == worst, f"delay {d} worst"
        assert r["moves"] == labels, f"delay {d} moves"
        assert r["outside_window_labels"] == outside, f"delay {d} outside"


def test_deposit_outside_window_lists_left_out_deposit():
    data = json.loads((FIX / "deposit-outside-window.json").read_text())
    out = api.stress_test(_scenario(data))
    # horizon 14, paycheck on day 13; delay 2 or more pushes it past day 14
    assert _row(out, 1)["outside_window_labels"] == []
    assert _row(out, 2)["outside_window_labels"] == ["Paycheck"]
    assert _row(out, 5)["outside_window_labels"] == ["Paycheck"]


# ---------- delay 0 already unsafe -> max_survivable_delay is null ----------

def test_delay_zero_unsafe_gives_null_max():
    scenario = {
        "name": "Short on time",
        "start_balance": "100.00",
        "horizon_days": 30,
        "transactions": [
            {"id": "rent", "label": "Rent", "amount": "-400.00", "day": 2, "kind": "fixed"},
            {"id": "pay", "label": "Paycheck", "amount": "600.00", "day": 10,
             "kind": "income", "delayable": True},
        ],
    }
    out = api.stress_test(scenario)
    assert out["ok"] is True
    assert _row(out, 0)["safe"] is False
    assert out["max_survivable_delay"] is None


# ---------- the stress test honours the buffer ----------

def test_stress_honours_buffer(sample):
    sc = parse_scenario({**sample, "min_buffer": "100.00"})
    rows, expected_msd = oracle_stress(sc, buffer=sc.buffer_cents)
    # the oracle says the survivable delay drops to 0 under a $100 cushion
    assert expected_msd == 0
    out = api.stress_test({**sample, "min_buffer": "100.00"})
    assert out["ok"] is True
    assert out["max_survivable_delay"] == 0
    # with no cushion it was 2; the cushion lowers it
    plain = api.stress_test(sample)
    assert plain["max_survivable_delay"] == 2


# ---------- the stress test never changes the scenario ----------

def test_stress_does_not_mutate_input(sample):
    before = json.dumps(sample, sort_keys=True)
    api.stress_test(sample)
    assert json.dumps(sample, sort_keys=True) == before


# ---------- browser wrapper never raises ----------

def test_run_stress_returns_json_text(sample):
    text = api.run_stress(json.dumps(sample))
    out = json.loads(text)
    assert out["ok"] is True
    assert out["max_survivable_delay"] == 2


def test_run_stress_bad_json_is_safe():
    out = json.loads(api.run_stress("{not json"))
    assert out["ok"] is False
    assert out["errors"]


def test_stress_test_invalid_scenario_returns_errors():
    out = api.stress_test({"transactions": [{"label": "", "amount": "x", "day": 99}]})
    assert out["ok"] is False
    assert out["errors"]
