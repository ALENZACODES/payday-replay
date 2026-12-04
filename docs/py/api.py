"""JSON boundary used by the browser. Never raises; always returns JSON text."""
from __future__ import annotations

import json

from engine import timelines
from model import ValidationError, fmt, parse_scenario
from optimizer import replay

VERSION = "1.0.0"
_SAVE_FORMAT = "payday-replay-save"
_SUPPORTED_VERSIONS = {1}
_MAX_SAVE_BYTES = 200 * 1024  # 200 KB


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
        n = len(rep.moves)
        message = (f"{n} authorized change{'s' if n != 1 else ''} "
                   f"{'lift' if n != 1 else 'lifts'} the worst balance from {fmt(worst_before)} to {fmt(rep.worst)}.")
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


def load_save(text: str) -> dict:
    """Accept raw scenario JSON or a save-file envelope; always return a result dict.

    Valid inputs:
    - A raw scenario object (plain dict with transactions list).
    - A save object: {format: "payday-replay-save", version: 1, scenario: {...}}.

    The stored ``replay`` key is never trusted; the engine is always re-run.
    Returns the analyze() result dict, or {"ok": False, "errors": [...]}.
    """
    # Size guard before any parsing.
    if len(text.encode("utf-8")) > _MAX_SAVE_BYTES:
        return {"ok": False, "errors": [
            f"Save file exceeds the 200 KB limit ({len(text.encode('utf-8')) // 1024} KB)"
        ]}

    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return {"ok": False, "errors": ["Save file is not valid JSON"]}

    if not isinstance(data, dict):
        return {"ok": False, "errors": ["Save file root must be an object"]}

    # Detect save-file envelope.
    fmt_field = data.get("format")
    if fmt_field is not None:
        # It looks like a save envelope — validate it strictly.
        if fmt_field != _SAVE_FORMAT:
            return {"ok": False, "errors": [
                f"Unrecognised save format '{fmt_field}'; expected '{_SAVE_FORMAT}'"
            ]}
        version = data.get("version")
        if version not in _SUPPORTED_VERSIONS:
            return {"ok": False, "errors": [
                f"Unsupported save version {version!r}; supported: {sorted(_SUPPORTED_VERSIONS)}"
            ]}
        scenario = data.get("scenario")
        if not isinstance(scenario, dict):
            return {"ok": False, "errors": ["Save file missing a 'scenario' object"]}
        data = scenario

    # Basic structural check before handing to full validator.
    if "transactions" not in data:
        return {"ok": False, "errors": ["Save file missing required 'transactions' field"]}
    if not isinstance(data["transactions"], list):
        return {"ok": False, "errors": ["transactions must be a list"]}

    # Re-run the engine — never use any stored replay summary.
    return analyze(data)


def run_save(text: str) -> str:
    """Browser-callable wrapper around load_save; always returns JSON text."""
    try:
        return json.dumps(load_save(text))
    except Exception as e:  # last-resort safety net
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})


def run(text: str) -> str:
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return json.dumps({"ok": False, "errors": ["Save file is not valid JSON"]})
    try:
        return json.dumps(analyze(data))
    except Exception as e:  # last line of defence for the browser
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})
