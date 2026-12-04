"""Session 13 (Requirements 6.43–6.47): the generated judges page and the hero screenshots.

The judges page (``docs/judges.html``) is built from ``JUDGES.md`` by
``scripts/make_judges_page.py``. These tests build the page into a temporary
directory with the generator's own ``build_html`` function (no network, no
browser) and assert the accessibility and stamping rules:

* every scrollable table wrapper ``div.tw`` is a focusable region with an
  accessible name (6.43);
* no empty ``<th>`` survives (6.44);
* every local ``src``/``href``/``url()`` carries ``?v=19`` (6.45);
* every GitHub repo link is pinned to the b19 submission tag (6.45).

They also exercise the screenshot guard ``make_screenshots.assert_in_frame``
with a stubbed page object, so the "verdict and REPLAY LOW must be inside the
captured area" rule (6.47) is tested without launching a browser.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import make_judges_page as mjp  # noqa: E402
import make_screenshots as mss  # noqa: E402

EXPECTED_TAG = "kiroween-submission-2026-12-04-b19"
STAMP = "?v=19"


@pytest.fixture(scope="module")
def html():
    """The judges page HTML, built fresh from JUDGES.md (not read from disk)."""
    return mjp.build_html()


# --- helpers -------------------------------------------------------------


class _TableWrappers(HTMLParser):
    """Collects the attributes of every <div class="tw"> opening tag."""

    def __init__(self):
        super().__init__()
        self.wrappers = []

    def handle_starttag(self, tag, attrs):
        if tag != "div":
            return
        a = dict(attrs)
        if "tw" in (a.get("class") or "").split():
            self.wrappers.append(a)


def _tw_attrs(html):
    p = _TableWrappers()
    p.feed(html)
    return p.wrappers


class _EmptyTh(HTMLParser):
    """Finds <th> elements whose text content is empty or whitespace only."""

    def __init__(self):
        super().__init__()
        self._in_th = False
        self._buf = []
        self.empty = 0
        self.total = 0

    def handle_starttag(self, tag, attrs):
        if tag == "th":
            self._in_th = True
            self._buf = []

    def handle_endtag(self, tag):
        if tag == "th" and self._in_th:
            self._in_th = False
            self.total += 1
            if not "".join(self._buf).strip():
                self.empty += 1

    def handle_data(self, data):
        if self._in_th:
            self._buf.append(data)


def _empty_th_count(html):
    p = _EmptyTh()
    p.feed(html)
    return p.empty, p.total


# Local references the page loads: src="...", href="...", and url(...) in CSS.
# A "local" reference is one that is not http(s), not a #fragment and not a
# bare "./" play link handled separately.
_LOCAL_SRC_HREF = re.compile(r'(?:src|href)="([^"]+)"')
_CSS_URL = re.compile(r'url\(["\']?([^"\')]+)["\']?\)')
_REPO_LINK = re.compile(
    r'https://github\.com/[^/"]+/payday-replay/(?:blob|tree)/([^/"]+)/'
)


def _is_local(ref):
    return not (
        ref.startswith(("http://", "https://", "#", "mailto:", "data:"))
    )


def _local_refs(html):
    refs = []
    for m in _LOCAL_SRC_HREF.finditer(html):
        ref = m.group(1)
        if _is_local(ref):
            refs.append(ref)
    for m in _CSS_URL.finditer(html):
        ref = m.group(1)
        if _is_local(ref):
            refs.append(ref)
    return refs


# --- Requirement 6.43: focusable table regions ---------------------------


def test_every_table_wrapper_is_a_focusable_region(html):
    wrappers = _tw_attrs(html)
    assert wrappers, "expected at least one div.tw table wrapper"
    for w in wrappers:
        assert w.get("tabindex") == "0", f"div.tw missing tabindex=0: {w}"
        assert w.get("role") == "region", f"div.tw missing role=region: {w}"


def test_every_table_wrapper_has_an_accessible_name(html):
    for w in _tw_attrs(html):
        name = (w.get("aria-label") or "").strip()
        assert name, f"div.tw has no accessible name (aria-label): {w}"


def test_table_regions_have_unique_names(html):
    """Requirement 6.51: every role=region aria-label on the judges page is unique, so axe-core's
    landmark-unique rule raises no violation (two tables under one heading must not collide)."""
    names = []
    for w in _tw_attrs(html):
        if (w.get("role") or "") == "region":
            names.append((w.get("aria-label") or "").strip())
    assert names, "expected the page to contain role=region table wrappers"
    dups = {n for n in names if names.count(n) > 1}
    assert not dups, f"duplicate region names on the judges page: {sorted(dups)} in {names}"


def test_table_wrappers_have_a_visible_focus_ring(html):
    # A :focus-visible rule on .tw must exist so focus is never colour alone.
    assert re.search(r"\.tw:focus-visible\b", html), "no .tw:focus-visible rule"


# --- Requirement 6.44: no empty table headers ----------------------------


def test_no_empty_table_header(html):
    empty, total = _empty_th_count(html)
    assert total > 0, "expected the page to contain table headers"
    assert empty == 0, f"{empty} of {total} <th> are empty"


# --- Requirement 6.45: local stamps and pinned repo links -----------------


def test_tag_constant_is_the_b19_tag():
    assert mjp.TAG == EXPECTED_TAG, f"TAG is {mjp.TAG!r}, expected {EXPECTED_TAG!r}"


def test_every_local_reference_is_stamped_v19(html):
    unstamped = [r for r in _local_refs(html) if STAMP not in r]
    assert not unstamped, f"local references without {STAMP}: {unstamped}"


def test_every_repo_link_is_pinned_to_b19(html):
    refs = _REPO_LINK.findall(html)
    assert refs, "expected GitHub repo blob/tree links on the page"
    wrong = sorted({r for r in refs if r != EXPECTED_TAG})
    assert not wrong, f"repo links not pinned to {EXPECTED_TAG}: {wrong}"


# --- Requirement 6.47: hero screenshots show the verdict and REPLAY LOW ----


class _StubBox:
    """A minimal Playwright-like page: #verdict and #s-replay boxes + viewport."""

    def __init__(self, viewport, boxes):
        self._viewport = viewport
        self._boxes = boxes

    def viewport_size(self):
        return self._viewport

    def eval_on_selector(self, selector, _expr):
        return self._boxes[selector]


def _box(x, y, w, h):
    return {"x": x, "y": y, "width": w, "height": h}


def test_assert_in_frame_passes_when_both_boxes_are_inside():
    pg = _StubBox(
        {"width": 1440, "height": 900},
        {"#verdict": _box(40, 100, 300, 40), "#s-replay": _box(40, 160, 200, 60)},
    )
    # Must not raise.
    mss.assert_in_frame(pg, "3-replay.png")


def test_assert_in_frame_raises_when_a_box_is_below_the_fold():
    pg = _StubBox(
        {"width": 1440, "height": 900},
        {"#verdict": _box(40, 950, 300, 40), "#s-replay": _box(40, 160, 200, 60)},
    )
    with pytest.raises(AssertionError):
        mss.assert_in_frame(pg, "3-replay.png")


def test_assert_in_frame_raises_when_a_box_is_off_the_right_edge():
    pg = _StubBox(
        {"width": 1440, "height": 900},
        {"#verdict": _box(40, 100, 300, 40), "#s-replay": _box(1400, 160, 200, 60)},
    )
    with pytest.raises(AssertionError):
        mss.assert_in_frame(pg, "4-no-safe-replay.png")
