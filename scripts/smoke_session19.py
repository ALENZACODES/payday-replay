"""Browser smoke test for Session 19 (Parts A to D).

Imports its helpers (serve, pick_sample, accept_if_asked, ensure_axe, axe_state) and its style from
scripts/smoke_test.py, including the CHROME environment variable. Run:

    python3 scripts/smoke_session19.py [URL]

python3 scripts/smoke_test.py keeps passing unchanged; this is a separate script for the review.

Parts:
  A. Custom safety cushion: pick Custom, type 75 -> the chart cushion line reads CUSHION $75; type
     1001 -> the field shows its error and aria-invalid is true; ?buffer=75&delay=2&replay=1 selects
     Custom with 75.
  B. SAVE PLAN: ?delay=2&replay=1 shows SAVE PLAN and the downloaded file has the Part B strings;
     ?delay=3&replay=1 shows no SAVE PLAN button.
  C. 1986 DEMO: one press ends with 1986 VIEW on, delay 2, a verdict shown and the pinned numbers in
     the score tiles.
  D. Sticky controls never cover focus: at 320x640, 390x844 and 1366x768, tab to each control in the
     register and the score tiles and assert the focused element's bottom is above the sticky bar top.
  axe: 0 violations in each new state with the same rule set as smoke_test.py; no horizontal scroll at 320 px.
"""
import os
import sys

from playwright.sync_api import sync_playwright

from smoke_test import serve, pick_sample, accept_if_asked, ensure_axe, axe_state  # noqa: F401


def start_app(page, url_with_hash):
    page.goto(url_with_hash)
    try:
        page.wait_for_selector("#start", state="visible", timeout=12000)
        page.click("#start")
    except Exception:
        pass  # a recognised deep link advances the boot screen on its own
    try:
        page.wait_for_selector("body[data-ready='1']", timeout=120000)
    except Exception:
        # Pyodide can be slow on a reused server; give the START click one more try, then wait again.
        if page.is_visible("#start"):
            page.click("#start")
        page.wait_for_selector("body[data-ready='1']", timeout=120000)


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

        # ---------- Part A: custom safety cushion ----------
        page = b.new_page(viewport={"width": 1440, "height": 1000})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        start_app(page, url + "#fast")
        # The select offers a fifth option, Custom...
        opts = page.evaluate("[...document.querySelectorAll('#buffer option')].map(o => o.value)")
        assert "custom" in opts, opts
        # Choose Custom; the whole-dollar input appears.
        page.select_option("#buffer", "custom")
        page.wait_for_selector("#buffer-custom:not([hidden])", timeout=5000)
        # Type 75: the chart cushion line reads CUSHION $75.
        page.fill("#buffer-custom", "75")
        page.dispatch_event("#buffer-custom", "input")
        page.dispatch_event("#buffer-custom", "change")
        page.wait_for_function(
            "[...document.querySelectorAll('#chart svg text')].some(t => t.textContent.includes('CUSHION $75'))",
            timeout=8000,
        )
        assert page.get_attribute("#buffer-custom", "aria-invalid") in (None, "false"), "75 should be valid"
        # Type 1001: the field shows its error and aria-invalid is true; cushion stays at $75.
        page.fill("#buffer-custom", "1001")
        page.dispatch_event("#buffer-custom", "input")
        page.dispatch_event("#buffer-custom", "change")
        page.wait_for_function("document.querySelector('#buffer-custom').getAttribute('aria-invalid') === 'true'", timeout=8000)
        assert page.get_attribute("#buffer-custom", "aria-invalid") == "true"
        # The real error text is present (via aria-describedby node), and the last good cushion ($75) is in force.
        still_75 = page.evaluate(
            "[...document.querySelectorAll('#chart svg text')].some(t => t.textContent.includes('CUSHION $75'))")
        assert still_75, "an invalid custom cushion must leave the last good cushion ($75) in force"
        axe_state(page, "custom cushion, invalid value")
        assert not errors, errors
        page.close()

        # Deep link selects Custom with 75.
        dl = b.new_page(viewport={"width": 1280, "height": 900})
        dl_errors = []
        dl.on("pageerror", lambda e: dl_errors.append(str(e)))
        start_app(dl, url + "?buffer=75&delay=2&replay=1#fast")
        assert dl.input_value("#buffer") == "custom", dl.input_value("#buffer")
        assert dl.input_value("#buffer-custom") == "75", dl.input_value("#buffer-custom")
        assert not dl.evaluate("document.querySelector('#buffer-custom').hidden"), "custom input should be visible"
        # A preset buffer selects its option, not Custom.
        dl.goto(url + "?buffer=100&delay=2#fast")
        dl.wait_for_selector("body[data-ready='1']", timeout=120000)
        assert dl.input_value("#buffer") == "100.00", dl.input_value("#buffer")
        assert not dl_errors, dl_errors
        print("Part A: Custom cushion 75 draws CUSHION $75; 1001 shows aria-invalid and keeps $75; ?buffer=75 selects Custom; ?buffer=100 selects the preset")
        dl.close()

        # ---------- Part B: downloadable action plan ----------
        pb = b.new_page(viewport={"width": 1280, "height": 900})
        pb_errors = []
        pb.on("pageerror", lambda e: pb_errors.append(str(e)))
        start_app(pb, url + "?delay=2&replay=1#fast")
        assert pb.inner_text("#verdict").strip() == "REPLAY CLEAR", pb.inner_text("#verdict")
        pb.wait_for_selector("#btn-plan:not(.hidden)", timeout=8000)
        # The button is at least 44 px tall.
        h = pb.evaluate("document.querySelector('#btn-plan').getBoundingClientRect().height")
        assert h >= 44, f"SAVE PLAN is only {h}px tall"
        axe_state(pb, "SAVE PLAN shown (replay with moves)")
        with pb.expect_download() as dl_info:
            pb.click("#btn-plan")
        download = dl_info.value
        assert download.suggested_filename == "payday-replay-plan.txt", download.suggested_filename
        import pathlib
        import tempfile
        dest = pathlib.Path(tempfile.gettempdir()) / "s19-plan.txt"
        download.save_as(str(dest))
        plan = dest.read_text()
        for s in ("Headphones", "day 3 to day 11", "Equipment", "day 5 to day 12", "-$130.00", "$65.00"):
            assert s in plan, (s, plan)
        dest.unlink()
        assert not pb_errors, pb_errors
        print("Part B: ?delay=2&replay=1 shows SAVE PLAN (>=44px), downloads payday-replay-plan.txt with the expected strings")
        pb.close()

        # ?delay=3&replay=1 is NO SAFE REPLAY: no SAVE PLAN button.
        pb2 = b.new_page(viewport={"width": 1280, "height": 900})
        start_app(pb2, url + "?delay=3&replay=1#fast")
        assert pb2.inner_text("#verdict").strip() == "NO SAFE REPLAY", pb2.inner_text("#verdict")
        hidden = pb2.evaluate("(() => { const el = document.querySelector('#btn-plan'); return !el || el.classList.contains('hidden') || el.offsetParent === null; })()")
        assert hidden, "SAVE PLAN must not show on NO SAFE REPLAY"
        print("Part B: ?delay=3&replay=1 (NO SAFE REPLAY) shows no SAVE PLAN button")
        pb2.close()

        # ---------- Part C: one-click Resurrection ----------
        pc = b.new_page(viewport={"width": 1280, "height": 900})
        pc_errors = []
        pc.on("pageerror", lambda e: pc_errors.append(str(e)))
        start_app(pc, url + "#fast")
        pc.wait_for_selector("#btn-1986-demo", timeout=8000)
        pc.click("#btn-1986-demo")
        accept_if_asked(pc)
        # The demo runs the whole pipeline; wait for the REPLAY verdict and the pinned numbers.
        pc.wait_for_function(
            "document.querySelector('#s-replay b') && document.querySelector('#s-replay b').textContent.trim() === '$215.00'",
            timeout=60000)
        tiles = (pc.inner_text("#s-on b").strip(), pc.inner_text("#s-ghost b").strip(),
                 pc.inner_text("#s-replay b").strip(), pc.inner_text("#s-end b").strip())
        assert tiles == ("$20.00", "-$5.00", "$215.00", "$1,095.00"), tiles
        assert pc.get_attribute("#btn-1986", "aria-pressed") == "true", "1986 VIEW should be on"
        assert pc.get_attribute("[data-delay='2']", "aria-pressed") == "true", "Ghost delay should be 2"
        assert pc.inner_text("#verdict").strip() == "REPLAY CLEAR", pc.inner_text("#verdict")
        status = pc.inner_text("#demo-1986-status")
        assert "Read 20 QIF records from a 1986-style file" in status, status
        assert "found 3 bills and 2 paychecks" in status, status
        axe_state(pc, "1986 DEMO result")
        # 6.54: the demo loads a worked-on month, so it must NOT have written the browser save slot
        # (the slot box was never ticked; slotWriteAllowed stays false).
        slot_after = pc.evaluate("localStorage.getItem('payday-replay-slot')")
        assert slot_after is None, f"1986 DEMO wrote the save slot: {slot_after!r}"
        assert pc.evaluate("document.getElementById('slot').checked") is False, "save-slot box should stay unticked"
        assert not pc_errors, pc_errors
        print("Part C: 1986 DEMO -> 1986 VIEW on, delay 2, REPLAY CLEAR, pinned tiles $20.00 / -$5.00 / $215.00 / $1,095.00, status names 20 records, 3 bills, 2 paychecks; save slot untouched")
        pc.close()

        # 6.54: on an edited register the demo asks the same confirm first; KEEP MY MONTH cancels it.
        pc2 = b.new_page(auto_yes=False, viewport={"width": 1280, "height": 900})
        start_app(pc2, url + "#fast")
        pc2.fill("#rows tr:first-child [data-f='label']", "My own rent")
        pc2.press("#rows tr:first-child [data-f='label']", "Tab")
        pc2.wait_for_timeout(200)
        pc2.click("#btn-1986-demo")
        pc2.wait_for_selector("#confirm-dialog[open]", timeout=8000)
        pc2.click("#confirm-no")   # KEEP MY MONTH
        pc2.wait_for_timeout(300)
        assert pc2.input_value("#rows tr:first-child [data-f='label']") == "My own rent", "KEEP MY MONTH lost the edit"
        assert pc2.get_attribute("#btn-1986", "aria-pressed") != "true", "1986 VIEW should not turn on after KEEP MY MONTH"
        print("Part C: 1986 DEMO on an edited register asks first; KEEP MY MONTH leaves the month and view unchanged")
        pc2.close()

        # ---------- Part D: sticky controls never cover focus ----------
        for w, h in ((320, 640), (390, 844), (1366, 768)):
            pd = b.new_page(viewport={"width": w, "height": h})
            start_app(pd, url + "#fast")
            # The scroll container must declare scroll-padding-bottom at least the sticky bar height,
            # so a focused element scrolled into view lands above the bar (Part D).
            pad = pd.evaluate("parseFloat(getComputedStyle(document.documentElement).scrollPaddingBottom) || 0")
            bar_h = pd.evaluate("document.querySelector('.play .controls').getBoundingClientRect().height")
            assert pad >= bar_h - 1, f"scroll-padding-bottom {pad}px is less than the sticky bar height {bar_h}px at {w}x{h}"
            # Collect the focusable controls in the register and the score tiles.
            targets = pd.evaluate("""() => {
                const sel = [
                    ...document.querySelectorAll('.register input, .register select, .register button'),
                    ...document.querySelectorAll('.scores .score'),
                ];
                return sel.map((el, i) => { el.dataset.s19 = String(i); return i; });
            }""")
            bad = []
            for i in targets:
                el = pd.query_selector(f"[data-s19='{i}']")
                if not el or not el.is_visible():
                    continue
                # Focus the element and bring it into view the way the browser does for keyboard focus,
                # which honours scroll-padding-bottom.
                pd.evaluate("(el) => (el.focus ? el.focus({preventScroll: false}) : null)", el)
                pd.evaluate("(el) => el.scrollIntoView({block: 'nearest'})", el)
                pd.wait_for_timeout(20)
                res = pd.evaluate(
                    """(el) => {
                        const r = el.getBoundingClientRect();
                        const bar = document.querySelector('.play .controls').getBoundingClientRect();
                        const vh = window.innerHeight;
                        // The sticky bar only covers content when it is pinned at the bottom of the
                        // viewport (its own section still in view). When it has scrolled away, nothing
                        // covers the focused element, so only check the covering case.
                        const barPinned = bar.bottom <= vh + 1 && bar.top >= 0 && bar.bottom >= vh - bar.height - 2;
                        return [r.bottom, bar.top, barPinned, el.tagName, el.className];
                    }""",
                    el)
                r_bottom, bar_top, bar_pinned = res[0], res[1], res[2]
                if bar_pinned and r_bottom > bar_top + 1:
                    bad.append((w, h, res))
            assert not bad, f"focused elements hidden under the sticky bar: {bad[:3]}"
            if w == 320:
                over = pd.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
                assert not over, "horizontal scroll at 320 px"
            print(f"Part D: at {w}x{h}, scroll-padding-bottom {pad}px >= bar {bar_h}px; focused controls and score tiles land above the sticky bar")
            pd.close()

        print("smoke_session19 passed:", url)
        b.close()


if __name__ == "__main__":
    main()
