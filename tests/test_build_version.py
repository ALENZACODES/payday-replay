"""One build number stamps every asset, so a deploy never serves a stale mix of files.

Guards item 1: docs/app.js carries a single BUILD constant used for every fetch, every
local asset reference in docs/index.html carries ?v=<BUILD>, and the footer build text
matches. A missing or mismatched version fails loudly here.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP = ROOT / "docs" / "app.js"
INDEX = ROOT / "docs" / "index.html"


def _build_number():
    """The one build number declared in app.js: const BUILD = "14";"""
    m = re.search(r'const\s+BUILD\s*=\s*"(\d+)"', APP.read_text())
    assert m, "app.js must declare a single BUILD constant, e.g. const BUILD = \"14\";"
    return m.group(1)


def test_app_js_has_one_build_constant():
    assert _build_number()


def test_every_fetch_in_app_js_is_versioned():
    """Every fetch("...") in app.js points at a local file stamped ?v=<BUILD>.

    External URLs (CDN, GitHub) are not versioned here and are skipped; a local
    path without ?v=<BUILD> (literal or via the BUILD constant) fails.
    """
    build = _build_number()
    src = APP.read_text()
    # fetch("...") or fetch(`...`) with either quote style
    for m in re.finditer(r"fetch\(\s*([`\"'])(.*?)\1", src):
        target = m.group(2)
        if target.startswith("http://") or target.startswith("https://"):
            continue
        # Accept either a literal ?v=14 or the ?v=${BUILD} template form.
        ok = f"?v={build}" in target or "?v=${BUILD}" in target
        assert ok, f"fetch target {target!r} is not stamped with ?v={build}"


def test_every_local_asset_in_index_is_versioned():
    """Every local href/src in index.html carries ?v=<BUILD>."""
    build = _build_number()
    html = INDEX.read_text()
    refs = re.findall(r'(?:href|src)="([^"]+)"', html)
    local_ext = (".css", ".js", ".svg", ".png", ".json", ".ttf", ".woff", ".woff2")
    checked = 0
    for ref in refs:
        if ref.startswith("http://") or ref.startswith("https://") or ref.startswith("#"):
            continue
        base = ref.split("?", 1)[0]
        if not base.endswith(local_ext):
            continue  # anchors to other pages (judges.html) are not versioned assets
        checked += 1
        assert f"?v={build}" in ref, f"index.html asset {ref!r} is not stamped with ?v={build}"
    assert checked > 0, "no local assets found to check in index.html"


def test_footer_build_number_matches():
    build = _build_number()
    html = INDEX.read_text()
    m = re.search(r'id="build"[^>]*>\s*Build\s+(\d+),', html)
    assert m, 'index.html footer must contain an id="build" span reading "Build N, ..."'
    assert m.group(1) == build, (
        f"footer build number {m.group(1)!r} differs from BUILD {build!r}"
    )
