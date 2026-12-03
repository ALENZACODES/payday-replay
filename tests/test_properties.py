"""Property tests for the seven correctness properties in design.md."""
from itertools import combinations

from hypothesis import given, settings, strategies as st

from engine import simulate, timelines
from model import parse_scenario
from optimizer import replay

H = 20


@st.composite
def scenarios(draw):
    n_fixed = draw(st.integers(0, 4))
    n_flex = draw(st.integers(0, 5))
    n_inc = draw(st.integers(0, 2))
    rows = []
    for i in range(n_inc):
        rows.append({"id": f"i{i}", "label": "Pay", "kind": "income",
                     "amount": str(draw(st.integers(1, 90000)) / 100),
                     "day": draw(st.integers(1, H)), "delayable": draw(st.booleans())})
    for i in range(n_fixed):
        rows.append({"id": f"x{i}", "label": "Bill", "kind": "fixed",
                     "amount": str(-draw(st.integers(1, 50000)) / 100), "day": draw(st.integers(1, H))})
    for i in range(n_flex):
        d = draw(st.integers(1, H))
        alt = draw(st.integers(1, H).filter(lambda a, d=d: a != d))
        rows.append({"id": f"f{i}", "label": "Buy", "kind": "flexible",
                     "amount": str(-draw(st.integers(1, 30000)) / 100), "day": d, "alt_day": alt})
    return parse_scenario({"start_balance": str(draw(st.integers(-20000, 80000)) / 100),
                           "horizon_days": H, "ghost_delay_days": draw(st.integers(0, 5)),
                           "transactions": rows})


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


def oracle_min_changes(sc):
    flex = sc.flexible
    delays = [0] + ([sc.ghost_delay] if sc.ghost_delay else [])
    for k in range(len(flex) + 1):
        for combo in combinations(flex, k):
            moves = {t.id: t.alt_day for t in combo}
            if all(oracle_worst(sc, moves, d) >= 0 for d in delays):
                return k
    return None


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


@given(st.integers(-10**9, 10**9))
def test_cents_round_trip(c):
    from model import fmt, to_cents
    assert to_cents(fmt(c).replace("$", "")) == c
    assert simulate(c, [], 7).ending == c
