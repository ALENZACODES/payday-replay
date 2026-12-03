from engine import simulate, timelines
from model import Transaction, parse_scenario


def T(i, cents, day, kind="fixed", alt=None, delayable=None):
    return Transaction(i, i, cents, day, kind, alt, kind == "income" if delayable is None else delayable)


def test_sample_on_time_and_ghost(sample):
    on, ghost = timelines(parse_scenario(sample))
    assert (on.worst, on.worst_day, on.ending) == (-8500, 7, 47000)
    assert (ghost.worst, ghost.worst_day, ghost.ending) == (-13000, 9, 47000)
    assert on.shortfall_days == 4      # days 5 to 8; day 8 is short until the paycheck posts
    assert ghost.label == "ghost"


def test_outflows_post_before_inflows_same_day():
    tl = simulate(0, [T("pay", 1000, 3, "income"), T("bill", -500, 3)], 5)
    assert tl.lows[2] == -500 and tl.ends[2] == 500
    assert tl.worst == -500 and tl.worst_day == 3 and tl.shortfall_days == 1


def test_start_balance_can_be_worst():
    tl = simulate(-100, [T("pay", 500, 2, "income")], 7)
    assert tl.worst == -100 and tl.worst_day == 0


def test_ghost_pushes_deposit_outside_window():
    tl = simulate(100, [T("pay", 500, 29, "income")], 30, delay=2)
    assert tl.outside_window == ("pay",)
    assert tl.ending == 100


def test_non_delayable_income_stays_put():
    tl = simulate(0, [T("gift", 50, 2, "income", delayable=False), T("x", -50, 3)], 7, delay=3)
    assert tl.worst == 0


def test_moves_apply_to_listed_ids():
    txs = [T("a", -10, 1, "flexible", 5)]
    assert simulate(10, txs, 7, moves={"a": 5}).lows[0] == 10
    assert simulate(10, txs, 7).lows[0] == 0


def test_no_ghost_when_delay_zero(sample):
    sample["ghost_delay_days"] = 0
    assert len(timelines(parse_scenario(sample))) == 1
