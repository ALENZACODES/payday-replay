"""Prints the sample scenario headline numbers. Used by hooks and the release review."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "py"))
from api import analyze  # noqa: E402
from model import fmt  # noqa: E402

r = analyze(json.loads((ROOT / "docs" / "sample.json").read_text()))
on, ghost = r["baseline"]
moves = r["replay"]["moves"]
print(f"sample: on time low {fmt(on['worst'])}, ghost low {fmt(ghost['worst'])}, "
      f"replay low {fmt(r['replay']['worst'])}, ending {fmt(on['ending'])}, "
      f"{r['replay']['schedules_checked']} schedules, {r['replay']['changes']} changes, {r['verdict']}")

errors = []

if (on["worst"], ghost["worst"], r["replay"]["worst"], on["ending"]) != (-8500, -13000, 6500, 47000):
    errors.append(
        f"numbers mismatch: on={on['worst']} ghost={ghost['worst']} "
        f"replay={r['replay']['worst']} ending={on['ending']}"
    )

if r["replay"]["schedules_checked"] != 4:
    errors.append(f"schedules_checked: expected 4, got {r['replay']['schedules_checked']}")

feasible_count = r["replay"].get("feasible_count", None)
if feasible_count != 1:
    errors.append(f"feasible_count: expected 1, got {feasible_count}")

if r["replay"]["changes"] != 2:
    errors.append(f"changes: expected 2, got {r['replay']['changes']}")

if r["verdict"] != "REPLAY CLEAR":
    errors.append(f"verdict: expected 'REPLAY CLEAR', got {r['verdict']!r}")

# Check the two specific moves: phones 3->11 and gear 5->12.
move_check = {m["id"]: (m["from_day"], m["to_day"]) for m in moves}
if move_check.get("phones") != (3, 11):
    errors.append(f"phones move: expected (3, 11), got {move_check.get('phones')}")
if move_check.get("gear") != (5, 12):
    errors.append(f"gear move: expected (5, 12), got {move_check.get('gear')}")

if errors:
    for e in errors:
        print(f"FAIL: {e}", file=sys.stderr)
    sys.exit(1)

sys.exit(0)
