"""Extra Life rescue search (Requirement 1).

When Replay says NO SAFE REPLAY, the rescue search asks the next question: which single
fixed bill, moved a little later, would make Replay feasible with the fewest days moved?

It changes nothing. It builds throwaway candidate scenarios with dataclasses.replace, runs
the unchanged optimizer.replay on each, and reports the best candidate. All money is integer
cents; amounts are returned both as cents and as text from model.fmt. Standard library only.

model.py, engine.py, optimizer.py and api.py are not changed by this module.
"""
from __future__ import annotations

import json
from dataclasses import replace

from model import MAX_FLEXIBLE, ValidationError, fmt, parse_scenario
from optimizer import replay

MAX_SHIFT = 14              # a fixed bill may be asked to move 1..14 days later
SIMULATION_BUDGET = 20_000  # stop once this many schedule simulations have run


def rescue(data: dict) -> dict:
    """Find the single fixed bill whose later due date makes Replay feasible.

    Returns a dict with ok, needed, found, stopped_early, simulations, max_shift and,
    when found, a suggestion. Never changes ``data``."""
    try:
        sc = parse_scenario(data)
    except ValidationError as e:
        return {"ok": False, "errors": e.errors}

    base = replay(sc)
    simulations = base.schedules_checked
    if base.feasible:
        # Replay already keeps every timeline at or above the bar, so nothing to rescue.
        return {
            "ok": True,
            "needed": False,
            "found": False,
            "stopped_early": False,
            "simulations": simulations,
            "max_shift": MAX_SHIFT,
        }

    by_index = {t.id: i for i, t in enumerate(sc.transactions)}
    flexible_count = sum(1 for t in sc.transactions if t.kind == "flexible")
    best = None                # (key, candidate tuple)
    stopped_early = False

    # Try shifts in increasing order; stop at the first shift that yields a feasible candidate.
    for shift in range(1, MAX_SHIFT + 1):
        found_at_this_shift = False
        for t in sc.transactions:
            if t.kind != "fixed" or t.cents >= 0:
                continue
            new_day = t.day + shift
            if new_day > sc.horizon:
                continue
            # Budget check: stop before starting another candidate once we are at the cap.
            if simulations >= SIMULATION_BUDGET:
                stopped_early = True
                break
            newtxs = tuple(
                replace(x, day=new_day) if x.id == t.id else x
                for x in sc.transactions
            )
            cand = replay(replace(sc, transactions=newtxs))
            simulations += cand.schedules_checked
            if not cand.feasible:
                continue
            found_at_this_shift = True
            # Tie-break order from Requirement 1.3: fewest days moved, then higher worst
            # balance, then smaller bill amount, then earlier original day, then earlier
            # position in the register.
            key = (shift, -cand.worst, abs(t.cents), t.day, by_index[t.id])
            entry = (key, t, new_day, shift, cand.worst)
            if best is None or key < best[0]:
                best = entry
        if stopped_early:
            break
        if found_at_this_shift:
            break

    if stopped_early and best is None:
        return {
            "ok": True,
            "needed": True,
            "found": False,
            "stopped_early": True,
            "simulations": simulations,
            "max_shift": MAX_SHIFT,
        }

    if best is None:
        return {
            "ok": True,
            "needed": True,
            "found": False,
            "stopped_early": False,
            "simulations": simulations,
            "max_shift": MAX_SHIFT,
        }

    _key, t, new_day, shift, worst_after = best
    can_try = flexible_count < MAX_FLEXIBLE
    return {
        "ok": True,
        "needed": True,
        "found": True,
        "stopped_early": False,
        "simulations": simulations,
        "max_shift": MAX_SHIFT,
        "suggestion": {
            "id": t.id,
            "label": t.label,
            "amount": t.cents,
            "amount_text": fmt(t.cents),
            "from_day": t.day,
            "to_day": new_day,
            "days_later": shift,
            "worst_after": worst_after,
            "worst_after_text": fmt(worst_after),
            "can_try": can_try,
        },
    }


def run_rescue(text: str) -> str:
    """Browser-callable wrapper around rescue; always returns JSON text, never raises."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return json.dumps({"ok": False, "errors": ["Scenario is not valid JSON"]})
    try:
        return json.dumps(rescue(data))
    except Exception as e:  # last line of defence for the browser
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})
