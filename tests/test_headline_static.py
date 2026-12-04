"""Static checks for the answer-first headline module (spec .kiro/specs/transport).

These run without a browser: they read the source of docs/headline.js and docs/app.js
and assert the module is wired in and does no money formatting (property T-3), and that
app.js dispatches the two payday:refresh events the add-on modules listen for.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
HEADLINE = DOCS / "headline.js"
APP = DOCS / "app.js"


def test_headline_module_is_imported_with_the_build_stamp():
    src = APP.read_text()
    assert 'import "./headline.js?v=16";' in src, (
        "app.js must import ./headline.js?v=16 (see APP.JS EDITS edit 1)"
    )


def test_headline_does_no_money_formatting():
    """T-3 for docs/headline.js: no float money formatting or cents arithmetic."""
    src = HEADLINE.read_text()
    for banned in ("toFixed", "toLocaleString", "Intl.NumberFormat", "/ 100", "* 100"):
        assert banned not in src, f"headline.js must not contain {banned!r} (property T-3)"


def test_app_js_dispatches_refresh_events():
    """Both payday:refresh dispatch lines are present, each exactly once (APP.JS EDITS 3 and 4)."""
    src = APP.read_text()
    not_ok = re.findall(r'document\.dispatchEvent\(new CustomEvent\("payday:refresh", \{ detail: \{ ok: false \} \}\)\)', src)
    ok = re.findall(r'document\.dispatchEvent\(new CustomEvent\("payday:refresh", \{ detail: \{ ok: true \} \}\)\)', src)
    assert len(not_ok) == 1, f"expected exactly one ok:false dispatch, found {len(not_ok)}"
    assert len(ok) == 1, f"expected exactly one ok:true dispatch, found {len(ok)}"
