"""Static checks on docs/style.css for the controls row (Requirements 6.48, 6.49, task 114).

The controls row must wrap so COPY SHARE LINK drops onto its own line instead of
squeezing REWIND and REPLAY, and the two big buttons must refuse to break their
labels. These are plain-text checks on the stylesheet (no browser); the live
layout is checked by scripts/layout_check.py and the smoke test.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS = (ROOT / "docs" / "style.css").read_text()


def _rules_for(selector_substr):
    """Return the declaration blocks of every rule whose selector list contains selector_substr."""
    blocks = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", CSS):
        sel, body = m.group(1).strip(), m.group(2)
        if selector_substr in sel:
            blocks.append((sel, body))
    return blocks


def test_controls_row_wraps():
    """No rule for `.play .controls` declares flex-wrap: nowrap, and at least one declares flex-wrap: wrap."""
    blocks = _rules_for(".play .controls")
    assert blocks, "no `.play .controls` rule found"
    wraps = False
    for sel, body in blocks:
        # Only the rule that targets the controls container itself (not a descendant like .btn-big).
        if ".btn-big" in sel or "#btn-share" in sel:
            continue
        m = re.search(r"flex-wrap\s*:\s*([a-z-]+)", body)
        if m:
            assert m.group(1) != "nowrap", f"`.play .controls` must not set flex-wrap: nowrap ({sel})"
            if m.group(1) == "wrap":
                wraps = True
    assert wraps, "at least one `.play .controls` rule must declare flex-wrap: wrap"


def test_big_buttons_do_not_wrap_their_label():
    """A rule for `.play .controls .btn-big` declares white-space: nowrap."""
    blocks = _rules_for(".play .controls .btn-big")
    assert blocks, "no `.play .controls .btn-big` rule found"
    assert any(re.search(r"white-space\s*:\s*nowrap", body) for _, body in blocks), \
        "`.play .controls .btn-big` must declare white-space: nowrap"
