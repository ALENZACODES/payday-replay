"""JSON boundary used by the browser. Never raises; always returns JSON text."""
from __future__ import annotations

import json

from engine import timelines
from model import ValidationError, fmt, parse_scenario
from optimizer import replay

VERSION = "1.0.0"


def _outside_window_labels(tl, sc) -> list[str]:
    """Return the labels of transactions pushed outside the horizon in a timeline."""
    by_id = {t.id: t for t in sc.transactions}
    return [by_id[tid].label for tid in tl.outside_window if tid in by_id]


def analyze(data: dict) -> dict:
    try:
        sc = parse_scenario(data)
    except ValidationError as e:
        return {"ok": False, "errors": e.errors}
    base = timelines(sc)
    rep = replay(sc)
    worst_before = min(t.worst for t in base)
    if rep.feasible and not rep.moves:
        verdict = "CLEAR"
        message = "No shortfall in any timeline. Nothing needs to move."
    elif rep.feasible:
        verdict = "REPLAY CLEAR"
        message = (f"{len(rep.moves)} authorized change{'s' if len(rep.moves) != 1 else ''} "
                   f"lift the worst balance from {fmt(worst_before)} to {fmt(rep.worst)}.")
    else:
        verdict = "NO SAFE REPLAY"
        message = (f"No authorized schedule keeps every timeline at or above zero. "
                   f"The closest option reaches {fmt(rep.worst)}.")

    # Attach outside_window_labels to each baseline timeline dict so the
    # browser can name the excluded deposits without doing any money math.
    baseline_dicts = []
    for tl in base:
        d = tl.to_dict()
        d["outside_window_labels"] = _outside_window_labels(tl, sc)
        baseline_dicts.append(d)

    return {
        "ok": True,
        "version": VERSION,
        "name": sc.name,
        "horizon": sc.horizon,
        "ghost_delay": sc.ghost_delay,
        "start": sc.start_cents,
        "baseline": baseline_dicts,
        "worst_before": worst_before,
        "replay": rep.to_dict(),
        "verdict": verdict,
        "message": message,
    }


def run(text: str) -> str:
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return json.dumps({"ok": False, "errors": ["Save file is not valid JSON"]})
    try:
        return json.dumps(analyze(data))
    except Exception as e:  # last line of defence for the browser
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})
