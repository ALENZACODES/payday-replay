"""Haunt All odds count (Requirement 2).

For a month with two, three or four paychecks that can be late, Haunt All delays each of
them independently by 0 to 5 days and counts the late-payday combinations whose lowest
balance stays at or above the bar (the cushion, or zero when none is set).

The count is exact: it enumerates every combination (36, 216 or 1,296), with no sampling
and no randomness. A paycheck pushed past the last day is handled by the engine's own rule,
because each combination shifts the paycheck's own day and calls engine.simulate with no
extra delay. It changes nothing: candidates are built with dataclasses.replace. Standard
library only. model.py, engine.py, optimizer.py and api.py are not changed by this module.
"""
from __future__ import annotations

import json
from dataclasses import replace
from itertools import product

from engine import simulate
from model import ValidationError, fmt, parse_scenario
from optimizer import replay

MAX_PAYDAY_DELAY = 5        # each paycheck may be 0..5 days late
OFFERED_RANGE = (2, 3, 4)   # Haunt All is offered for 2, 3 or 4 delayable paychecks


def _delayable_paychecks(sc):
    """Paychecks that can be late: kind income and delayable not false (the Ghost rule)."""
    return [t for t in sc.transactions if t.kind == "income" and t.delayable is not False]


def _count_safe(sc, pays, moves, bar):
    """Count delay combinations whose worst balance is at or above the bar.

    ``moves`` maps a transaction id to the replay-chosen day (empty for 'as entered')."""
    count = 0
    worst_combo = None   # (worst_cents, delays tuple)
    base_day = {t.id: moves.get(t.id, t.day) for t in sc.transactions}
    for combo in product(range(MAX_PAYDAY_DELAY + 1), repeat=len(pays)):
        delay_by_id = {p.id: d for p, d in zip(pays, combo)}
        newtxs = tuple(
            replace(t, day=base_day[t.id] + delay_by_id[t.id]) if t.id in delay_by_id
            else replace(t, day=base_day[t.id]) if t.id in moves else t
            for t in sc.transactions
        )
        tl = simulate(sc.start_cents, newtxs, sc.horizon, 0)
        if tl.worst >= bar:
            count += 1
        if worst_combo is None or tl.worst < worst_combo[0]:
            worst_combo = (tl.worst, combo)
    return count, worst_combo


def haunt(data: dict) -> dict:
    """Count the late-payday combinations a multi-paycheck month survives. Never changes ``data``."""
    try:
        sc = parse_scenario(data)
    except ValidationError as e:
        return {"ok": False, "errors": e.errors}

    pays = _delayable_paychecks(sc)
    n = len(pays)
    bar = sc.buffer_cents

    if n not in OFFERED_RANGE:
        return {
            "ok": True,
            "offered": False,
            "paychecks": n,
            "combinations": (6 ** n) if n else 1,
            "bar_text": fmt(bar),
        }

    combinations = 6 ** n
    as_entered_safe, worst_combo = _count_safe(sc, pays, {}, bar)

    # With the current Replay result's moves, when it has any.
    rep = replay(sc)
    replay_safe = None
    if rep.moves:
        moves = {m[0]: m[3] for m in rep.moves}
        replay_safe, _ = _count_safe(sc, pays, moves, bar)

    worst_cents, worst_delays = worst_combo
    delays = [{"label": p.label, "days": d} for p, d in zip(pays, worst_delays)]
    return {
        "ok": True,
        "offered": True,
        "paychecks": n,
        "combinations": combinations,
        "as_entered_safe": as_entered_safe,
        "replay_safe": replay_safe,
        "bar_text": fmt(bar),
        "worst": {
            "delays": delays,
            "worst": worst_cents,
            "worst_text": fmt(worst_cents),
        },
    }


def run_haunt(text: str) -> str:
    """Browser-callable wrapper around haunt; always returns JSON text, never raises."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return json.dumps({"ok": False, "errors": ["Scenario is not valid JSON"]})
    try:
        return json.dumps(haunt(data))
    except Exception as e:  # last line of defence for the browser
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})
