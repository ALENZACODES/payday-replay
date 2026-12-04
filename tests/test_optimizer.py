from model import parse_scenario
from optimizer import replay


def test_sample_replay_matches_demo(sample):
    r = replay(parse_scenario(sample))
    assert r.feasible and r.schedules_checked == 4
    assert [(m[0], m[2], m[3]) for m in r.moves] == [("phones", 3, 11), ("gear", 5, 12)]
    on, ghost = r.timelines
    assert ghost.worst == 6500 and on.worst == 11000 and r.worst == 6500
    assert on.ending == ghost.ending == 47000


def test_one_move_is_not_enough_for_sample(sample):
    # moving only one of the two flexible buys still leaves the ghost timeline short
    sample["transactions"] = [t for t in sample["transactions"] if t["id"] != "gear"] + [
        {"id": "gear", "label": "Equipment", "amount": "-100.00", "day": 5, "kind": "fixed"}]
    assert not replay(parse_scenario(sample)).feasible


def base(rows, start="100", delay=0):
    return parse_scenario({"start_balance": start, "horizon_days": 14,
                           "ghost_delay_days": delay, "transactions": rows})


def test_already_clear_needs_no_moves():
    r = replay(base([{"id": "a", "label": "A", "amount": "-50", "day": 2, "kind": "flexible", "alt_day": 9}]))
    assert r.feasible and r.moves == ()


def test_infeasible_reports_closest():
    r = replay(base([
        {"id": "rent", "label": "Rent", "amount": "-300", "day": 1, "kind": "fixed"},
        {"id": "a", "label": "A", "amount": "-20", "day": 2, "kind": "flexible", "alt_day": 10},
    ]))
    assert not r.feasible and r.worst == -22000
    assert r.moves == ()  # moving A only shifts the same low later, so fewest changes wins


def test_infeasible_closest_tie_break_by_fewest_changes():
    # Both moves reach the same worst balance; the one with fewer changes (no moves) wins.
    rows = [
        {"id": "rent", "label": "Rent", "amount": "-200", "day": 1, "kind": "fixed"},
        {"id": "a", "label": "A", "amount": "-10", "day": 2, "kind": "flexible", "alt_day": 14},
    ]
    r = replay(base(rows, start="0"))
    # No-move schedule: rent on day 1 (-$200), A on day 2 (-$210). Worst = -$210.
    # Moving A to day 14: rent on day 1 (-$200), A on day 14 (-$210). Worst = -$210.
    # Both reach -$210; fewest changes (no moves) wins.
    assert not r.feasible
    assert r.moves == ()


def test_fewest_changes_with_deterministic_tie_break():
    # no single move works; a+c and b+c both reach $10 with 10 days of shifting, so id order decides
    rows = [
        {"id": "pay", "label": "Pay", "amount": "200", "day": 6, "kind": "income"},
        {"id": "a", "label": "A", "amount": "-80", "day": 2, "kind": "flexible", "alt_day": 7},
        {"id": "b", "label": "B", "amount": "-60", "day": 3, "kind": "flexible", "alt_day": 8},
        {"id": "c", "label": "C", "amount": "-150", "day": 4, "kind": "flexible", "alt_day": 9},
    ]
    r = replay(base(rows))
    assert r.feasible and [m[0] for m in r.moves] == ["a", "c"] and r.worst == 1000
    assert r.feasible_count == 3


def test_ghost_requires_both_timelines_safe():
    rows = [
        {"id": "pay", "label": "Pay", "amount": "100", "day": 3, "kind": "income"},
        {"id": "a", "label": "A", "amount": "-150", "day": 4, "kind": "flexible", "alt_day": 5},
    ]
    assert replay(base(rows, start="60")).feasible
    r = replay(base(rows, start="60", delay=2))
    assert not r.feasible


def test_search_size_is_two_to_the_k():
    rows = [{"id": f"f{i}", "label": "F", "amount": "-1", "day": 1, "kind": "flexible", "alt_day": 2}
            for i in range(10)]
    assert replay(base(rows, start="0")).schedules_checked == 1024


def test_infeasible_closest_tie_break_by_fewest_days_below_zero():
    # The showcase dead end at +3: moving Equipment alone and moving both purchases both reach -$30.00,
    # but moving both is below zero for 1 day instead of 3, so it is the closer option (build 13).
    import json, pathlib
    sc = json.loads((pathlib.Path(__file__).resolve().parents[1] / "docs" / "sample.json").read_text())
    sc["ghost_delay_days"] = 3
    r = replay(parse_scenario(sc))
    assert not r.feasible and r.worst == -3000
    assert sorted(m[0] for m in r.moves) == ["gear", "phones"]
    assert [t.shortfall_days for t in r.timelines] == [0, 1]
