"""Real browser smoke test: loads the site, boots Python, checks the sample numbers and Replay.

Usage: python scripts/smoke_test.py [URL]   (default serves docs/ on a local port)
"""
import functools
import json
import os
import http.server
import pathlib
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]


def serve():
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT / "docs"))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_port}/"


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else serve()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)

        # --- standard 1440×900 checks ---
        page = b.new_page(viewport={"width": 1600, "height": 1000})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "#fast")
        page.click("#start", timeout=120000)
        page.wait_for_selector("body[data-ready='1']")
        text = lambda sel: page.inner_text(sel).strip()
        got = (text("#s-on b"), text("#s-ghost b"), text("#s-end b"))
        assert got == ("-$85.00", "-$130.00", "$470.00"), got
        page.click("#btn-replay")
        assert text("#verdict") == "REPLAY CLEAR", text("#verdict")
        assert text("#s-replay b") == "$65.00"
        moves = text("#moves")
        assert "Headphones: Day 03 to Day 11" in moves and "Equipment: Day 05 to Day 12" in moves, moves
        assert "4 permitted schedules checked. 1 feasible." in text("#proof"), text("#proof")
        assert "2 authorized changes." in text("#proof"), text("#proof")
        assert "Same ending balance." in text("#proof"), text("#proof")
        page.click("#btn-rewind")
        assert text("#verdict") == "SHORTFALL AHEAD", text("#verdict")
        page.click("[data-delay='0']")
        assert text("#s-ghost b") == "--"
        assert not errors, errors
        print("smoke test passed:", url, "python", page.evaluate("window.__paydayPython"))

        # --- save-file round-trip (req 5.2) ---
        # Build a save file with deliberately wrong stored replay numbers.
        sample = json.loads((ROOT / "docs" / "sample.json").read_text())
        save_file = {
            "format": "payday-replay-save",
            "version": 1,
            "saved": "2026-01-01T00:00:00.000Z",
            "scenario": sample,
            "replay": {"verdict": "WRONG", "moves": [], "worst": 999999999},
        }
        with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as f:
            json.dump(save_file, f)
            save_path = f.name
        try:
            page.set_input_files("#file-in", save_path)
            # Wait for the ghost score itself rather than a flag that is already set
            page.wait_for_function("document.querySelector('#s-ghost b').textContent.trim() === '-$130.00'")
            # The engine must re-run from the scenario; we expect the real sample numbers.
            got2 = (text("#s-on b"), text("#s-ghost b"), text("#s-end b"))
            assert got2 == ("-$85.00", "-$130.00", "$470.00"), f"save-file load gave wrong scores: {got2}"
        finally:
            os.unlink(save_path)

        print("save-file round-trip passed")

        # --- XSS prevention: label with HTML special chars must not execute (bugfix A1-A3) ---
        xss_payload = "<img src=x onerror=window.__pwned=1>"
        # Reload sample to get a clean state before XSS test
        page.click("#btn-sample")
        page.wait_for_selector("body[data-ready='1']")
        desc_input = page.locator('#rows tr:first-child input[data-f="label"]')
        desc_input.click()
        desc_input.click(click_count=3)
        desc_input.fill(xss_payload)
        desc_input.dispatch_event("change")
        page.wait_for_timeout(400)
        pwned = page.evaluate("window.__pwned")
        assert pwned is None, f"XSS executed: window.__pwned = {pwned!r}"
        val = desc_input.input_value()
        assert "<" in val, f"special chars not preserved in input value: {val!r}"
        print("XSS prevention passed")

        # --- Corrupt upload guard: {} must not replace the register (bugfix B1) ---
        # Reload sample so we have a known clean register
        page.click("#btn-sample")
        page.wait_for_selector("body[data-ready='1']")
        row_count_before = page.locator("#rows tr").count()
        with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as tf:
            tf.write("{}")
            corrupt_path = tf.name
        try:
            page.set_input_files("#file-in", corrupt_path)
            page.wait_for_timeout(600)
            errors_visible = page.locator("#errors").is_visible()
            assert errors_visible, "Error panel not shown after corrupt upload"
            row_count_after = page.locator("#rows tr").count()
            assert row_count_after == row_count_before, (
                f"Register rows changed after corrupt upload: {row_count_before} -> {row_count_after}"
            )
        finally:
            os.unlink(corrupt_path)
        print("Corrupt upload rejection passed")

        # --- Imports must load the scenario the engine validated, not a nested look-alike ---
        def upload_json(obj):
            with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as tf2:
                json.dump(obj, tf2)
                path = tf2.name
            try:
                page.set_input_files("#file-in", path)
                page.wait_for_timeout(700)
            finally:
                os.unlink(path)

        page.click("#btn-sample")
        page.wait_for_selector("body[data-ready='1']")
        sample_rows = page.locator("#rows tr").count()
        sample_start = page.input_value("#start-bal")
        nested = dict(sample, start_balance="900.00")
        nested["scenario"] = {"name": "oops", "transactions": []}
        upload_json(nested)
        assert page.locator("#rows tr").count() == sample_rows, "nested 'scenario' key replaced the register"
        assert page.input_value("#start-bal") == "900.00", page.input_value("#start-bal")
        for bad_version in (True, 1.0, [1], {"v": 1}):
            page.click("#btn-sample")
            page.wait_for_selector("body[data-ready='1']")
            upload_json({"format": "payday-replay-save", "version": bad_version,
                         "scenario": dict(sample, start_balance="900.00")})
            assert page.locator("#errors").is_visible(), f"version {bad_version!r} was accepted"
            assert page.input_value("#start-bal") == sample_start, f"version {bad_version!r} changed the register"
            assert page.locator("#rows tr").count() == sample_rows
        # The browser save slot goes through the same check.
        slot_page = b.new_page(viewport={"width": 1280, "height": 900})
        slot_page.goto(url + "#fast")
        slot_page.evaluate("(v) => localStorage.setItem('payday-replay-slot', v)",
                           json.dumps(nested))
        slot_page.reload()
        slot_page.click("#start", timeout=120000)
        slot_page.wait_for_selector("body[data-ready='1']")
        assert slot_page.locator("#rows tr").count() == sample_rows, "slot loaded a nested scenario"
        assert slot_page.input_value("#start-bal") == "900.00"
        slot_page.close()
        print("Import unwrapping, malformed versions and save slot passed")

        # --- Sound: the toggle exists, the audio module loads, sound is on after the first click ---
        ap = b.new_page(viewport={"width": 1280, "height": 900})
        audio_errors = []
        ap.on("pageerror", lambda e: audio_errors.append(str(e)))
        ap.on("console", lambda m: audio_errors.append(m.text) if m.type == "error" and "audio" in m.text.lower() else None)
        ap.goto(url + "#fast")
        ap.wait_for_selector("#btn-sound")
        assert ap.get_attribute("#btn-sound", "aria-pressed") == "true", "sound should default to ON"
        assert ap.inner_text("#btn-sound").strip() == "SOUND ON"
        assert ap.evaluate("document.querySelector('#btn-sound').tagName") == "BUTTON"
        ap.click("#start", timeout=120000)
        ap.wait_for_selector("body[data-ready='1']")
        info = ap.evaluate("({u: __payday.audio.stats.unlocked, t: __payday.audio.stats.tones, m: __payday.audio.stats.musicLoops, s: __payday.audio.supported()})")
        assert info["s"], "Web Audio missing in the test browser"
        assert info["u"], "AudioContext was not created on the first click"
        assert info["t"] > 0, f"no tones were scheduled after PRESS START: {info}"
        assert info["m"] >= 1, f"background tune did not start: {info}"
        ap.click("#btn-replay")
        t_after = ap.evaluate("__payday.audio.stats.tones")
        assert t_after > info["t"], "REPLAY made no sound"
        # keyboard-accessible toggle, remembered across reloads, silent while off
        ap.focus("#btn-sound")
        ap.keyboard.press("Enter")
        assert ap.get_attribute("#btn-sound", "aria-pressed") == "false"
        assert ap.evaluate("localStorage.getItem('payday-replay-sound')") == "off"
        quiet_before = ap.evaluate("__payday.audio.stats.tones")
        ap.click("#btn-rewind")
        assert ap.evaluate("__payday.audio.stats.tones") == quiet_before, "sound played while OFF"
        ap.reload()
        ap.wait_for_selector("#btn-sound")
        assert ap.get_attribute("#btn-sound", "aria-pressed") == "false", "choice was not remembered"
        assert ap.inner_text("#btn-sound").strip() == "SOUND OFF"
        assert not audio_errors, audio_errors
        # Page still works when Web Audio is missing.
        na = b.new_page(viewport={"width": 1280, "height": 900})
        na_errors = []
        na.on("pageerror", lambda e: na_errors.append(str(e)))
        na.add_init_script("delete window.AudioContext; delete window.webkitAudioContext;")
        na.goto(url + "#fast")
        na.click("#start", timeout=120000)
        na.wait_for_selector("body[data-ready='1']")
        na.click("#btn-replay"); na.click("#btn-rewind")
        assert na.is_disabled("#btn-sound"), "toggle should be disabled without Web Audio"
        assert not na_errors, na_errors
        ap.close(); na.close()
        print("Sound toggle, default on, remembered, silent when off, no audio errors, works without Web Audio")

        # --- Mobile 390×844: no horizontal scroll ---
        mobile = b.new_page(viewport={"width": 390, "height": 844})
        mobile.goto(url + "#fast")
        mobile.click("#start", timeout=120000)
        mobile.wait_for_selector("body[data-ready='1']")
        scroll_w = mobile.evaluate("document.documentElement.scrollWidth")
        assert scroll_w <= 390, f"Horizontal scroll at 390px: scrollWidth={scroll_w}"
        print(f"Mobile 390×844: no horizontal scroll (scrollWidth={scroll_w})")
        mobile.close()

        # --- Keyboard-only path ---
        kbpage = b.new_page(viewport={"width": 1440, "height": 900})
        kbpage.goto(url + "#fast")
        # Wait for START to be visible (boot sequence completes)
        kbpage.wait_for_function("!document.getElementById('start').classList.contains('hidden')", timeout=120000)
        # START already has focus when the boot screen finishes; press Enter
        assert kbpage.evaluate("document.activeElement.id") == "start", "START should have focus"
        kbpage.keyboard.press("Enter")
        # Wait for app to be ready after boot
        kbpage.wait_for_function("document.body.dataset.ready === '1'", timeout=120000)
        # The skip link has focus first; Enter jumps to Ghost Mode, then Tab to the +2 button
        assert kbpage.evaluate("document.activeElement.id") == "skip", "Skip link should have focus after START"
        kbpage.keyboard.press("Enter")
        tabs = 0
        focused_delay = None
        for _ in range(30):
            focused_delay = kbpage.evaluate("document.activeElement && document.activeElement.dataset.delay")
            if focused_delay == "2":
                break
            kbpage.keyboard.press("Tab"); tabs += 1
            kbpage.wait_for_timeout(30)
        assert tabs <= 12, f"Keyboard path: {tabs} Tab presses from the skip link to +2 is too many"
        print(f"Keyboard path: skip link, then {tabs} Tab presses to the +2 button")
        assert focused_delay == "2", "Keyboard path: could not Tab to the +2 Ghost button"
        kbpage.keyboard.press("Enter")
        kbpage.wait_for_timeout(200)
        # Tab to REPLAY
        for _ in range(20):
            focused_id = kbpage.evaluate("document.activeElement && document.activeElement.id")
            if focused_id == "btn-replay":
                break
            kbpage.keyboard.press("Tab")
            kbpage.wait_for_timeout(30)
        assert focused_id == "btn-replay", "Keyboard path: could not Tab to REPLAY"
        kbpage.keyboard.press("Enter")
        kbpage.wait_for_function("document.querySelector('#s-replay b').textContent.trim() === '$65.00'", timeout=10000)
        replay_worst = kbpage.inner_text("#s-replay b").strip()
        assert replay_worst == "$65.00", f"Keyboard path: expected $65.00, got {replay_worst!r}"
        print(f"Keyboard path passed: replay worst = {replay_worst}")
        kbpage.close()


        # --- Layout after Replay at common laptop widths: score cards stay inside the Timeline panel ---
        for width in (1280, 1366, 1440, 1600):
            lp = b.new_page(viewport={"width": width, "height": 900})
            lp.goto(url + "#fast")
            lp.click("#start", timeout=120000)
            lp.wait_for_selector("body[data-ready='1']")
            for step in ("replay", "no-safe"):
                if step == "no-safe":
                    lp.click("#btn-rewind"); lp.click("[data-delay='3']")
                lp.click("#btn-replay")
                lp.wait_for_function("document.querySelector('#s-replay b').textContent.trim() !== '--'", timeout=10000)
                bad = lp.evaluate("""() => {
                    const panel = document.querySelector('section.play').getBoundingClientRect();
                    const out = [];
                    document.querySelectorAll('.score').forEach(c => { const r = c.getBoundingClientRect();
                        if (r.right > panel.right + 0.5 || r.left < panel.left - 0.5) out.push(c.id); });
                    if (document.documentElement.scrollWidth > window.innerWidth) out.push('page-scroll');
                    return out; }""")
                assert not bad, f"At {width}px after {step}: overflow in {bad}"
            lp.close()
        print("Score cards stay inside the Timeline panel at 1280, 1366, 1440 and 1600 px, after Replay and after NO SAFE REPLAY")

        # --- Smaller interface promises ---
        sp = b.new_page(viewport={"width": 1366, "height": 800})
        sp.goto(url + "#fast"); sp.click("#start", timeout=120000); sp.wait_for_selector("body[data-ready='1']")
        note_px = sp.evaluate("parseFloat(getComputedStyle(document.querySelector('.assumption-note')).fontSize)")
        assert note_px >= 20, f"Assumptions note is {note_px}px, expected at least 20"
        # Changing a row's Type from the keyboard keeps focus on that row's Type menu
        sp.focus("tr[data-id='food1'] [data-f='kind']")
        sp.keyboard.press("ArrowDown")  # Fixed -> Flexible
        sp.wait_for_timeout(300)
        focused = sp.evaluate("document.activeElement.dataset.f || document.activeElement.className")
        assert focused == "kind", f"Focus left the Type menu after a change (now on {focused!r})"
        # A flexible row with no alternative day explains itself instead of showing a blank chart
        empty = sp.inner_text("#chart").strip()
        assert "flexible" in empty.lower(), f"Chart shows {empty!r} instead of a reason"
        # NEW opens a starter month that is not in the red
        sp.click("#btn-new"); sp.wait_for_timeout(500)
        low = sp.inner_text("#s-on b").strip()
        assert not low.startswith("-"), f"NEW opened a month in the red ({low})"
        # Singular wording: one authorized change lifts
        sp.click("#btn-sample"); sp.wait_for_timeout(300)
        sp.click("[data-delay='0']"); sp.click("#btn-replay"); sp.wait_for_timeout(500)
        msg = sp.inner_text("#message")
        assert "1 authorized changes" not in msg and "1 authorized change lift " not in msg, msg
        print(f"Interface checks passed: note {note_px}px, focus kept on Type menu, chart reason, NEW starts at {low}")
        sp.close()

        # --- axe-core accessibility check (if loadable from CDN) ---
        axe_page = b.new_page(viewport={"width": 1440, "height": 900})
        axe_page.goto(url + "#fast")
        axe_page.click("#start", timeout=120000)
        axe_page.wait_for_selector("body[data-ready='1']")
        # Try to inject axe-core from a CDN
        axe_loaded = False
        try:
            axe_page.add_script_tag(url="https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.9.1/axe.min.js")
            axe_page.wait_for_function("typeof window.axe !== 'undefined'", timeout=15000)
            axe_loaded = True
        except Exception as e:
            print(f"axe-core not loaded (CDN unreachable?): {e}")

        if axe_loaded:
            results = axe_page.evaluate("""
                async () => {
                    const r = await axe.run(document, {runOnly: ['wcag2a', 'wcag2aa']});
                    return {
                        violations: r.violations.map(v => ({id: v.id, impact: v.impact, description: v.description, nodes: v.nodes.length}))
                    };
                }
            """)
            serious = [v for v in results["violations"] if v["impact"] in ("serious", "critical")]
            if serious:
                for v in serious:
                    print(f"axe {v['impact']}: {v['id']} — {v['description']} ({v['nodes']} nodes)")
                raise AssertionError(f"axe-core found {len(serious)} serious/critical violation(s)")
            print(f"axe-core passed (0 serious/critical violations, {len(results['violations'])} total violations)")
        else:
            print("axe-core check skipped (CDN not reachable)")

        axe_page.close()
        b.close()


if __name__ == "__main__":
    main()
