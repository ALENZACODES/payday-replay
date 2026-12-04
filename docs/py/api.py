"""JSON boundary used by the browser. Never raises; always returns JSON text."""
from __future__ import annotations

import json

from engine import row_balances, timelines
from model import MAX_GHOST_DELAY, ValidationError, fmt, parse_scenario, to_cents
from optimizer import replay

VERSION = "1.0.0"
_SAVE_FORMAT = "payday-replay-save"
_SUPPORTED_VERSIONS = {1}
_MAX_SAVE_BYTES = 200 * 1024  # 200 KB
MAX_STRESS_DELAY = MAX_GHOST_DELAY  # evaluate ghost delays 0..5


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
    buffer = sc.buffer_cents
    worst_before = min(t.worst for t in base)
    shortfall = None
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
        # Requirement 9.4: every NO SAFE REPLAY carries a shortfall explanation,
        # including the default buffer of 0 (the bar is then "at or above zero").
        shortfall = _shortfall(rep, buffer)
        line = f"at or above {fmt(buffer)}" if buffer > 0 else "at or above zero"
        message = (f"No authorized schedule keeps every timeline {line}. "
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
        "row_balances": row_balances(sc.start_cents, sc.transactions, sc.horizon),
        "replay_row_balances": row_balances(sc.start_cents, sc.transactions, sc.horizon,
                                            {m[0]: m[3] for m in rep.moves}),
        "baseline": baseline_dicts,
        "worst_before": worst_before,
        "replay": rep.to_dict(),
        "verdict": verdict,
        "message": message,
        **({"buffer": sc.buffer_cents} if sc.buffer_cents else {}),
        **({"shortfall": shortfall} if shortfall is not None else {}),
    }


def _shortfall(rep, buffer: int) -> dict:
    """Informational explanation of the closest option when no replay is safe.

    All fields are plain numbers for the browser to format. It names no borrowing
    product; the shortfall is simply how far the closest option falls below the
    cushion and how much starting cash would close the gap under the model.
    """
    lowest = rep.worst
    first_day = None
    worst_days = 0
    for tl in rep.timelines:
        below_here = 0
        for i, lo in enumerate(tl.lows, start=1):
            if lo < buffer:
                below_here += 1
                if first_day is None or i < first_day:
                    first_day = i
        worst_days = max(worst_days, below_here)
    # When no replay is safe, the closest option is below the cushion on some day,
    # so first_day is always set here.
    assert first_day is not None, "no day below the cushion in a NO SAFE REPLAY result"
    return {
        "lowest": lowest,
        "first_day": first_day,
        "days": worst_days,
        "cash_needed": max(0, buffer - lowest),
        "buffer": buffer,
    }


def _dollars(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    c = abs(cents)
    return f"{sign}{c // 100}.{c % 100:02d}"


def scenario_to_dict(sc) -> dict:
    """The validated scenario in the browser's input shape, built from parsed values only.

    Anything in the imported file that the validator did not read (stray keys,
    nested objects, a stored replay) is gone from this copy.
    """
    txs = []
    for t in sc.transactions:
        d = {"id": t.id, "label": t.label, "amount": _dollars(t.cents), "day": t.day, "kind": t.kind}
        if t.kind == "flexible":
            d["alt_day"] = t.alt_day
        if t.kind == "income":
            d["delayable"] = t.delayable
        txs.append(d)
    result = {"name": sc.name, "start_balance": _dollars(sc.start_cents), "horizon_days": sc.horizon,
              "ghost_delay_days": sc.ghost_delay, "transactions": txs}
    if sc.buffer_cents:
        result["min_buffer"] = _dollars(sc.buffer_cents)
    return result


def load_save(text: str) -> dict:
    """Accept raw scenario JSON or a save-file envelope; always return a result dict.

    Valid inputs:
    - A raw scenario object (plain dict with transactions list).
    - A save object: {format: "payday-replay-save", version: 1, scenario: {...}}.

    The stored ``replay`` key is never trusted; the engine is always re-run.
    Returns the analyze() result dict plus a "scenario" key holding the validated,
    normalized scenario (the browser must load that object and nothing else),
    or {"ok": False, "errors": [...]}.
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
        # type(...) is int keeps True, 1.0, lists and objects from passing as the number 1.
        if type(version) is not int or version not in _SUPPORTED_VERSIONS:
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
    out = analyze(data)
    if out.get("ok"):
        out["scenario"] = scenario_to_dict(parse_scenario(data))
    return out


def run_save(text: str) -> str:
    """Browser-callable wrapper around load_save; always returns JSON text."""
    try:
        return json.dumps(load_save(text))
    except Exception as e:  # last-resort safety net
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})


# ---------- payday stress test ----------

def stress_test(data: dict) -> dict:
    """Evaluate ghost delays 0..5 in one call. Never changes the input scenario.

    Each row carries: delay, safe (an authorized schedule keeps every timeline at
    or above the buffer), changes (the replay's choice), worst (cents), moves (the
    labels of the chosen moves) and outside_window_labels (deposits the delay
    pushed past the horizon). max_survivable_delay is the largest d such that every
    delay 0..d is safe, or null when delay 0 is not safe. Income marked not
    delayable never moves, because the engine honors the delayable flag.
    """
    from dataclasses import replace

    try:
        sc = parse_scenario(data)
    except ValidationError as e:
        return {"ok": False, "errors": e.errors}

    by_id = {t.id: t for t in sc.transactions}
    rows = []
    for delay in range(MAX_STRESS_DELAY + 1):
        # A throwaway copy with this delay; the user's scenario is never touched.
        copy = replace(sc, ghost_delay=delay)
        rep = replay(copy)
        outside = []
        seen = set()
        for tl in rep.timelines:
            for tid in tl.outside_window:
                if tid in by_id and tid not in seen:
                    seen.add(tid)
                    outside.append(by_id[tid].label)
        rows.append({
            "delay": delay,
            "safe": rep.feasible,
            "changes": len(rep.moves),
            "worst": rep.worst,
            "moves": [m[1] for m in rep.moves],
            "outside_window_labels": outside,
        })

    max_survivable = None
    for row in rows:
        if row["safe"]:
            max_survivable = row["delay"]
        else:
            break

    return {
        "ok": True,
        "version": VERSION,
        "name": sc.name,
        "buffer": sc.buffer_cents,
        "rows": rows,
        "max_survivable_delay": max_survivable,
    }


def run_stress(text: str) -> str:
    """Browser-callable wrapper around stress_test; always returns JSON text."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return json.dumps({"ok": False, "errors": ["Scenario is not valid JSON"]})
    try:
        return json.dumps(stress_test(data))
    except Exception as e:  # last line of defence for the browser
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})


def _run_analyze(text: str) -> str:
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return json.dumps({"ok": False, "errors": ["Save file is not valid JSON"]})
    try:
        return json.dumps(analyze(data))
    except Exception as e:  # last line of defence for the browser
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})


def run(text: str) -> str:
    return _run_analyze(text)


# ---------- bill import ----------

def find_bills(text: str, kind: str = "csv", sign: str = "auto", date_format: str = "auto") -> dict:
    """Recurring bills found in CSV text or in text lines read from a PDF or photo.

    sign says how money out is written ('negative', 'positive' or 'auto') and date_format how
    slash dates read ('mdy', 'dmy' or 'auto'); see bills.extract."""
    import bills  # imported here so the engine files stay usable without the importer
    return bills.extract(text, kind, sign, date_format)


def run_bills(text: str, kind: str = "csv", sign: str = "auto", date_format: str = "auto") -> str:
    try:
        return json.dumps(find_bills(text, kind, sign, date_format))
    except Exception as e:  # last-resort safety net
        return json.dumps({"ok": False, "errors": [f"Could not read that file: {e}"]})


def add_bills(scenario_text: str, bills_text: str) -> dict:
    """Merge reviewed bills into a scenario and validate the result like a save file.

    Each bill is {label, amount (dollars, positive), day}. They become fixed expenses.
    A day past the end of the month is moved to the last day. A bill that is already in
    the register (same label, same amount, same due day, and an expense) is skipped and named in
    "skipped" so the screen can warn. The same name and amount on a different day is a different
    obligation and is kept, so two $950 rents on the 5th and the 20th are both added. The merged scenario goes through
    load_save, so the same limits and checks apply as for an imported file.
    """
    try:
        sc = json.loads(scenario_text)
        picked = json.loads(bills_text)
    except (TypeError, ValueError):
        return {"ok": False, "errors": ["Could not read the bills."]}
    if not isinstance(sc, dict) or not isinstance(sc.get("transactions"), list) or not isinstance(picked, list):
        return {"ok": False, "errors": ["Could not read the bills."]}
    if not picked:
        return {"ok": False, "errors": ["No bills were chosen."]}
    horizon = sc.get("horizon_days", 30)
    horizon = horizon if isinstance(horizon, int) and not isinstance(horizon, bool) and horizon > 0 else 30
    txs = [dict(t) for t in sc["transactions"] if isinstance(t, dict)]
    taken = {str(t.get("id")) for t in txs}
    have = set()
    for t in txs:
        try:
            c = to_cents(t.get("amount"))
        except ValueError:
            continue
        if c < 0 and isinstance(t.get("day"), int) and not isinstance(t.get("day"), bool):   # expenses only, with their day
            have.add((str(t.get("label", "")).strip().lower(), -c, t["day"]))
    added, skipped, moved = 0, [], []
    n = 0
    for b in picked:
        if not isinstance(b, dict):
            return {"ok": False, "errors": ["Could not read the bills."]}
        label = str(b.get("label", "")).strip()
        try:
            cents = abs(to_cents(str(b.get("amount", "")).lstrip("-")))
        except ValueError:
            return {"ok": False, "errors": [f"'{label or 'A bill'}': '{b.get('amount')}' is not a dollar amount"]}
        day = b.get("day")
        if isinstance(day, bool) or not isinstance(day, (int, str)):
            return {"ok": False, "errors": [f"'{label or 'A bill'}': due day must be a whole number"]}
        try:
            day = int(day)
        except ValueError:
            return {"ok": False, "errors": [f"'{label or 'A bill'}': due day must be a whole number"]}
        if day < 1:
            return {"ok": False, "errors": [f"'{label or 'A bill'}': due day must be at least 1"]}
        if day > horizon:
            moved.append(label)
            day = horizon
        if (label.lower(), cents, day) in have:
            skipped.append(label)
            continue
        n += 1
        while f"bill{n}" in taken:
            n += 1
        taken.add(f"bill{n}")
        txs.append({"id": f"bill{n}", "label": label, "amount": f"-{cents // 100}.{cents % 100:02d}", "day": day, "kind": "fixed"})
        have.add((label.lower(), cents, day))
        added += 1
    if added == 0:
        return {"ok": False, "errors": ["Those bills are already in the register."], "skipped": skipped}
    merged = dict(sc)
    merged.pop("format", None)
    merged["transactions"] = txs
    out = load_save(json.dumps(merged))
    if not out.get("ok"):
        return out
    out["added"] = added
    out["skipped"] = skipped
    out["moved"] = moved
    return out


def run_add_bills(scenario_text: str, bills_text: str) -> str:
    try:
        return json.dumps(add_bills(scenario_text, bills_text))
    except Exception as e:  # last-resort safety net
        return json.dumps({"ok": False, "errors": [f"Unexpected error: {e}"]})

