"""Browser smoke test for the headline and transport add-ons (spec .kiro/specs/transport).

Part A checks the answer-first headline; part B checks the transport bar. It reuses the
helpers from scripts/smoke_test.py (serve, pick_sample, accept_if_asked, ensure_axe,
axe_state) and copies its style, including honouring the CHROME environment variable.

Usage: python scripts/smoke_transport.py [URL]   (default serves docs/ on a local port)
"""
import os
import sys

from playwright.sync_api import sync_playwright

from smoke_test import serve, pick_sample, accept_if_asked, axe_state  # noqa: F401

# phone-and-up widths the headline and transport must not break (criteria 1.7 and 2.8).
WIDTHS = [320, 360, 375, 390, 768, 1024, 1366, 1440]


def boot(pg, url, query=""):
    """Press START (or auto-advance on a deep link) and wait until the app is ready."""
    pg.goto(url + query + "#fast")
    if query:
        pg.wait_for_selector("body[data-ready='1']", timeout=120000)
    else:
        pg.click("#start", timeout=120000)
        pg.wait_for_selector("body[data-ready='1']")


def text(pg, sel):
    return pg.inner_text(sel).strip()


def part_a(b, url):
    print("=== part A: headline ===")

    # After PRESS START on the sample month: the card shows the verdict and the lowest-point line.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    boot(pg, url)
    pg.wait_for_selector("#headline:not(.hidden)", timeout=10000)
    assert text(pg, "#headline .headline-verdict") == "SHORTFALL AHEAD", text(pg, "#headline")
    assert text(pg, "#headline .headline-sentence") == "Lowest point: -$130.00 on day 9, if payday is 2 days late.", text(pg, "#headline")
    print("headline after START:", text(pg, "#headline .headline-sentence"))

    # OFF in Ghost Mode (delay 0): the lower low is the on-time -$85.00 on day 7, no late suffix.
    pg.click("[data-delay='0']")
    pg.wait_for_function("document.querySelector('#headline .headline-sentence').textContent.trim() === 'Lowest point: -$85.00 on day 7.'", timeout=10000)
    print("headline delay 0:", text(pg, "#headline .headline-sentence"))

    # The amount carries the same colour class the tile gives it.
    cls = pg.evaluate("document.querySelector('#headline .headline-amount').className")
    assert "neg" in cls, cls
    assert not errors, errors
    pg.close()

    # ?delay=2&replay=1 : REPLAY CLEAR with the change and the count.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    boot(pg, url, "?delay=2&replay=1")
    pg.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
    pg.wait_for_selector("#headline:not(.hidden)")
    assert text(pg, "#headline .headline-verdict") == "REPLAY CLEAR", text(pg, "#headline")
    s = text(pg, "#headline .headline-sentence")
    assert s == "-$130.00 → $65.00 with 2 changes you allowed", s
    print("headline replay clear:", s)
    pg.close()

    # ?delay=3&replay=1 : NO SAFE REPLAY with the closest option.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    boot(pg, url, "?delay=3&replay=1")
    pg.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
    pg.wait_for_selector("#headline:not(.hidden)")
    assert text(pg, "#headline .headline-verdict") == "NO SAFE REPLAY", text(pg, "#headline")
    s = text(pg, "#headline .headline-sentence")
    assert s == "-$130.00 → -$30.00 closest option, still short", s
    print("headline no safe replay:", s)
    pg.close()

    # ?delay=2&start=2026-12-04 : the sentence names the calendar date of day 9.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    boot(pg, url, "?delay=2&start=2026-12-04")
    pg.wait_for_selector("#headline:not(.hidden)")
    pg.wait_for_function("document.querySelector('#headline .headline-sentence').textContent.includes('day 9 (Dec 12)')", timeout=10000)
    print("headline with start date:", text(pg, "#headline .headline-sentence"))
    pg.close()

    # Typing abc into Starting balance hides the card; fixing it shows it again.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    boot(pg, url)
    pg.wait_for_selector("#headline:not(.hidden)")
    el = pg.locator("#start-bal")
    el.click(); el.press("Control+a"); el.fill("abc"); el.dispatch_event("change")
    pg.wait_for_function("document.getElementById('headline').classList.contains('hidden')", timeout=10000)
    el.click(); el.press("Control+a"); el.fill("540.00"); el.dispatch_event("change")
    pg.wait_for_function("!document.getElementById('headline').classList.contains('hidden')", timeout=10000)
    print("headline hides on invalid register and returns when fixed")
    pg.close()

    # Pressing Enter on the focused card brings #verdict into the viewport at two sizes.
    for w, h in ((390, 844), (1366, 768)):
        pg = b.new_page(viewport={"width": w, "height": h})
        boot(pg, url)
        pg.wait_for_selector("#headline:not(.hidden)")
        pg.focus("#headline")
        assert pg.evaluate("document.activeElement.id") == "headline", pg.evaluate("document.activeElement.id")
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(400)
        inview = pg.evaluate("""() => {
            const v = document.querySelector('#result #verdict').getBoundingClientRect();
            return v.top >= 0 && v.bottom <= window.innerHeight;
        }""")
        assert inview, f"{w}x{h}: Enter on the headline did not bring #verdict into view"
        print(f"headline Enter brings verdict into view at {w}x{h}")
        pg.close()

    # 1.7: no horizontal scroll at the eight widths; axe 0 violations.
    for w in WIDTHS:
        pg = b.new_page(viewport={"width": w, "height": 900})
        boot(pg, url)
        pg.wait_for_selector("#headline:not(.hidden)")
        sw = pg.evaluate("document.documentElement.scrollWidth")
        assert sw <= w, f"{w}px: horizontal scroll with the headline (scrollWidth={sw})"
        # REPLAY and the stress row stay in the first screen.
        pg.evaluate("window.scrollTo(0, 0)")
        r = pg.evaluate("(() => { const r = document.getElementById('btn-replay').getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; })()")
        assert r[0] >= 0 and r[1] <= r[2], f"{w}px: REPLAY not in the first screen with the headline: {r}"
        viol = axe_state(pg, f"headline {w}px")
        assert not viol, f"{w}px: axe violations with the headline: {viol}"
        pg.close()
        print(f"headline {w}px: no horizontal scroll, REPLAY in first screen, axe clean")


def part_b(b, url):
    print("=== part B: transport ===")

    pg = b.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    boot(pg, url, "?delay=2&replay=1")
    pg.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
    pg.wait_for_selector("#transport[data-state='rest']", timeout=10000)

    # Resting state: data-state rest, slider at its max (30), overlay has no visible child.
    mx = pg.evaluate("document.querySelector('#transport input[type=range]').max")
    val = pg.evaluate("document.querySelector('#transport input[type=range]').value")
    assert mx == "30" and val == "30", (mx, val)
    overlay_children = pg.evaluate("(() => { const o = document.getElementById('transport-overlay'); return o ? o.children.length : 0; })()")
    assert overlay_children == 0, f"overlay should be empty at rest, has {overlay_children} children"

    # T-1: the chart svg at rest is byte-identical before and after one full PLAY.
    before = pg.evaluate("document.querySelector('#chart svg').outerHTML")
    pg.click("#transport .tp-play")
    pg.wait_for_selector("#transport[data-state='playing']", timeout=5000)
    pg.wait_for_selector("#transport[data-state='rest']", timeout=5000)
    after = pg.evaluate("document.querySelector('#chart svg').outerHTML")
    assert before == after, "T-1: the chart svg changed across a full PLAY"
    print("T-1: chart svg byte-identical across one PLAY")

    # BACK ONE DAY 21 times -> slider 9, readout starts "Day 9:" with the two amounts; overlay shows.
    for _ in range(21):
        pg.click("#transport .tp-back")
    assert pg.evaluate("document.querySelector('#transport input[type=range]').value") == "9", pg.evaluate("document.querySelector('#transport input[type=range]').value")
    ro = text(pg, "#transport .tp-readout")
    assert ro.startswith("Day 9:"), ro
    assert "-$130.00" in ro and "$65.00" in ro, ro
    print("readout at day 9:", ro)
    # The overlay line is visible and the dimming rectangle is to its right.
    geom = pg.evaluate("""() => {
        const o = document.getElementById('transport-overlay');
        const line = o.querySelector('line'); const rect = o.querySelector('rect');
        if (!line || !rect) return null;
        return {lineX: parseFloat(line.getAttribute('x1')), rectX: parseFloat(rect.getAttribute('x'))};
    }""")
    assert geom and geom["rectX"] >= geom["lineX"] - 0.5, f"dimming rect not to the right of the line: {geom}"
    print("overlay: line visible, dimming rect to its right")

    # T-2: for every day 1..30 the readout amounts equal the daily table row cells.
    n = int(pg.evaluate("document.querySelector('#transport input[type=range]').max"))
    for d in range(1, n + 1):
        pg.evaluate("(d) => { const s = document.querySelector('#transport input[type=range]'); s.value = d; s.dispatchEvent(new Event('input', {bubbles: true})); }", d)
        row_cells = pg.evaluate("(d) => [...document.querySelectorAll('#daily-table tbody tr')][d-1].querySelectorAll('td')", d)
        row_amounts = pg.evaluate("(d) => [...[...document.querySelectorAll('#daily-table tbody tr')][d-1].querySelectorAll('td')].map(c => c.textContent.trim())", d)
        readout = text(pg, "#transport .tp-readout")
        for amt in row_amounts:
            assert amt in readout, f"day {d}: amount {amt!r} missing from readout {readout!r}"
    print(f"T-2: readout matches the daily table for all {n} days")

    # PLAY from rest: playing, label PAUSE, slider rises, back to rest within 5s.
    pg.evaluate("(d) => { const s = document.querySelector('#transport input[type=range]'); s.value = d; s.dispatchEvent(new Event('input', {bubbles: true})); }", n)
    pg.wait_for_selector("#transport[data-state='rest']")
    pg.click("#transport .tp-play")
    pg.wait_for_selector("#transport[data-state='playing']", timeout=5000)
    assert text(pg, "#transport .tp-play") == "PAUSE", text(pg, "#transport .tp-play")
    pg.wait_for_function("Number(document.querySelector('#transport input[type=range]').value) > 0", timeout=5000)
    pg.wait_for_selector("#transport[data-state='rest']", timeout=5000)
    assert text(pg, "#transport .tp-play") == "PLAY", text(pg, "#transport .tp-play")
    print("PLAY: playing -> rest within 5s, label returns to PLAY")

    # PAUSE mid-way holds the day.
    pg.click("#transport .tp-play")
    pg.wait_for_selector("#transport[data-state='playing']", timeout=5000)
    pg.wait_for_function("Number(document.querySelector('#transport input[type=range]').value) > 1", timeout=5000)
    pg.click("#transport .tp-play")
    pg.wait_for_selector("#transport[data-state='paused']", timeout=5000)
    v1 = pg.evaluate("document.querySelector('#transport input[type=range]').value")
    pg.wait_for_timeout(600)
    v2 = pg.evaluate("document.querySelector('#transport input[type=range]').value")
    assert v1 == v2, f"PAUSE did not hold the day: {v1} -> {v2}"
    print("PAUSE holds the day at", v1)
    assert not errors, errors
    pg.close()

    # Reduced motion: PLAY ends at rest at once.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    pg.emulate_media(reduced_motion="reduce")
    boot(pg, url, "?delay=2&replay=1")
    pg.wait_for_selector("#transport[data-state='rest']", timeout=10000)
    pg.click("#transport .tp-back")  # step off the last day
    pg.click("#transport .tp-start")
    assert pg.evaluate("document.querySelector('#transport input[type=range]').value") == "0", "TO START should go to day 0"
    pg.click("#transport .tp-play")
    pg.wait_for_selector("#transport[data-state='rest']", timeout=2000)
    assert pg.evaluate("document.querySelector('#transport input[type=range]').value") == "30", "reduced motion PLAY should jump to the last day"
    print("reduced motion: PLAY jumps to the last day at once")
    pg.close()

    # Changing Ghost Mode while paused returns to rest with max 30; the hourly worker sample gives max 28.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    boot(pg, url, "?delay=2&replay=1")
    pg.wait_for_selector("#transport[data-state='rest']", timeout=10000)
    pg.click("#transport .tp-back")
    pg.click("#transport .tp-play")
    pg.wait_for_selector("#transport[data-state='playing']", timeout=5000)
    pg.click("#transport .tp-play")
    pg.wait_for_selector("#transport[data-state='paused']", timeout=5000)
    pg.click("[data-delay='3']")
    pg.wait_for_selector("#transport[data-state='rest']", timeout=5000)
    assert pg.evaluate("document.querySelector('#transport input[type=range]').max") == "30", "range should be 30 after a Ghost Mode change"
    pick_sample(pg, "hourly-worker")
    accept_if_asked(pg)
    pg.wait_for_function("document.querySelector('#transport input[type=range]').max === '28'", timeout=10000)
    print("month change returns to rest; hourly worker sample has max 28")
    pg.close()

    # Keyboard only: Tab reaches each control in order; arrows move the slider; aria-valuetext == readout.
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    boot(pg, url, "?delay=2&replay=1")
    pg.wait_for_selector("#transport[data-state='rest']", timeout=10000)
    order = pg.evaluate("""() => {
        const sel = '#transport button, #transport input[type=range]';
        return [...document.querySelectorAll(sel)].map(el => el.classList[el.classList.length - 1]);
    }""")
    assert order[:5] == ["tp-start", "tp-back", "tp-play", "tp-forward", "tp-slider"], order
    pg.focus("#transport .tp-start")
    reached = []
    for _ in range(6):
        reached.append(pg.evaluate("document.activeElement.classList[document.activeElement.classList.length - 1]"))
        pg.keyboard.press("Tab")
    assert reached[:5] == ["tp-start", "tp-back", "tp-play", "tp-forward", "tp-slider"], reached
    pg.focus("#transport input[type=range]")
    pg.evaluate("(d) => { const s = document.querySelector('#transport input[type=range]'); s.value = d; s.dispatchEvent(new Event('input', {bubbles: true})); }", 10)
    pg.keyboard.press("ArrowLeft")
    v = pg.evaluate("document.querySelector('#transport input[type=range]').value")
    assert v == "9", f"ArrowLeft did not move the slider: {v}"
    vt = pg.get_attribute("#transport input[type=range]", "aria-valuetext")
    ro = text(pg, "#transport .tp-readout")
    assert vt == ro, f"aria-valuetext {vt!r} != readout {ro!r}"
    print("keyboard: controls in order, arrows move the slider, aria-valuetext mirrors the readout")
    pg.close()

    # 2.8: no horizontal scroll at three sizes; controls at least 44px on phones; axe clean.
    for w, h in ((320, 640), (390, 844), (1366, 768)):
        pg = b.new_page(viewport={"width": w, "height": h})
        boot(pg, url, "?delay=2&replay=1")
        pg.wait_for_selector("#transport[data-state='rest']", timeout=10000)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        assert sw <= w, f"{w}px: horizontal scroll with the transport (scrollWidth={sw})"
        if w in (320, 390):
            heights = pg.evaluate("""() => [...document.querySelectorAll('#transport button, #transport input[type=range]')]
                .map(el => el.getBoundingClientRect().height)""")
            assert heights and min(heights) >= 44, f"{w}px: a transport control is under 44px: {heights}"
        viol = axe_state(pg, f"transport {w}px")
        assert not viol, f"{w}px: axe violations with the transport: {viol}"
        print(f"transport {w}x{h}: no horizontal scroll, controls >= 44px on phones, axe clean")
        pg.close()


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else serve()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        part_a(b, url)
        part_b(b, url)
        b.close()
    print("smoke_transport passed:", url)


if __name__ == "__main__":
    main()
