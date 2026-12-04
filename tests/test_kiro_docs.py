"""The Kiro write-up (KIRO.md) must agree with the repository (Requirement 6.52).

- the Custom agents section names every agent file under .kiro/agents (and does
  not say "Not used" while an agent exists);
- the automatic-hook count it states adds up from its per-session list, matches
  the label table, does not exceed the matching entries in evidence/hook-runs.log,
  and agrees with every "ran by itself N times" figure in README.md, JUDGES.md,
  docs/index.html and docs/judges.html.
"""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
KIRO = (ROOT / "KIRO.md").read_text()
AGENTS_DIR = ROOT / ".kiro" / "agents"
HOOK_LOG = ROOT / "evidence" / "hook-runs.log"


def _section(text, start_marker, end_marker):
    """The text between start_marker and the next end_marker (exclusive)."""
    i = text.index(start_marker)
    j = text.index(end_marker, i + len(start_marker))
    return text[i + len(start_marker):j]


def test_custom_agents_section_matches_agents_folder():
    agent_files = sorted(AGENTS_DIR.glob("*.json"))
    if not agent_files:
        pytest.skip("no custom agents under .kiro/agents")
    section = _section(KIRO, "## 2. Custom agents", "## 3.")
    assert "Not used" not in section, "Custom agents section still says 'Not used' while an agent exists"
    for f in agent_files:
        name = json.loads(f.read_text())["name"]
        assert name in section, f"agent '{name}' from {f.name} is not named in the Custom agents section"


def test_hook_counts_are_consistent():
    # The financial-regression.json row of the hooks table states a total and a per-session list.
    row = next((ln for ln in KIRO.splitlines() if "financial-regression.json" in ln), None)
    assert row, "no financial-regression.json row in KIRO.md"
    # "yes, N times ...: 3 in session 2, 11 in session 4, ..."
    total_m = re.search(r"(\d+)\s+times", row)
    assert total_m, f"no total in the financial-regression.json row: {row}"
    total = int(total_m.group(1))
    per_session = [int(n) for n in re.findall(r"(\d+)\s+in session", row)]
    assert per_session, f"no per-session breakdown in the row: {row}"
    assert sum(per_session) == total, f"per-session list {per_session} sums to {sum(per_session)}, not {total}"

    # The financial-agent-save row of the label table states the same total.
    label_row = next((ln for ln in KIRO.splitlines()
                      if "financial-agent-save" in ln and "|" in ln and "regression" not in ln), None)
    assert label_row, "no financial-agent-save label-table row in KIRO.md"
    label_total = int(re.search(r"(\d+)", label_row.split("|")[-2]).group(1))
    assert label_total == total, f"label table says {label_total}, hooks row says {total}"

    # The total must not exceed the automatic entries in evidence/hook-runs.log.
    log_runs = sum(1 for ln in HOOK_LOG.read_text().splitlines() if "hook=financial-agent-save" in ln)
    assert total <= log_runs, f"KIRO.md claims {total} runs but the log holds only {log_runs}"

    # Every "ran by itself N times" figure across the docs matches the same total.
    for rel in ("README.md", "JUDGES.md", "docs/index.html", "docs/judges.html"):
        text = (ROOT / rel).read_text()
        for m in re.finditer(r"ran by itself (\d+) times", text):
            assert int(m.group(1)) == total, f"{rel} says 'ran by itself {m.group(1)} times', not {total}"
