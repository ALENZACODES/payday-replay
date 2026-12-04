"""Property tests for the correctness properties in design.md (1 to 7 with Kiro, 12 outside Kiro)."""
from itertools import combinations, product

from hypothesis import given, settings, strategies as st

from api import analyze
from engine import row_balances, simulate, timelines
from model import parse_scenario
from optimizer import replay

H = 20

# ---------------------------------------------------------------------------
# Scenario generation helpers
# ---------------------------------------------------------------------------

def _cents_to_dollar_str(cents: int) -> str:
    """Convert integer cents to a dollar string without float division."""
    sign = "-" if cents < 0 else ""
    c = abs(cents)
    return f"{sign}{c // 100}.{c % 100:02d}"


@st.composite
def scenarios(draw):
    n_fixed = draw(st.integers(0, 4))
    n_flex = draw(st.integers(0, 5))
    n_inc = draw(st.integers(0, 2))
    rows = []
    for i in range(n_inc):
        rows.append({"id": f"i{i}", "label": "Pay", "kind": "income",
                     "amount": _cents_to_dollar_str(draw(st.integers(1, 90000))),
                     "day": draw(st.integers(1, H)), "delayable": draw(st.booleans())})
    for i in range(n_fixed):
        rows.append({"id": f"x{i}", "label": "Bill", "kind": "fixed",
                     "amount": _cents_to_dollar_str(-draw(st.integers(1, 50000))),
                     "day": draw(st.integers(1, H))})
    for i in range(n_flex):
        d = draw(st.integers(1, H))
        alt = draw(st.integers(1, H).filter(lambda a, d=d: a != d))
        rows.append({"id": f"f{i}", "label": "Buy", "kind": "flexible",
                     "amount": _cents_to_dollar_str(-draw(st.integers(1, 30000))),
                     "day": d, "alt_day": alt})
    return parse_scenario({"start_balance": _cents_to_dollar_str(draw(st.integers(-20000, 80000))),
                           "horizon_days": H, "ghost_delay_days": draw(st.integers(0, 5)),
                           "transactions": rows})

# ---------------------------------------------------------------------------
# Independent simulation oracle
# ---------------------------------------------------------------------------

def oracle_worst(sc, moves, delay):
    """Independent brute force: walk every day, post each transaction one by one."""
    bal, worst = sc.start_cents, sc.start_cents
    for d in range(1, sc.horizon + 1):
        for t in sc.transactions:
            day = moves.get(t.id, t.day) + (delay if t.delayable else 0)
            if day == d and t.cents < 0:
                bal += t.cents
        worst = min(worst, bal)
        for t in sc.transactions:
            day = moves.get(t.id, t.day) + (delay if t.delayable else 0)
            if day == d and t.cents > 0:
                bal += t.cents
    return worst


def oracle_short_days(sc, moves, delay):
    """Independent count of days whose balance after that day's bills is below zero."""
    bal, short = sc.start_cents, 0
    for d in range(1, sc.horizon + 1):
        for t in sc.transactions:
            day = moves.get(t.id, t.day) + (delay if t.delayable else 0)
            if day == d and t.cents < 0:
                bal += t.cents
        short += bal < 0
        for t in sc.transactions:
            day = moves.get(t.id, t.day) + (delay if t.delayable else 0)
            if day == d and t.cents > 0:
                bal += t.cents
    return short


def oracle_min_changes(sc):
    flex = sc.flexible
    delays = [0] + ([sc.ghost_delay] if sc.ghost_delay else [])
    for k in range(len(flex) + 1):
        for combo in combinations(flex, k):
            moves = {t.id: t.alt_day for t in combo}
            if all(oracle_worst(sc, moves, d) >= 0 for d in delays):
                return k
    return None

# ---------------------------------------------------------------------------
# Full oracle: reproduce the documented ranking and return the winning move set
# ---------------------------------------------------------------------------

def oracle_rank_key_feasible(sc, moves: dict) -> tuple:
    """Rank key for feasible schedules: (changes, -worst, total_shift, sorted_ids)."""
    by_id = {t.id: t for t in sc.transactions}
    delays = [0] + ([sc.ghost_delay] if sc.ghost_delay else [])
    worst = min(oracle_worst(sc, moves, d) for d in delays)
    shift = sum(abs(day - by_id[i].day) for i, day in moves.items())
    return (len(moves), -worst, shift, tuple(sorted(moves)))


def oracle_rank_key_infeasible(sc, moves: dict) -> tuple:
    """Rank key for infeasible schedules:
    (-worst, most days below zero on one timeline, total days below zero, changes, total_shift, sorted_ids)."""
    by_id = {t.id: t for t in sc.transactions}
    delays = [0] + ([sc.ghost_delay] if sc.ghost_delay else [])
    worst = min(oracle_worst(sc, moves, d) for d in delays)
    short = [oracle_short_days(sc, moves, d) for d in delays]
    shift = sum(abs(day - by_id[i].day) for i, day in moves.items())
    return (-worst, max(short), sum(short), len(moves), shift, tuple(sorted(moves)))


def oracle_winning_moves(sc) -> dict:
    """Return the move dict the full oracle says should win, using documented ranking."""
    delays = [0] + ([sc.ghost_delay] if sc.ghost_delay else [])
    # Own enumeration: every subset of the flexible purchases moved to its allowed day.
    flex = sorted(sc.flexible, key=lambda t: t.id)
    all_schedules = [{t.id: t.alt_day for t, pick in zip(flex, picks) if pick}
                     for picks in product((False, True), repeat=len(flex))]

    feasible = [m for m in all_schedules
                if min(oracle_worst(sc, m, d) for d in delays) >= 0]

    if feasible:
        return min(feasible, key=lambda m: oracle_rank_key_feasible(sc, m))
    else:
        return min(all_schedules, key=lambda m: oracle_rank_key_infeasible(sc, m))

# ---------------------------------------------------------------------------
# Property tests
# ---------------------------------------------------------------------------

@settings(max_examples=250, deadline=None)
@given(scenarios())
def test_conservation_and_ordering(sc):
    for tl in timelines(sc):
        posted = sum(t.cents for t in sc.transactions if t.id not in tl.outside_window)
        assert tl.ending == sc.start_cents + posted                       # property 1
        assert all(lo <= end for lo, end in zip(tl.lows, tl.ends))       # property 2


@settings(max_examples=250, deadline=None)
@given(scenarios())
def test_replay_properties(sc):
    r = replay(sc)
    by_id = {t.id: t for t in sc.transactions}
    for tid, _label, frm, to, cents in r.moves:
        t = by_id[tid]
        assert t.kind == "flexible"                                       # property 3
        assert frm == t.day and to == t.alt_day and cents == t.cents     # property 4
    moves = {m[0]: m[3] for m in r.moves}
    delays = [0] + ([sc.ghost_delay] if sc.ghost_delay else [])
    for d, tl in zip(delays, r.timelines):
        assert tl.worst == oracle_worst(sc, moves, d)
    if r.feasible:
        assert all(tl.worst >= 0 for tl in r.timelines)                   # property 5
    assert oracle_min_changes(sc) == (len(r.moves) if r.feasible else None)  # property 6
    for d, before, after in zip(delays, timelines(sc), r.timelines):
        if not before.outside_window and not after.outside_window:
            assert before.ending == after.ending                          # property 7
    assert r.schedules_checked == 2 ** len(sc.flexible)


@settings(max_examples=250, deadline=None)
@given(scenarios())
def test_optimizer_exact_winning_move_set(sc):
    """Full oracle: the winning move set must exactly match the documented ranking."""
    r = replay(sc)
    optimizer_moves = {m[0]: m[3] for m in r.moves}
    oracle_moves = oracle_winning_moves(sc)
    assert optimizer_moves == oracle_moves


@given(st.integers(-10**9, 10**9))
def test_cents_round_trip(c):
    from model import fmt, to_cents
    assert to_cents(fmt(c).replace("$", "")) == c
    assert simulate(c, [], 7).ending == c


# ---------------------------------------------------------------------------
# Boundary tests
# ---------------------------------------------------------------------------

def _make_sc(horizon, n_flex, start=1000):
    rows = []
    for i in range(n_flex):
        rows.append({
            "id": f"f{i}", "label": f"Buy {i}", "kind": "flexible",
            "amount": f"-{(i + 1)}.00",
            "day": 1, "alt_day": min(2, horizon),
        })
    return parse_scenario({
        "start_balance": str(start),
        "horizon_days": horizon,
        "ghost_delay_days": 0,
        "transactions": rows,
    })


def test_horizon_7_days():
    sc = _make_sc(horizon=7, n_flex=2)
    r = replay(sc)
    assert r.schedules_checked == 4
    assert sc.horizon == 7


def test_horizon_60_days():
    sc = _make_sc(horizon=60, n_flex=2)
    r = replay(sc)
    assert r.schedules_checked == 4
    assert sc.horizon == 60


def test_all_10_flexible_expenses():
    sc = _make_sc(horizon=20, n_flex=10, start=100)
    r = replay(sc)
    assert r.schedules_checked == 1024
    assert len(sc.flexible) == 10


def test_all_10_flex_with_ghost():
    sc = parse_scenario({
        "start_balance": "1000",
        "horizon_days": 20,
        "ghost_delay_days": 2,
        "transactions": [
            {"id": f"f{i}", "label": f"B{i}", "kind": "flexible",
             "amount": f"-{i + 1}.00", "day": 1, "alt_day": 5}
            for i in range(10)
        ] + [{"id": "pay", "label": "Pay", "amount": "500", "day": 3,
              "kind": "income", "delayable": True}],
    })
    r = replay(sc)
    assert r.schedules_checked == 1024


# ---------------------------------------------------------------------------
# Property 12: the running balance column agrees with the simulation (made outside Kiro)
# ---------------------------------------------------------------------------

def _to_input(sc):
    return {"start_balance": _cents_to_dollar_str(sc.start_cents), "horizon_days": sc.horizon,
            "ghost_delay_days": sc.ghost_delay,
            "transactions": [{"id": t.id, "label": t.label, "amount": _cents_to_dollar_str(t.cents), "day": t.day,
                              "kind": t.kind, **({"alt_day": t.alt_day} if t.kind == "flexible" else {}),
                              **({"delayable": t.delayable} if t.kind == "income" else {})} for t in sc.transactions]}


@settings(max_examples=250, deadline=None)
@given(scenarios())
def test_row_balances_match_the_reported_low_and_ending(sc):
    out = analyze(_to_input(sc))
    assert out["ok"]
    bals = out["row_balances"]
    assert set(bals) == {t.id for t in sc.transactions}
    on = out["baseline"][0]
    values = [v for v in bals.values() if v is not None]
    # the lowest running balance (or the starting balance) is the reported on time low
    assert min([sc.start_cents] + values) == on["worst"]
    # after the last entry posts the balance is the on time ending balance
    last = max(sc.transactions, key=lambda t: (t.day, t.cents >= 0, sc.transactions.index(t)), default=None)
    expected_end = bals[last.id] if last else sc.start_cents
    assert expected_end == on["ending"]
    # each row moves the balance by exactly its own amount, in posting order
    order = sorted(range(len(sc.transactions)), key=lambda i: (sc.transactions[i].day, sc.transactions[i].cents >= 0, i))
    prev = sc.start_cents
    for i in order:
        t = sc.transactions[i]
        assert bals[t.id] == prev + t.cents
        prev = bals[t.id]


def test_row_balances_sample_month():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).parent.parent / "docs" / "sample.json").read_text())
    out = analyze(data)
    sc = parse_scenario(data)
    assert row_balances(sc.start_cents, sc.transactions, sc.horizon) == out["row_balances"]
    assert min([sc.start_cents] + list(out["row_balances"].values())) == -8500   # the on time low, -$85.00


@settings(max_examples=250, deadline=None)
@given(scenarios())
def test_replay_row_balances_match_the_replay_timeline(sc):
    out = analyze(_to_input(sc))
    rep = out["replay"]
    bals = out["replay_row_balances"]
    on = rep["timelines"][0]                     # the on time timeline of the proposed schedule
    values = [v for v in bals.values() if v is not None]
    assert min([sc.start_cents] + values) == on["worst"]
    moved = {m["id"]: m["to_day"] for m in rep["moves"]}
    day = lambda t: moved.get(t.id, t.day)
    order = sorted(range(len(sc.transactions)), key=lambda i: (day(sc.transactions[i]), sc.transactions[i].cents >= 0, i))
    prev = sc.start_cents
    for i in order:
        t = sc.transactions[i]
        assert bals[t.id] == prev + t.cents
        prev = bals[t.id]
    assert prev == on["ending"]


def test_replay_balances_for_the_clear_and_the_short_replay():
    import json
    from pathlib import Path
    data = json.loads((Path(__file__).parent.parent / "docs" / "sample.json").read_text())
    clear = analyze(data)
    assert clear["verdict"] == "REPLAY CLEAR"
    assert min([clear["start"]] + list(clear["replay_row_balances"].values())) == clear["replay"]["timelines"][0]["worst"]
    assert clear["replay"]["worst"] == 6500                       # the ghost timeline's $65.00 low
    short = analyze(dict(data, ghost_delay_days=3))
    assert short["verdict"] == "NO SAFE REPLAY" and short["replay"]["worst"] == -3000   # -$30.00, still short
    assert short["replay_row_balances"] != short["row_balances"]
