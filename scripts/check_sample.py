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
print(f"sample: on time low {fmt(on['worst'])}, ghost low {fmt(ghost['worst'])}, "
      f"replay low {fmt(r['replay']['worst'])}, ending {fmt(on['ending'])}, "
      f"{r['replay']['schedules_checked']} schedules, {r['replay']['changes']} changes, {r['verdict']}")
ok = (on["worst"], ghost["worst"], r["replay"]["worst"], on["ending"]) == (-8500, -13000, 6500, 47000)
sys.exit(0 if ok else 1)
