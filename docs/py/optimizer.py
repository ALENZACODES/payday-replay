"""Exact replay search over every authorized schedule of flexible expenses."""
from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from engine import timelines
from model import Scenario


@dataclass(frozen=True)
class Replay:
    feasible: bool
    schedules_checked: int
    feasible_count: int
    moves: tuple            # (id, label, from_day, to_day, cents)
    timelines: tuple
    worst: int

    def to_dict(self):
        return {
            "feasible": self.feasible,
            "schedules_checked": self.schedules_checked,
            "feasible_count": self.feasible_count,
            "changes": len(self.moves),
            "moves": [
                {"id": i, "label": l, "from_day": a, "to_day": b, "amount": c}
                for i, l, a, b, c in self.moves
            ],
            "timelines": [t.to_dict() for t in self.timelines],
            "worst": self.worst,
        }


def schedules(sc: Scenario):
    """Yield every moves dict the user authorized: 2 ** len(flexible) of them."""
    flex = sorted(sc.flexible, key=lambda t: t.id)
    for picks in product((False, True), repeat=len(flex)):
        yield {t.id: t.alt_day for t, p in zip(flex, picks) if p}


def rank_key(sc: Scenario, moves: dict, tls) -> tuple:
    by_id = {t.id: t for t in sc.transactions}
    shift = sum(abs(day - by_id[i].day) for i, day in moves.items())
    return (len(moves), -min(t.worst for t in tls), shift, tuple(sorted(moves)))


def replay(sc: Scenario) -> Replay:
    buffer = sc.buffer_cents
    best_ok = best_any = None
    checked = feasible = 0
    for moves in schedules(sc):
        checked += 1
        tls = timelines(sc, moves)
        worst = min(t.worst for t in tls)
        entry = (rank_key(sc, moves, tls), moves, tls, worst)
        if worst >= buffer:
            feasible += 1
            if best_ok is None or entry[0] < best_ok[0]:
                best_ok = entry
        # closest option when nothing works: highest worst, then fewest days below
        # the buffer (most on any one timeline, then the total), then fewest changes
        short = [sum(1 for lo in t.lows if lo < buffer) for t in tls]
        k_any = (-worst, max(short), sum(short), len(moves), entry[0][2], entry[0][3])
        if best_any is None or k_any < best_any[0]:
            best_any = (k_any, moves, tls, worst)
    chosen = best_ok or best_any
    _, moves, tls, worst = chosen
    by_id = {t.id: t for t in sc.transactions}
    move_list = tuple(
        (i, by_id[i].label, by_id[i].day, d, by_id[i].cents)
        for i, d in sorted(moves.items(), key=lambda kv: (by_id[kv[0]].day, kv[0]))
    )
    return Replay(best_ok is not None, checked, feasible, move_list, tuple(tls), worst)
