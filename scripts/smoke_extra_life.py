"""Browser smoke test for Extra Life and Haunt All (session 15, lane 2).

Imports its server and helpers from scripts/smoke_test.py and copies its style, including the
CHROME environment variable. scripts/smoke_test.py still passes unchanged.

Usage: python3 scripts/smoke_extra_life.py [URL]   (default serves docs/ on a local port)

Requirements covered: 1.1, 1.5, 1.6, 1.7, 1.9 (Extra Life) and 2.1, 2.3 (Haunt All).
"""
import os
import sys

from playwright.sync_api import sync_playwright

from smoke_test import accept_if_asked, axe_state, ensure_axe, pick_sample, serve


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

        text = lambda pg, sel: pg.inner_text(sel).strip()

        def ready(pg, deep_linked):
            # A deep link auto-advances the boot screen (no PRESS START). A plain #fast page
            # keeps the PRESS START button, so click it. Either way, wait for the app to be ready.
            if not deep_linked:
                pg.click("#start", timeout=120000)
            pg.wait_for_selector("body[data-ready='1']", timeout=120000)

        # ----- (a) demo at +3 after REPLAY: EXTRA LIFE shows; press it; TRY IT clears -----
        page = b.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "?delay=3&replay=1#fast")
        ready(page, deep_linked=True)
        page.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=15000)
        page.wait_for_selector("#el-btn", timeout=10000)
        assert page.locator("#el-btn").is_visible(), "EXTRA LIFE button should show on a NO SAFE REPLAY result"
        page.click("#el-btn")
        page.wait_for_function("document.querySelector('#el-out').textContent.includes('Groceries')", timeout=10000)
        sentence = text(page, "#el-out")
        assert "Groceries" in sentence, sentence
        assert "day 9 to day 12" in sentence, sentence
        assert "3 days later" in sentence, sentence
        assert "$15.00" in sentence, sentence
        # focus stays on the button that was pressed
        assert page.evaluate("document.activeElement.id") == "el-btn", page.evaluate("document.activeElement.id")
        assert page.locator("#el-try").is_visible(), "TRY IT should be offered"
        page.click("#el-try")
        page.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        assert text(page, "#verdict") == "REPLAY CLEAR", text(page, "#verdict")
        assert text(page, "#s-replay b") == "$15.00", text(page, "#s-replay b")
        # The Groceries row (original day 9) now shows Type Flexible and Move to 12.
        groceries = page.evaluate(
            "() => { const tr = document.querySelector('#rows tr[data-id=\"food2\"]');"
            " return { day: tr.querySelector('[data-f=day]').value,"
            " kind: tr.querySelector('[data-f=kind]').value,"
            " alt: tr.querySelector('[data-f=alt_day]').value }; }")
        assert groceries["day"] == "9", groceries
        assert groceries["kind"] == "flexible", groceries
        assert groceries["alt"] == "12", groceries
        assert not errors, errors
        print("(a) demo +3 Replay: EXTRA LIFE shown; sentence names Groceries day 9 to day 12, 3 days later, $15.00; TRY IT -> REPLAY CLEAR, REPLAY LOW $15.00, row Flexible / Move to 12")
        page.close()

        # ----- (b) demo at +2 after REPLAY: no EXTRA LIFE button -----
        pb = b.new_page(viewport={"width": 1440, "height": 900})
        pb.goto(url + "?delay=2&replay=1#fast")
        ready(pb, deep_linked=True)
        pb.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=15000)
        pb.wait_for_timeout(300)
        assert pb.locator("#el-btn").count() == 0, "no EXTRA LIFE button on a REPLAY CLEAR result"
        print("(b) demo +2 Replay: REPLAY CLEAR, no EXTRA LIFE button")
        pb.close()

        # ----- (c) demo at +3 with no replay pressed: no EXTRA LIFE button -----
        pc = b.new_page(viewport={"width": 1440, "height": 900})
        pc.goto(url + "?delay=3#fast")
        ready(pc, deep_linked=True)
        pc.wait_for_timeout(400)
        assert pc.locator("#el-btn").count() == 0, "no EXTRA LIFE button before REPLAY is pressed"
        print("(c) demo +3 without Replay: no EXTRA LIFE button")
        pc.close()

        # ----- (d) after (a)'s sentence appears, REWIND removes it -----
        pd = b.new_page(viewport={"width": 1440, "height": 900})
        pd.goto(url + "?delay=3&replay=1#fast")
        ready(pd, deep_linked=True)
        pd.wait_for_selector("#el-btn", timeout=10000)
        pd.click("#el-btn")
        pd.wait_for_function("document.querySelector('#el-out').textContent.includes('Groceries')", timeout=10000)
        pd.click("#btn-rewind")
        pd.wait_for_timeout(400)
        gone = pd.evaluate("() => { const b = document.getElementById('extra-life'); return !b || b.classList.contains('hidden') || b.innerHTML.trim() === ''; }")
        assert gone, "REWIND should remove the Extra Life sentence"
        print("(d) REWIND removes the Extra Life sentence")
        pd.close()

        # ----- (e) start date carries calendar dates into the sentence -----
        pe = b.new_page(viewport={"width": 1440, "height": 900})
        pe.goto(url + "?delay=3&replay=1&start=2026-12-04#fast")
        ready(pe, deep_linked=True)
        pe.wait_for_selector("#el-btn", timeout=10000)
        pe.click("#el-btn")
        pe.wait_for_function("document.querySelector('#el-out').textContent.includes('Groceries')", timeout=10000)
        se = text(pe, "#el-out")
        assert "day 9 (Dec 12)" in se, se
        print("(e) start date 2026-12-04: sentence shows 'day 9 (Dec 12)'")
        pe.close()

        # ----- (f) axe with the sentence on screen: 0 violations, same rule set as smoke_test.py -----
        pf = b.new_page(viewport={"width": 1440, "height": 900})
        pf.goto(url + "?delay=3&replay=1#fast")
        ready(pf, deep_linked=True)
        pf.wait_for_selector("#el-btn", timeout=10000)
        pf.click("#el-btn")
        pf.wait_for_function("document.querySelector('#el-out').textContent.includes('Groceries')", timeout=10000)
        res = axe_state(pf, "extra life sentence on screen")
        assert not res, f"axe violations with the Extra Life sentence on screen: {res}"
        pf.close()

        # ----- (g) phone widths: no horizontal scroll, TRY IT at least 44 px tall -----
        for w, h in ((320, 640), (390, 844)):
            pg2 = b.new_page(viewport={"width": w, "height": h})
            pg2.goto(url + "?delay=3&replay=1#fast")
            ready(pg2, deep_linked=True)
            pg2.wait_for_selector("#el-btn", timeout=10000)
            pg2.click("#el-btn")
            pg2.wait_for_function("document.querySelector('#el-out').textContent.includes('Groceries')", timeout=10000)
            scroll_w = pg2.evaluate("document.documentElement.scrollWidth")
            assert scroll_w <= w, f"horizontal scroll at {w}px with the Extra Life block: scrollWidth={scroll_w}"
            box = pg2.evaluate("() => { const r = document.getElementById('el-try').getBoundingClientRect(); return r.height; }")
            assert box >= 44, f"TRY IT is {box}px tall at {w}px, under 44"
            pg2.close()
        print("(g) 320x640 and 390x844: no horizontal scroll, TRY IT at least 44 px tall")

        # ----- Haunt All (B): the sample shows no button; hourly-worker 1,296; multiple-paychecks 36 -----
        hs = b.new_page(viewport={"width": 1440, "height": 900})
        hs.goto(url + "#fast")
        ready(hs, deep_linked=False)
        hs.wait_for_timeout(400)
        assert hs.locator("#ha-btn").count() == 0, "the sample month (one paycheck) shows no HAUNT ALL button"
        print("Haunt All: sample month shows no HAUNT ALL button")
        hs.close()

        hw = b.new_page(viewport={"width": 1440, "height": 900})
        hw.goto(url + "?sample=hourly-worker#fast")
        ready(hw, deep_linked=True)
        hw.wait_for_selector("#ha-btn", timeout=15000)
        assert hw.locator("#ha-btn").is_visible(), "hourly-worker (four paychecks) should show HAUNT ALL"
        hw.click("#ha-btn")
        hw.wait_for_function("document.querySelector('#ha-out').textContent.includes('late-payday combinations')", timeout=20000)
        hwt = text(hw, "#ha-out")
        assert "1,296 late-payday combinations" in hwt, hwt
        res = axe_state(hw, "haunt all sentence on screen")
        assert not res, f"axe violations with the Haunt All sentence on screen: {res}"
        print("Haunt All: hourly-worker shows '1,296 late-payday combinations', axe 0")
        hw.close()

        hm = b.new_page(viewport={"width": 1440, "height": 900})
        hm.goto(url + "?sample=multiple-paychecks#fast")
        ready(hm, deep_linked=True)
        hm.wait_for_selector("#ha-btn", timeout=15000)
        hm.click("#ha-btn")
        hm.wait_for_function("document.querySelector('#ha-out').textContent.includes('late-payday combinations')", timeout=20000)
        hmt = text(hm, "#ha-out")
        assert "36 late-payday combinations" in hmt, hmt
        print("Haunt All: multiple-paychecks shows '36 late-payday combinations'")
        hm.close()

        b.close()
    print("smoke_extra_life passed:", url)


if __name__ == "__main__":
    main()
