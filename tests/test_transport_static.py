"""Static checks for the transport module (spec .kiro/specs/transport).

Without a browser: assert the module is wired in, does no money formatting (property T-3),
and that renderChart's svg line carries the chart scale data attributes (APP.JS EDITS edit 2).
"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
TRANSPORT = DOCS / "transport.js"
APP = DOCS / "app.js"


def test_transport_module_is_imported_with_the_build_stamp():
    src = APP.read_text()
    assert 'import "./transport.js?v=19";' in src, (
        "app.js must import ./transport.js?v=19 (see APP.JS EDITS edit 1)"
    )


def test_transport_does_no_money_formatting():
    """T-3 for docs/transport.js: no float money formatting or cents arithmetic."""
    src = TRANSPORT.read_text()
    for banned in ("toFixed", "toLocaleString", "Intl.NumberFormat", "/ 100", "* 100"):
        assert banned not in src, f"transport.js must not contain {banned!r} (property T-3)"


def test_chart_svg_carries_its_scale():
    """renderChart's opening <svg ...> tag carries the chart scale data attributes."""
    src = APP.read_text()
    for attr in ('data-w="${W}"', 'data-h="${H}"', 'data-l="${L}"',
                 'data-r="${R}"', 'data-t="${T}"', 'data-b="${B}"', 'data-n="${n}"'):
        assert attr in src, f"renderChart svg line must carry {attr} (APP.JS EDITS edit 2)"
