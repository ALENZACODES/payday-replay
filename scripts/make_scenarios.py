"""Copies the six worked scenarios from tests/fixtures/scenarios into docs/scenarios.json for the SAMPLE menu.

Run: python3 scripts/make_scenarios.py. tests/test_scenarios.py fails if the two drift apart.
Made outside Kiro (build 13).
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
ORDER = ["student", "hourly-worker", "freelancer", "multiple-paychecks", "bills-exceed-funds", "deposit-outside-window"]


def build() -> list:
    out = []
    for stem in ORDER:
        fx = json.loads((ROOT / "tests" / "fixtures" / "scenarios" / f"{stem}.json").read_text())
        out.append({"id": stem, "about": fx["about"], "scenario": fx["scenario"]})
    return out


if __name__ == "__main__":
    (ROOT / "docs" / "scenarios.json").write_text(json.dumps(build(), indent=1) + "\n")
    print("wrote docs/scenarios.json")
