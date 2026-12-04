"""Day by day cash flow simulation. Outflows post before inflows on the same day."""
from __future__ import annotations

from dataclasses import dataclass

from model import Scenario, Transaction


@dataclass(frozen=True)
class Timeline:
    label: str
    lows: tuple          # balance after outflows, per day (index 0 is day 1)
    ends: tuple          # balance after inflows, per day
    worst: int
    worst_day: int       # 0 means the starting balance was the worst point
    shortfall_days: int
    ending: int
    outside_window: tuple  # ids of deposits pushed past the horizon

    def to_dict(self):
        return {
            "label": self.label,
            "lows": list(self.lows),
            "ends": list(self.ends),
            "worst": self.worst,
            "worst_day": self.worst_day,
            "shortfall_days": self.shortfall_days,
            "ending": self.ending,
            "outside_window": list(self.outside_window),
        }


def posting_days(txs, horizon: int, delay: int = 0, moves: dict | None = None):
    """Return (id, cents, day) for every transaction after moves and delay.

    Day may exceed the horizon for delayed deposits; callers decide what to do.
    """
    moves = moves or {}
    out = []
    for t in txs:
        day = moves.get(t.id, t.day)
        if delay and t.delayable:
            day += delay
        out.append((t.id, t.cents, day))
    return out


def simulate(start: int, txs, horizon: int, delay: int = 0,
             moves: dict | None = None, label: str = "on time") -> Timeline:
    outflow = [0] * (horizon + 1)
    inflow = [0] * (horizon + 1)
    outside = []
    for tid, cents, day in posting_days(txs, horizon, delay, moves):
        if day > horizon:
            outside.append(tid)
            continue
        if cents < 0:
            outflow[day] += cents
        else:
            inflow[day] += cents
    bal = start
    worst, worst_day, short = start, 0, 0
    lows, ends = [], []
    for d in range(1, horizon + 1):
        bal += outflow[d]
        lows.append(bal)
        if bal < worst:
            worst, worst_day = bal, d
        if bal < 0:
            short += 1
        bal += inflow[d]
        ends.append(bal)
    return Timeline(label, tuple(lows), tuple(ends), worst, worst_day, short, bal, tuple(outside))


def timelines(sc: Scenario, moves: dict | None = None) -> list:
    """The on time timeline, plus the ghost timeline when a delay is set."""
    out = [simulate(sc.start_cents, sc.transactions, sc.horizon, 0, moves, "on time")]
    if sc.ghost_delay > 0:
        out.append(simulate(sc.start_cents, sc.transactions, sc.horizon,
                            sc.ghost_delay, moves, "ghost"))
    return out


def row_balances(start: int, txs, horizon: int, moves: dict | None = None) -> dict:
    """Balance after each entry posts, paychecks on time, in posting order: by day, outflows before inflows, then list order.

    With moves (id to new day) it gives the replay schedule's balances, so the original and the proposed
    schedule are both worked out here and the browser never adds anything up. Entries that land after the
    horizon have no balance (None). The smallest of the starting balance and these values is the worst
    balance of that schedule, and the last value is its ending balance.
    """
    moves = moves or {}
    day = lambda t: moves.get(t.id, t.day)
    order = sorted(enumerate(txs), key=lambda p: (day(p[1]), p[1].cents >= 0, p[0]))
    bal, out = start, {}
    for _, t in order:
        if day(t) > horizon:
            out[t.id] = None
            continue
        bal += t.cents
        out[t.id] = bal
    return out
