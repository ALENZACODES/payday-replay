"""Browser smoke test for Session 20 review polish (Parts A and B).

Imports its server and helpers from scripts/smoke_test.py and copies its style, including
the CHROME environment variable. scripts/smoke_test.py still passes unchanged.

Usage: python3 scripts/smoke_session20.py [URL]   (default serves docs/ on a local port)

Part A (Requirement 6.53): the EXTRA LIFE and HAUNT ALL buttons draw an original inline
pixel SVG icon (aria-hidden) instead of a font glyph the browser cannot draw, so no stray
box or dot appears before the label.

Part B (Requirement 6.54): the first-use three-steps card's GOT IT button stays fully
usable above the sticky controls bar at 320x640, 360x740, 390x844 and 1366x768, after
scrolling into view and after tabbing focus to it.
"""
import os
import sys

from playwright.sync_api import sync_playwright

from smoke_test import accept_if_asked, axe_state, ensure_axe, pick_sample, serve  # noqa: F401


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else serve()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)

        _new_page = b.new_page

        def new_page(auto_yes=True, **kw):
            pg = _new_page(**kw)
            if auto_yes:
                pg.add_locator_handler(pg.locator("#confirm-yes"), lambda: pg.click("#confirm-yes"))
            return pg
        b.new_page = new_page

        def ready(pg, deep_linked):
            if not deep_linked:
                pg.click("#start", timeout=120000)
            pg.wait_for_selector("body[data-ready='1']", timeout=120000)

        # ------------------------------------------------------------------
        # Part A: EXTRA LIFE and HAUNT ALL buttons carry an inline SVG icon,
        # not a font glyph. The icon is aria-hidden and inside the button.
        # ------------------------------------------------------------------
        # EXTRA LIFE: demo at +3 after REPLAY is a NO SAFE REPLAY result.
        pa = b.new_page(viewport={"width": 1440, "height": 900})
        pa_errors = []
        pa.on("pageerror", lambda e: pa_errors.append(str(e)))
        pa.goto(url + "?delay=3&replay=1#fast")
        ready(pa, deep_linked=True)
        pa.wait_for_selector("#el-btn", timeout=15000)
        el = pa.evaluate(
            "() => { const b = document.getElementById('el-btn');"
            " const svg = b.querySelector('svg');"
            " return { text: b.textContent.trim(), hasSvg: !!svg,"
            " ariaHidden: svg ? svg.getAttribute('aria-hidden') : null,"
            " noEntityGlyph: !/[\\u2500-\\u2BFF]/.test(b.textContent),"
            " aria: b.getAttribute('aria-label') }; }")
        assert el["hasSvg"], "EXTRA LIFE should carry an inline SVG icon"
        assert el["ariaHidden"] == "true", f"EXTRA LIFE icon must be aria-hidden: {el}"
        assert el["noEntityGlyph"], f"EXTRA LIFE label still has a non-font glyph: {el}"
        assert "EXTRA LIFE" in el["text"], el
        assert el["aria"] and "Extra Life" in el["aria"], el
        print("Part A EXTRA LIFE: inline aria-hidden SVG icon, no font-glyph in the label, accessible name kept")

        # HAUNT ALL: four-paycheck sample shows the button.
        ph = b.new_page(viewport={"width": 1440, "height": 900})
        ph_errors = []
        ph.on("pageerror", lambda e: ph_errors.append(str(e)))
        ph.goto(url + "?sample=hourly-worker#fast")
        ready(ph, deep_linked=True)
        ph.wait_for_selector("#ha-btn", timeout=15000)
        ha = ph.evaluate(
            "() => { const b = document.getElementById('ha-btn');"
            " const svg = b.querySelector('svg');"
            " return { text: b.textContent.trim(), hasSvg: !!svg,"
            " ariaHidden: svg ? svg.getAttribute('aria-hidden') : null,"
            " noEntityGlyph: !/[\\u2500-\\u2BFF]/.test(b.textContent),"
            " aria: b.getAttribute('aria-label') }; }")
        assert ha["hasSvg"], "HAUNT ALL should carry an inline SVG icon"
        assert ha["ariaHidden"] == "true", f"HAUNT ALL icon must be aria-hidden: {ha}"
        assert ha["noEntityGlyph"], f"HAUNT ALL label still has a non-font glyph: {ha}"
        assert "HAUNT ALL" in ha["text"], ha
        assert ha["aria"] and "Haunt All" in ha["aria"], ha
        # Accessibility unchanged with the new icon on screen.
        res = axe_state(ph, "haunt all button with inline icon")
        assert not res, f"axe violations with the icon button on screen: {res}"
        assert not pa_errors, pa_errors
        assert not ph_errors, ph_errors
        print("Part A HAUNT ALL: inline aria-hidden SVG icon, no font-glyph in the label, axe 0")
        pa.close()
        ph.close()

        # ------------------------------------------------------------------
        # Part B: the first-use GOT IT button is never left under the sticky
        # controls bar, at four viewports, after scroll and after Tab focus.
        # ------------------------------------------------------------------
        for w, h in ((320, 640), (360, 740), (390, 844), (1366, 768)):
            # A fresh context guarantees empty storage, so the first-use card shows.
            ctx = b.new_context(viewport={"width": w, "height": h})
            pg = ctx.new_page()
            pg.goto(url + "#fast")
            ready(pg, deep_linked=False)
            assert pg.is_visible("#steps"), f"the three-steps card should show on first use at {w}x{h}"
            assert pg.is_visible("#steps-x"), f"GOT IT should be present at {w}x{h}"

            def bar_top():
                return pg.evaluate(
                    "() => { const c = document.querySelector('.play .controls');"
                    " if (!c) return Infinity; const r = c.getBoundingClientRect();"
                    " const cs = getComputedStyle(c);"
                    " return cs.position === 'sticky' ? r.top : Infinity; }")

            def got_it_bottom():
                return pg.evaluate(
                    "() => document.getElementById('steps-x').getBoundingClientRect().bottom")

            # (1) Default scrollIntoView (what the browser does when focus moves to a
            # partly-hidden control): GOT IT must not be left under the sticky bar.
            pg.evaluate("() => window.scrollTo(0, 0)")
            pg.wait_for_timeout(80)
            pg.eval_on_selector("#steps-x", "el => el.scrollIntoView()")
            pg.wait_for_timeout(120)
            assert got_it_bottom() <= bar_top() + 0.5, (
                f"GOT IT is under the sticky bar after scrollIntoView() at {w}x{h}: "
                f"bottom={got_it_bottom():.1f} barTop={bar_top():.1f}")

            # (2) Tabbing focus to GOT IT (from the bottom of the page) must bring its
            # whole box above the bar's top edge, not just into the layout viewport.
            pg.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
            pg.wait_for_timeout(120)
            pg.focus("#steps-x")
            pg.wait_for_timeout(120)
            assert pg.evaluate("document.activeElement.id") == "steps-x", f"GOT IT did not take focus at {w}x{h}"
            assert got_it_bottom() <= bar_top() + 0.5, (
                f"focused GOT IT is under the sticky bar at {w}x{h}: "
                f"bottom={got_it_bottom():.1f} barTop={bar_top():.1f}")

            # (3) scroll-margin-bottom is set so any scroll anchor leaves room for the bar.
            smb = pg.evaluate(
                "() => parseFloat(getComputedStyle(document.getElementById('steps-x')).scrollMarginBottom) || 0")
            assert smb >= 90, f"#steps-x needs a scroll-margin-bottom clearing the sticky bar, got {smb}px at {w}x{h}"

            # (3) The button is clickable and hides the card (it is truly usable).
            pg.click("#steps-x")
            assert pg.is_hidden("#steps"), f"GOT IT did not hide the card at {w}x{h}"
            pg.close()
            ctx.close()
        print("Part B: GOT IT stays above the sticky bar at 320x640, 360x740, 390x844 and 1366x768 (scroll and Tab)")

        b.close()
    print("smoke_session20 passed:", url)


if __name__ == "__main__":
    main()
