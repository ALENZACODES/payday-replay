"""The Kiro share quoted in the docs must match a recount from git.

docs/kiro-share.json holds the last count and the commit it was made at. This test recounts from
git history up to that commit and checks the numbers, and checks that the README, the judge guide and
KIRO.md quote the same numbers. It skips when the tests run from a source zip with no git history.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))


def _share():
    return json.loads((ROOT / "docs" / "kiro-share.json").read_text())


def test_docs_quote_the_counted_share():
    j = _share()
    code = f"{j['code'][0]:,} of {j['code'][1]:,}"
    tests = f"{j['tests'][0]:,} of {j['tests'][1]:,}"
    for name in ("README.md", "JUDGES.md", "KIRO.md"):
        text = (ROOT / name).read_text()
        assert code in text and tests in text, f"{name} does not quote {code} code lines and {tests} test lines"
        assert j["commit"] in text, f"{name} does not name the commit {j['commit']}"


def test_share_matches_a_recount_from_git():
    j = _share()
    try:
        subprocess.run(["git", "cat-file", "-e", j["commit"] + "^{commit}"], cwd=ROOT, check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("no git history here (source zip) so the count cannot be repeated")
    import kiro_share
    cwd = Path.cwd()
    import os
    os.chdir(ROOT)
    try:
        fresh = kiro_share.count(j["commit"])
    finally:
        os.chdir(cwd)
    assert fresh == j, f"docs/kiro-share.json says {j} but git says {fresh}"


def test_mixed_session_6_is_not_credited_to_kiro():
    """Session 6 was finished outside Kiro after the free plan limit, so its commit is reported apart, never as Kiro."""
    import kiro_share
    assert "2d714d8" in kiro_share.MIXED
    assert not (kiro_share.KIRO & kiro_share.MIXED)
