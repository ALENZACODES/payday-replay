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


def pick_sample(pg, which="demo"):
    """SAMPLE opens a menu (build 13); pick the demo month or one of the six worked scenarios."""
    pg.click("#btn-sample")
    pg.click(f'#sample-dialog [data-sample="{which}"]')


def accept_if_asked(pg):
    """A page that has played with its month is asked before a loaded save replaces it. Say yes if the question is up."""
    pg.wait_for_timeout(500)
    pg.evaluate("() => { const d = document.getElementById('confirm-dialog'); if (d.open) document.getElementById('confirm-yes').click(); }")


# The one pinned axe-core build the whole project loads from this CDN.
AXE_CDN = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.9.1/axe.min.js"


def ensure_axe(pg):
    """Load axe-core from the pinned CDN with one retry. Raise if it cannot be loaded.

    Item 4: when the CDN is unreachable the smoke test FAILS (the caller lets the
    exception propagate), it never silently skips an accessibility check.
    """
    if pg.evaluate("typeof window.axe !== 'undefined'"):
        return
    last = None
    for _ in range(2):  # one try plus one retry
        try:
            pg.add_script_tag(url=AXE_CDN)
            pg.wait_for_function("typeof window.axe !== 'undefined'", timeout=15000)
            return
        except Exception as e:  # noqa: BLE001 — retry once, then fail loudly
            last = e
    raise RuntimeError(f"axe-core could not be loaded from {AXE_CDN}: {last}")


def axe_state(pg, name, context="document"):
    """Run axe on the page (or a context) and print 'axe <state>: N violations'.

    Counts WCAG 2 A/AA serious and critical violations, the bar the project holds.
    Fails loudly if axe is not present. Returns the violation count.
    """
    ensure_axe(pg)
    res = pg.evaluate(
        """async (ctx) => {
            const target = ctx === 'document' ? document : document.querySelector(ctx);
            const r = await axe.run(target, {runOnly: ['wcag2a', 'wcag2aa']});
            return r.violations
                .filter(v => ['serious', 'critical'].includes(v.impact))
                .map(v => ({id: v.id, impact: v.impact, nodes: v.nodes.length}));
        }""",
        context,
    )
    print(f"axe {name}: {len(res)} violations")
    if res:
        for v in res:
            print(f"    {v['impact']}: {v['id']} ({v['nodes']} nodes)")
    return res


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else serve()
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)

        # --- standard 1440×900 checks ---
        # Replacing a changed month asks first. Most checks below do not care, so their pages say yes.
        _new_page = b.new_page

        def new_page(auto_yes=True, **kw):
            pg = _new_page(**kw)
            if auto_yes:
                pg.add_locator_handler(pg.locator("#confirm-yes"), lambda: pg.click("#confirm-yes"))
            return pg
        b.new_page = new_page
        page = b.new_page(viewport={"width": 1600, "height": 1000})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url + "#fast")
        page.click("#start", timeout=120000)
        page.wait_for_selector("body[data-ready='1']")
        text = lambda sel: page.inner_text(sel).strip()
        got = (text("#s-on b"), text("#s-ghost b"), text("#s-end b"))
        assert got == ("-$85.00", "-$130.00", "$470.00"), got
        # Running balance column: read only, in posting order, red below zero, and it ends at the on time ending balance
        bal = page.evaluate("[...document.querySelectorAll('#rows tr')].map(tr => { const o = tr.querySelector('output.balance'); return [o.textContent, o.classList.contains('neg')]; })")
        assert bal[0] == ["$190.00", False], bal
        assert ["-$85.00", True] in bal and bal[-1] == ["$470.00", False], bal
        assert page.evaluate("document.querySelector('#rows output.balance').closest('td').querySelector('input') === null"), "the balance must be read only"
        # The balance column says which schedule it describes (original, then replay), worked out in Python
        assert text("#bal-head").replace("\n", " ") == "Original balance", text("#bal-head")
        assert "Original balance:" in text("#balance-note"), text("#balance-note")
        page.click("#btn-replay")
        assert text("#verdict") == "REPLAY CLEAR", text("#verdict")
        assert text("#s-replay b") == "$65.00"
        assert text("#bal-head").replace("\n", " ") == "Replay balance", text("#bal-head")
        assert "Replay balance:" in text("#balance-note") and "still short" not in text("#balance-note"), text("#balance-note")
        rbal = page.evaluate("[...document.querySelectorAll('#rows tr')].map(tr => [tr.querySelector('input').value, tr.querySelector('output.balance').textContent])")
        assert [r[1] for r in rbal] == ["$190.00", "$140.00", "$110.00", "$710.00", "$665.00", "$570.00", "$470.00"], rbal
        assert [r[0] for r in rbal][-2:] == ["3", "5"], "moved purchases sit on their proposed day, Day box keeps the original"
        moves = text("#moves")
        assert "Headphones: Day 03 to Day 11" in moves and "Equipment: Day 05 to Day 12" in moves, moves
        assert "4 permitted schedules checked. 1 feasible." in text("#proof"), text("#proof")
        assert "2 authorized changes." in text("#proof"), text("#proof")
        assert "Same ending balance." in text("#proof"), text("#proof")
        page.click("#btn-rewind")
        assert text("#verdict") == "SHORTFALL AHEAD", text("#verdict")
        assert text("#bal-head").replace("\n", " ") == "Original balance", text("#bal-head")
        page.click("[data-delay='3']")
        page.click("#btn-replay")
        assert text("#verdict") == "NO SAFE REPLAY", text("#verdict")
        # Item 6.29: name where the shortfall is instead of a bare "still short" over on-time balances.
        bn = text("#balance-note")
        assert "closest option" in bn and "goes short in the late-paycheck timeline" in bn and "-$30.00 on day 11" in bn, bn
        assert "still short" not in bn, bn
        # Build 13: equal worst options rank by fewest days below zero, so the dead end moves both purchases
        ids = page.evaluate("window.__payday.state.result.replay.moves.map(m => m.id).sort()")
        assert ids == ["gear", "phones"], ids
        # Days below zero are reported per timeline, never added across the on time and late timelines
        tls = page.evaluate("window.__payday.state.result.replay.timelines.map(t => t.shortfall_days)")
        proof_txt = text("#proof")
        assert "Replay has" not in proof_txt, proof_txt
        if tls[0] > 0:
            assert f"{tls[0]} day{'s' if tls[0] != 1 else ''} on time" in proof_txt, (tls, proof_txt)
        if len(tls) > 1 and tls[1] > 0:
            assert f"{tls[1]} day{'s' if tls[1] != 1 else ''} with the late paycheck" in proof_txt, (tls, proof_txt)
        # Daily balance table: one row per day, one column per timeline on screen, numbers from Python
        page.click("#daily-details summary")
        heads = page.evaluate("[...document.querySelectorAll('#daily-table thead th')].map(th => th.textContent)")
        assert heads == ["Day", "On time", "Paycheck 3 days late", "Replay, on time", "Replay, paycheck late"], heads
        assert page.evaluate("document.querySelectorAll('#daily-table tbody tr').length") == 30
        lows = page.evaluate("window.__payday.state.result.baseline[0].lows")
        cell = page.evaluate("[...document.querySelectorAll('#daily-table tbody tr')][6].querySelectorAll('td')[0].textContent")
        assert cell == "-$85.00" and lows[6] == -8500, (cell, lows[6])
        print("Daily balance table: 30 rows, 4 timelines in Replay, day 07 on time -$85.00; proof line lists shortfall days per timeline:", proof_txt)
        page.click("#btn-rewind")
        page.click("[data-delay='2']")
        # Per paycheck Ghost Mode switch: a paycheck that cannot be late leaves the ghost timeline equal to on time
        assert text("#s-ghost b") == "-$130.00", text("#s-ghost b")
        page.uncheck("#rows tr[data-id='pay'] input[data-f='delayable']")
        page.wait_for_timeout(600)
        assert text("#s-ghost b") == "-$85.00", text("#s-ghost b")
        page.check("#rows tr[data-id='pay'] input[data-f='delayable']")
        page.wait_for_timeout(600)
        assert text("#s-ghost b") == "-$130.00", text("#s-ghost b")
        print("CAN BE LATE switch: unticking the paycheck makes the ghost low -$85.00 (same as on time), ticking it brings back -$130.00")
        page.click("[data-delay='0']")
        assert text("#s-ghost b") == "--"
        assert not errors, errors

        # --- payday stress test row (Requirement 8) ---
        tags = page.evaluate("[...document.querySelectorAll('#stress-btns .st-tag')].map(e => e.textContent)")
        assert tags == ["SAFE", "SAFE", "SAFE", "SHORT", "SHORT", "SHORT"], tags
        assert "Maximum survivable delay: 2 days" == text("#stress-max"), text("#stress-max")
        # each result button carries an aria-label stating delay, safe/short, moves and worst balance
        a0 = page.get_attribute("#stress-btns .stress-btn[data-delay='0']", "aria-label")
        assert "on time" in a0 and "safe" in a0 and "move" in a0 and "$15.00" in a0, a0
        # clicking +3 sets the Ghost delay to 3 and runs Replay for it
        page.click("#stress-btns .stress-btn[data-delay='3']")
        page.wait_for_timeout(300)
        assert text("#verdict") == "NO SAFE REPLAY", text("#verdict")
        assert page.get_attribute("[data-delay='3']", "aria-pressed") == "true", "ghost delay followed the stress click"
        # with a $100 cushion at +2 the explanation shows extra cash needed $35.00
        page.click("#btn-rewind")
        page.click("[data-delay='2']")
        page.select_option("#buffer", "100.00")
        page.wait_for_timeout(400)
        page.click("#btn-replay")
        page.wait_for_timeout(300)
        assert text("#verdict") == "NO SAFE REPLAY", text("#verdict")
        sf = page.inner_text("#shortfall")
        assert "$35.00" in sf, sf
        assert "$65.00" in sf, sf  # lowest achievable balance
        assert "Not advice" in sf, sf
        for word in ("loan", "borrow", "credit", "overdraft"):
            assert word not in sf.lower(), f"shortfall text contains {word!r}: {sf}"
        # the $100 cushion lowers the maximum survivable delay
        assert text("#stress-max") == "Maximum survivable delay: 0 days", text("#stress-max")
        # reset for the checks that follow
        page.select_option("#buffer", "0.00")
        page.click("#btn-rewind")
        page.click("[data-delay='0']")
        print("Payday stress test: SAFE SAFE SAFE SHORT SHORT SHORT, max 2 days; +3 is NO SAFE REPLAY; $100 cushion at +2 needs $35.00 more")

        # --- item 7: NO SAFE REPLAY at the default $0 cushion still shows the explanation ---
        # The demo month at +3 with no cushion set: the shortfall list must appear.
        page.click("#btn-rewind")
        page.click("[data-delay='3']")
        assert page.input_value("#buffer") == "0.00", page.input_value("#buffer")
        page.click("#btn-replay")
        page.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
        page.wait_for_selector("#shortfall:not(.hidden)")
        sf0 = page.inner_text("#shortfall")
        assert page.locator("#shortfall .sf-list li").count() == 4, sf0
        assert "-$30.00" in sf0, sf0            # lowest achievable balance
        assert "day 11" in sf0, sf0             # first day below zero
        assert "$30.00" in sf0, sf0             # extra cash needed
        assert "Not advice" in sf0, sf0
        for word in ("loan", "borrow", "credit", "overdraft"):
            assert word not in sf0.lower(), f"shortfall text contains {word!r}: {sf0}"
        page.click("#btn-rewind")
        page.click("[data-delay='0']")
        print("NO SAFE REPLAY at $0 cushion: shortfall list shows lowest -$30.00, first day 11, extra cash $30.00")

        # --- item 3: ending clarity, on-time and late payday ---
        # With the ghost timeline on screen, the ending card shows a second small line.
        page.click("[data-delay='2']")
        page.wait_for_function("document.querySelector('#s-end-ghost').textContent.includes('Late payday ending')", timeout=10000)
        end_line = text("#s-end-ghost")
        assert "Late payday ending" in end_line, end_line
        assert "$470.00" in end_line, end_line          # baseline[1].ending for the demo month
        assert "not counted" not in end_line, end_line   # nothing falls past the horizon here
        # Back at +0 the ghost timeline is gone, so the second line hides.
        page.click("[data-delay='0']")
        page.wait_for_function("document.querySelector('#s-end-ghost').classList.contains('hidden')")
        # A deposit delayed past the last day: the line says it is not counted.
        late_scenario = {
            "name": "Late paycheck", "start_balance": "100.00", "horizon_days": 30,
            "ghost_delay_days": 5, "transactions": [
                {"id": "rent", "label": "Rent", "amount": "-50.00", "day": 2, "kind": "fixed"},
                {"id": "pay", "label": "Paycheck", "amount": "500.00", "day": 28, "kind": "income", "delayable": True},
            ],
        }
        with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as lf:
            json.dump(late_scenario, lf)
            late_path = lf.name
        try:
            page.set_input_files("#file-in", late_path)
            accept_if_asked(page)
            page.wait_for_function("document.querySelector('#s-end-ghost').textContent.includes('after day')", timeout=10000)
            late_line = text("#s-end-ghost")
            assert "Late payday ending" in late_line and "$50.00" in late_line, late_line
            assert "paycheck lands after day 30, not counted" in late_line, late_line
        finally:
            os.unlink(late_path)
        # reset to the demo month for the checks that follow
        pick_sample(page)
        page.wait_for_selector("body[data-ready='1']")
        page.click("[data-delay='0']")
        print("Ending clarity: late payday ending line shows, and says 'after day 30, not counted' when a deposit falls past the horizon")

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
            accept_if_asked(page)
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
        pick_sample(page)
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
        pick_sample(page)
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
                accept_if_asked(page)
                page.wait_for_timeout(700)
            finally:
                os.unlink(path)

        pick_sample(page)
        page.wait_for_selector("body[data-ready='1']")
        sample_rows = page.locator("#rows tr").count()
        sample_start = page.input_value("#start-bal")
        nested = dict(sample, start_balance="900.00")
        nested["scenario"] = {"name": "oops", "transactions": []}
        upload_json(nested)
        assert page.locator("#rows tr").count() == sample_rows, "nested 'scenario' key replaced the register"
        assert page.input_value("#start-bal") == "900.00", page.input_value("#start-bal")
        for bad_version in (True, 1.0, [1], {"v": 1}):
            pick_sample(page)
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

        # --- IMPORT BILLS: CSV, PDF and picture fixtures (made up data), review table, merge, bad files ---
        bp = b.new_page(viewport={"width": 1280, "height": 900})
        bill_errors = []
        bp.on("pageerror", lambda e: bill_errors.append(str(e)))
        bp.goto(url + "#fast")
        bp.click("#start", timeout=120000)
        bp.wait_for_selector("body[data-ready='1']")
        assert bp.get_attribute("#btn-bills", "aria-label").startswith("Import bills"), "IMPORT BILLS needs an aria label"
        FIXD = ROOT / "tests" / "fixtures"

        def read_bills(name):
            bp.click("#btn-bills")
            assert "Your file stays in your browser." in bp.inner_text("#bills-dialog")
            bp.set_input_files("#bills-file", str(FIXD / name))
            bp.wait_for_function("!document.querySelector('#bills-review').classList.contains('hidden') "
                                 "|| document.querySelector('#bills-status').classList.contains('bad')", timeout=180000)
            return bp.evaluate("""() => [...document.querySelectorAll('#bills-list li')].map(li => ({
                name: li.querySelector('[data-f=label]').value, amount: li.querySelector('[data-f=amount]').value,
                day: li.querySelector('[data-f=day]').value, on: li.querySelector('[data-f=pick]').checked,
                low: li.classList.contains('low')}))""")

        rows_csv = read_bills("bank-sample.csv")
        by = {r["name"]: r for r in rows_csv}
        assert by["Elmwood Property Rent"]["amount"] == "1450.00" and by["Elmwood Property Rent"]["day"] == "1", rows_csv
        assert by["Brightwave Wireless"]["day"] == "15" and by["Brightwave Wireless"]["on"], rows_csv
        low_rows = [r for r in rows_csv if r["low"]]
        assert low_rows and all(not r["on"] for r in low_rows), "low confidence rows should start unticked"
        before_rows = bp.locator("#rows tr").count()
        ticked = sum(1 for r in rows_csv if r["on"])
        bp.click("#bills-add")
        bp.wait_for_function("!document.querySelector('#bills-dialog').open")
        assert bp.locator("#rows tr").count() == before_rows + ticked, "bills were not merged into the register"
        assert "Elmwood Property Rent" in bp.inner_text("#rows") or any(
            "Elmwood" in v for v in bp.eval_on_selector_all('#rows input[data-f="label"]', "els => els.map(e => e.value)"))
        assert bp.evaluate("document.activeElement.id") == "btn-bills", "focus should return to IMPORT BILLS"
        for name in ("statement.pdf", "statement.png"):
            got = {r["name"]: r for r in read_bills(name)}
            assert any("Rent" in n and r["amount"] == "1450.00" and r["day"] == "1" for n, r in got.items()), (name, got)
            assert any("Brightwave" in n and r["amount"] == "65.00" and r["day"] == "15" for n, r in got.items()), (name, got)
            bp.click("#bills-close")
        # empty, wrong type and a bad row leave the register alone
        n_rows = bp.locator("#rows tr").count()
        for fake, data, want in (("empty.csv", b"", "empty"), ("notes.zip", b"PK\x03\x04junk", "not supported"),
                                 ("words.csv", b"nothing useful here\nat all", "")):
            tmp = pathlib.Path(tempfile.gettempdir()) / fake
            tmp.write_bytes(data)
            bp.click("#btn-bills")
            bp.set_input_files("#bills-file", str(tmp))
            bp.wait_for_function("document.querySelector('#bills-status').classList.contains('bad')", timeout=20000)
            assert want in bp.inner_text("#bills-status"), (fake, bp.inner_text("#bills-status"))
            assert bp.locator("#bills-review").is_hidden()
            bp.click("#bills-close")
            tmp.unlink()
        assert bp.locator("#rows tr").count() == n_rows
        # a bad row typed in the review table is refused and nothing is added
        read_bills("bank-sample.csv")
        bp.fill('#bills-list li:first-child [data-f="amount"]', "abc")
        bp.click("#bills-add")
        assert bp.locator("#bills-dialog").evaluate("d => d.open"), "dialog should stay open on a bad row"
        assert "not a dollar amount" in bp.inner_text("#bills-status")
        assert bp.locator("#rows tr").count() == n_rows
        bp.click("#bills-close")
        # accessibility of the open dialog with the review table showing
        read_bills("bank-sample.csv")
        try:
            bp.add_script_tag(url="https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.9.1/axe.min.js")
            bp.wait_for_function("typeof window.axe !== 'undefined'", timeout=15000)
            res = bp.evaluate("axe.run(document).then(r => r.violations.filter(v => ['serious','critical'].includes(v.impact)).map(v => v.id + ': ' + v.nodes.length))")
            assert not res, f"axe violations with the import dialog open: {res}"
        except Exception as e:  # CDN not reachable: report, do not fail on the network
            if "axe violations" in str(e):
                raise
            print("axe check of the import dialog skipped:", e)
        bp.click("#bills-close")
        assert not bill_errors, bill_errors
        bp.close()
        # TRY A SAMPLE STATEMENT: one click, then Replay clears the shortfall it creates
        sm = b.new_page(viewport={"width": 1440, "height": 900})
        sm_errors = []
        sm.on("pageerror", lambda e: sm_errors.append(str(e)))
        sm.goto(url + "#fast")
        sm.click("#start", timeout=120000)
        sm.wait_for_selector("body[data-ready='1']")
        sm.click("#btn-bills")
        assert "Your file stays in your browser." in sm.inner_text("#bills-dialog")
        sm.click("#bills-sample")
        sm.wait_for_selector("#bills-review:not(.hidden)", timeout=30000)
        assert sm.locator("#bills-list li").count() == 5
        assert sm.locator("#bills-list li.low").count() == 1
        sm.click("#bills-add")
        sm.wait_for_function("!document.querySelector('#bills-dialog').open")
        got = (sm.inner_text("#s-on b").strip(), sm.inner_text("#s-ghost b").strip())
        assert got == ("-$499.02", "-$564.02"), got
        sm.click("#btn-replay")
        assert sm.inner_text("#verdict").strip() == "REPLAY CLEAR", sm.inner_text("#verdict")
        assert sm.inner_text("#s-replay b").strip() == "$40.98", sm.inner_text("#s-replay b")
        assert "256 permitted schedules checked. 2 feasible." in sm.inner_text("#proof"), sm.inner_text("#proof")
        sm.click("#btn-rewind"); sm.click("[data-delay='3']"); sm.click("#btn-replay")
        assert sm.inner_text("#verdict").strip() == "NO SAFE REPLAY", sm.inner_text("#verdict")
        assert not sm_errors, sm_errors
        sm.close()

        # --- Session 12: QIF import (Requirement 7.23) ---
        # A Quicken .qif export imports through the same review table as a CSV: the file is parsed
        # in docs/bills.js (qifToRows) into rows, turned into CSV, and read by the Python importer.
        qp = b.new_page(viewport={"width": 1280, "height": 900})
        qp_errors = []
        qp.on("pageerror", lambda e: qp_errors.append(str(e)))
        qp.goto(url + "#fast")
        qp.click("#start", timeout=120000)
        qp.wait_for_selector("body[data-ready='1']")
        qp.click("#btn-bills")
        # The dialog says QIF files work too and are read in the browser; OFX is not claimed.
        dlg_txt = qp.inner_text("#bills-dialog")
        assert "QIF" in dlg_txt, dlg_txt
        assert "OFX" not in dlg_txt, "OFX must not be claimed; it is not parsed"
        assert ".qif" in (qp.get_attribute("#bills-file", "accept") or ""), qp.get_attribute("#bills-file", "accept")
        qp.set_input_files("#bills-file", str(ROOT / "tests" / "fixtures" / "sample.qif"))
        qp.wait_for_function("!document.querySelector('#bills-review').classList.contains('hidden') "
                             "|| document.querySelector('#bills-status').classList.contains('bad')", timeout=60000)
        assert not qp.locator("#bills-review").evaluate("el => el.classList.contains('hidden')"), qp.inner_text("#bills-status")
        qrows = qp.evaluate("""() => [...document.querySelectorAll('#bills-list li')].map(li => ({
            name: li.querySelector('[data-f=label]').value, amount: li.querySelector('[data-f=amount]').value,
            day: li.querySelector('[data-f=day]').value}))""")
        qby = {r["name"]: r for r in qrows}
        assert any("Elmwood" in n and r["amount"] == "1450.00" and r["day"] == "3" for n, r in qby.items()), qrows
        assert any("Brightwave" in n and r["amount"] == "65.00" and r["day"] == "9" for n, r in qby.items()), qrows
        assert not any("Payroll" in n or "Northbank" in n for n in qby), qrows
        assert not qp_errors, qp_errors
        qp.close()
        print("QIF import: sample.qif previews Elmwood Rent $1450.00 day 3 and Brightwave $65.00 day 9; payroll left out; dialog names QIF not OFX")

        # Mouse start must not show the skip link over the logo; keyboard start still lands on it
        for w, h in ((1440, 900), (390, 844), (320, 568)):
            mp = b.new_page(viewport={"width": w, "height": h})
            mp.goto(url + "#fast")
            mp.click("#start", timeout=120000)
            mp.wait_for_selector("body[data-ready='1']")
            top = mp.evaluate("document.getElementById('skip').getBoundingClientRect().top")
            assert top < 0, f"skip link is on screen after a mouse start at {w}px (top={top})"
            assert mp.evaluate("document.activeElement.tagName") == "H1", mp.evaluate("document.activeElement.tagName")
            if w in (320, 390):
                # the stress row must fit with no horizontal scroll
                assert mp.evaluate("document.documentElement.scrollWidth") <= w, f"horizontal scroll at {w}px"
                assert mp.evaluate("document.querySelectorAll('#stress-btns .stress-btn').length") == 6
                row_over = mp.evaluate("(() => { const r = document.getElementById('stress-btns'); return r.scrollWidth > r.clientWidth + 1; })()")
                assert not row_over, f"the stress row overflows at {w}px"
            if w == 390:
                y = mp.evaluate("document.getElementById('btn-replay').getBoundingClientRect().top + scrollY")
                assert y < 1200, f"REPLAY is {y:.0f}px down at 390 wide; the Timeline should come before the register"
                first = mp.evaluate("[...document.querySelectorAll('main > section')].map(s => ({cls: s.className, top: s.getBoundingClientRect().top}))")
                play = next(s for s in first if "play" in s["cls"])
                reg = next(s for s in first if "register" in s["cls"])
                assert play["top"] < reg["top"], "Timeline should sit above the register on a phone"
                assert mp.evaluate("document.documentElement.scrollWidth") <= 390
            mp.close()
        # First use and phone: three steps, Replay on the first screen, readable chart labels, no accidental replacement
        fp = b.new_page(auto_yes=False, viewport={"width": 390, "height": 844})
        fp_errors = []
        fp.on("pageerror", lambda e: fp_errors.append(str(e)))
        fp.goto(url + "#fast")
        fp.click("#start", timeout=120000)
        fp.wait_for_selector("body[data-ready='1']")
        assert fp.is_visible("#steps") and "REPLAY" in fp.inner_text("#steps"), "the three steps should show on first use"
        box = fp.locator("#btn-replay").bounding_box()
        assert box["y"] + box["height"] <= 844, f"REPLAY is below the first phone screen: {box}"
        small = fp.evaluate("""() => [...document.querySelectorAll('#chart svg text')]
            .map(t => parseFloat(t.getAttribute('font-size')) * t.getScreenCTM().a).filter(v => v < 19.5)""")
        assert not small, f"chart labels under 20 px on a phone: {small}"
        hh = fp.evaluate("document.querySelector('.top').getBoundingClientRect().height")
        assert hh <= 170, f"the phone header is {hh}px tall"
        pick_sample(fp)                       # nothing changed yet, so no question
        assert fp.locator("#confirm-dialog[open]").count() == 0, "an untouched month should be replaced without asking"
        fp.click("#steps-x")
        assert fp.is_hidden("#steps")
        # Pressing REPLAY brings the verdict into view on a phone
        fp.click("#btn-replay")
        fp.wait_for_timeout(600)
        v = fp.evaluate("(() => { const r = document.getElementById('verdict').getBoundingClientRect(); return [r.top, r.bottom, window.innerHeight]; })()")
        assert v[0] >= 0 and v[1] <= v[2], f"the REPLAY verdict is off screen on a phone: {v}"
        # After playing with the sample, NEW, SAMPLE and LOAD SAVE ask before replacing it
        fp.evaluate("window.scrollTo(0, 0)")
        fp.click("#btn-new")
        fp.wait_for_selector("#confirm-dialog[open]")
        fp.click("#confirm-no")
        pick_sample(fp)
        fp.wait_for_selector("#confirm-dialog[open]")
        fp.click("#confirm-no")
        assert fp.evaluate("window.__payday.isDirty()"), "playing with the month should count as working on it"
        first_label = fp.input_value("#rows tr:first-child [data-f='label']")
        fp.fill("#rows tr:first-child [data-f='label']", "My own rent")
        fp.press("#rows tr:first-child [data-f='label']", "Tab")
        pick_sample(fp)
        fp.wait_for_selector("#confirm-dialog[open]")
        assert fp.evaluate("document.activeElement.id") == "confirm-no", "the safe choice should have focus"
        fp.click("#confirm-no")
        assert fp.input_value("#rows tr:first-child [data-f='label']") == "My own rent", "KEEP MY MONTH lost the edit"
        fp.click("#btn-new")
        fp.wait_for_selector("#confirm-dialog[open]")
        fp.keyboard.press("Escape")
        assert fp.input_value("#rows tr:first-child [data-f='label']") == "My own rent", "Escape lost the edit"
        pick_sample(fp)
        fp.wait_for_selector("#confirm-dialog[open]")
        fp.click("#confirm-yes")
        fp.wait_for_function("l => document.querySelector(\"#rows tr:first-child [data-f='label']\").value === l", arg=first_label, timeout=5000)
        assert fp.is_hidden("#steps")
        fp.reload()
        fp.click("#start", timeout=120000)
        fp.wait_for_selector("body[data-ready='1']")
        assert fp.is_hidden("#steps"), "GOT IT should be remembered"
        assert not fp_errors, fp_errors
        fp.close()
        print("First use: three steps, 150 px phone header, REPLAY verdict in view after the tap, chart labels at least 20 px, a played or changed month asks before it is replaced")

        # IMPORT BILLS options: an ambiguous date is never guessed, and the sign can be chosen
        dp = b.new_page(viewport={"width": 1280, "height": 900})
        dp_errors = []
        dp.on("pageerror", lambda e: dp_errors.append(str(e)))
        dp.goto(url + "#fast")
        dp.click("#start", timeout=120000)
        dp.wait_for_selector("body[data-ready='1']")

        def feed(text):
            dp.click("#btn-bills")
            dp.set_input_files("#bills-file", files=[{"name": "statement.csv", "mimeType": "text/csv", "buffer": text.encode()}])
            dp.wait_for_function("document.querySelector('#bills-status').textContent.length > 0 && "
                                 "!document.querySelector('#bills-status').textContent.startsWith('Reading')", timeout=60000)
        feed("Date,Description,Amount\n" + "\n".join(f"{d},ELMWOOD PROPERTY RENT,-1000.00" for d in ("05/01/2026", "05/02/2026", "05/03/2026")))
        assert dp.locator("#bills-status.bad").count() == 1 and "two ways" in dp.inner_text("#bills-status")
        assert dp.is_hidden("#bills-review"), "an ambiguous file must not show bills before a choice"
        dp.select_option("#bills-datefmt", "dmy")
        dp.wait_for_selector("#bills-review:not(.hidden)")
        row = dp.inner_text("#bills-list li")
        assert "HIGH CONFIDENCE" in row, row
        assert dp.input_value("#bills-list li [data-f='day']") == "5"
        assert "EST. DAY" in dp.inner_text(".bill-head") and "estimate" in dp.inner_text("#bills-review")
        dp.click("#bills-close")
        rows = [(f"2026-0{m}-05", "ELMWOOD PROPERTY RENT", "-1000.00") for m in (1, 2, 3)]
        rows += [(f"2026-0{m}-{d}", "TRANSFER FROM SAVINGS", "200.00") for m in (1, 2) for d in (10, 24)]
        feed("Date,Description,Amount\n" + "\n".join(",".join(r) for r in rows))
        dp.wait_for_selector("#bills-review:not(.hidden)")
        listed = dp.evaluate("[...document.querySelectorAll('#bills-list [data-f=label]')].map(i => i.value)")
        assert "Elmwood Property Rent" in listed and not any("Transfer" in n for n in listed), listed
        dp.click("#bills-close")
        # A decimal comma is a decimal point: -950,00 is $950.00, not $95,000
        feed("Date;Description;Amount\n" + "\n".join(f"2026-0{m}-05;ELMWOOD PROPERTY RENT;-950,00" for m in (1, 2, 3)))
        dp.wait_for_selector("#bills-review:not(.hidden)")
        amt = dp.input_value("#bills-list li [data-f='amount']")
        assert amt in ("950.00", "950"), f"-950,00 was read as {amt}"
        dp.click("#bills-close")
        units = []
        for m in (1, 2, 3):
            units += [(f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT UNIT 1", "-500.00"), (f"2026-0{m}-01", "ABC PROPERTY MANAGEMENT UNIT 2", "-500.00")]
        feed("Date,Description,Amount\n" + "\n".join(",".join(r) for r in units))
        dp.wait_for_selector("#bills-review:not(.hidden)")
        assert dp.locator("#bills-list li").count() == 2, "two units must stay two bills"
        assert not dp_errors, dp_errors
        dp.close()
        print("Import options: ambiguous dates ask first, credits stay credits, two units stay two bills, decimal commas read right")
        print("Sample statement clears with Replay, +3 dead end, no skip link over the logo after a mouse start, phone order")
        print("Import bills: CSV, PDF and picture fixtures read, low confidence unticked, merged, bad files refused")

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
        sp.click("#btn-new"); sp.wait_for_timeout(300)
        sp.evaluate("() => { const d = document.getElementById('confirm-dialog'); if (d.open) document.getElementById('confirm-yes').click(); }")   # this page edited the month, so NEW asks first
        sp.wait_for_timeout(500)
        low = sp.inner_text("#s-on b").strip()
        assert not low.startswith("-"), f"NEW opened a month in the red ({low})"
        # Singular wording: one authorized change lifts
        pick_sample(sp); sp.wait_for_timeout(300)
        sp.click("[data-delay='0']"); sp.click("#btn-replay"); sp.wait_for_timeout(500)
        msg = sp.inner_text("#message")
        assert "1 authorized changes" not in msg and "1 authorized change lift " not in msg, msg
        print(f"Interface checks passed: note {note_px}px, focus kept on Type menu, chart reason, NEW starts at {low}")
        sp.close()

        # --- Build 13 checks: REPLAY in the first screen, SAMPLE menu, fresh hint, phone Type menu, D10 label ---
        for w, h in ((1366, 768), (1024, 768), (1440, 900), (390, 844)):
            lp = b.new_page(viewport={"width": w, "height": h})
            lp.goto(url + "#fast"); lp.click("#start", timeout=120000); lp.wait_for_selector("body[data-ready='1']")
            lp.evaluate("window.scrollTo(0, 0)"); lp.wait_for_timeout(200)
            r = lp.evaluate("(() => { const r = document.getElementById('btn-replay').getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; })()")
            assert r[0] >= 0 and r[1] <= r[2], f"REPLAY is not in the first screen at {w}x{h}: {r}"
            lp.close()
        mp = b.new_page(viewport={"width": 1440, "height": 900})
        mp.goto(url + "#fast"); mp.click("#start", timeout=120000); mp.wait_for_selector("body[data-ready='1']")
        mp.click("#btn-sample"); mp.wait_for_selector("#sample-dialog[open]")
        mp.wait_for_function("document.querySelectorAll('#sample-list button').length === 7")
        mp.click('#sample-dialog [data-sample="student"]')
        accept_if_asked(mp)
        assert mp.inner_text("#scenario-name").strip() == "Student, one part-time paycheck", mp.inner_text("#scenario-name")
        # Mark a fixed bill Flexible: the warning shows, then goes away once its day is typed
        row = mp.locator("#rows tr.fixed").first
        row.locator("select[data-f='kind']").select_option("flexible")
        mp.wait_for_timeout(300)
        assert "Enter one alternative day" in mp.inner_text("#register-hint"), mp.inner_text("#register-hint")
        empty = mp.locator("#rows tr.flexible input[data-f='alt_day']").evaluate_all("els => els.map((e, i) => e.value === '' ? i : -1).filter(i => i >= 0)")
        target = mp.locator("#rows tr.flexible input[data-f='alt_day']").nth(empty[0])
        target.fill("25"); target.dispatch_event("change"); mp.wait_for_timeout(500)
        assert "Enter one alternative day" not in mp.inner_text("#register-hint"), "the stale warning stayed after the day was typed"
        mp.close()
        ph = b.new_page(viewport={"width": 390, "height": 844})
        ph.goto(url + "#fast"); ph.click("#start", timeout=120000); ph.wait_for_selector("body[data-ready='1']")
        clipped = ph.evaluate("""[...document.querySelectorAll('#rows select[data-f="kind"]')].filter(s => s.scrollWidth > s.clientWidth + 1).length""")
        wide = ph.evaluate("""Math.min(...[...document.querySelectorAll('#rows select[data-f="kind"]')].map(s => s.getBoundingClientRect().width))""")
        assert clipped == 0 and wide >= 108, f"the phone Type menu is clipped ({clipped} menus, narrowest {wide}px)"
        for delay in ("2", "3", "5"):
            ph.click(f"[data-delay='{delay}']"); ph.wait_for_timeout(300)
            hit = ph.evaluate("""(() => { const img = document.querySelector('#chart svg image'); if (!img) return null;
              const a = img.getBoundingClientRect();
              return [...document.querySelectorAll('#chart svg text')].filter(t => /^D[0-9]|^Start/.test(t.textContent)).map(t => t.getBoundingClientRect())
                .some(r => a.left < r.right && r.left < a.right && a.top < r.bottom && r.top < a.bottom); })()""")
            assert hit is not True, f"the ghost covers a day label at +{delay} on a phone"
        ph.close()
        print("Build 13: REPLAY in the first screen at 1366x768, 1024x768, 1440x900 and 390x844, SAMPLE menu of 7, hint clears, phone Type menu fits, ghost clear of day labels")

        # --- item 2: sample download failure shows a warning with RETRY ---
        # Route sample.json to a 503 exactly once, then let it through. The app must start
        # on the STARTER MONTH, show the warning, and recover the sample numbers on RETRY.
        fail_page = b.new_page(auto_yes=False, viewport={"width": 1280, "height": 900})
        fail_errors = []
        fail_page.on("pageerror", lambda e: fail_errors.append(str(e)))
        _served = {"n": 0}

        def route_sample(route):
            if "sample.json" in route.request.url and _served["n"] == 0:
                _served["n"] += 1
                route.fulfill(status=503, body="service unavailable")
            else:
                route.continue_()

        fail_page.route("**/sample.json*", route_sample)
        fail_page.goto(url + "#fast")
        fail_page.click("#start", timeout=120000)
        fail_page.wait_for_selector("body[data-ready='1']")
        # The warning is visible and names the retry.
        fail_page.wait_for_selector("#sample-warning", timeout=10000)
        warn_txt = fail_page.inner_text("#sample-warning")
        assert "The sample month did not load" in warn_txt and "RETRY" in warn_txt, warn_txt
        # The STARTER MONTH is usable while the warning is up.
        fail_page.click("#btn-new")
        fail_page.wait_for_timeout(300)
        assert fail_page.locator("#rows tr").count() >= 1, "STARTER MONTH did not load while the sample failed"
        starter_low = fail_page.inner_text("#s-on b").strip()
        assert not starter_low.startswith("-"), f"STARTER MONTH opened in the red ({starter_low})"
        # Press RETRY: the second fetch succeeds and the sample numbers appear.
        fail_page.wait_for_selector("#sample-retry")
        fail_page.click("#sample-retry")
        fail_page.wait_for_function("document.querySelector('#s-on b').textContent.trim() === '-$85.00'", timeout=10000)
        got_fail = (fail_page.inner_text("#s-on b").strip(), fail_page.inner_text("#s-ghost b").strip(), fail_page.inner_text("#s-end b").strip())
        assert got_fail == ("-$85.00", "-$130.00", "$470.00"), got_fail
        assert fail_page.locator("#sample-warning").count() == 0, "the warning should clear after a successful RETRY"
        assert not fail_errors, fail_errors
        fail_page.close()
        print("Sample download failure: warning shown, STARTER MONTH usable, RETRY recovers the sample numbers")

        # --- axe-core accessibility across interface states (item 4) ---
        # axe is loaded from the pinned CDN with one retry; if it cannot load, this FAILS.
        # Boot screen, before PRESS START.
        boot_page = b.new_page(viewport={"width": 1440, "height": 900})
        boot_page.goto(url + "#fast")
        boot_page.wait_for_function("!document.getElementById('start').classList.contains('hidden')", timeout=120000)
        axe_state(boot_page, "boot (before PRESS START)")
        boot_page.close()

        # The remaining states share one booted page.
        axe_page = b.new_page(viewport={"width": 1440, "height": 900})
        axe_page.goto(url + "#fast")
        axe_page.click("#start", timeout=120000)
        axe_page.wait_for_selector("body[data-ready='1']")

        # Sample selector dialog.
        axe_page.click("#btn-sample")
        axe_page.wait_for_selector("#sample-dialog[open]")
        axe_state(axe_page, "sample selector dialog")
        axe_page.keyboard.press("Escape")
        axe_page.wait_for_function("!document.getElementById('sample-dialog').open")

        # IMPORT BILLS dialog.
        axe_page.click("#btn-bills")
        axe_page.wait_for_selector("#bills-dialog[open]")
        axe_state(axe_page, "import bills dialog")
        axe_page.click("#bills-close")
        axe_page.wait_for_function("!document.getElementById('bills-dialog').open")

        # Invalid register: a row with an empty description.
        pick_sample(axe_page)
        axe_page.wait_for_selector("body[data-ready='1']")
        desc = axe_page.locator('#rows tr:first-child input[data-f="label"]')
        desc.click(); desc.click(click_count=3); desc.fill("")
        desc.dispatch_event("change")
        axe_page.wait_for_selector("#errors:not(.hidden)")
        axe_state(axe_page, "invalid register (empty description)")

        # Replay success: sample, +2, REPLAY.
        pick_sample(axe_page)
        axe_page.wait_for_selector("body[data-ready='1']")
        axe_page.click("[data-delay='2']")
        axe_page.click("#btn-replay")
        axe_page.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        axe_state(axe_page, "replay success")

        # Replay failure: +3, REPLAY, the NO SAFE REPLAY explanation visible.
        axe_page.click("#btn-rewind")
        axe_page.click("[data-delay='3']")
        axe_page.click("#btn-replay")
        axe_page.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
        axe_page.wait_for_selector("#shortfall:not(.hidden)")
        axe_state(axe_page, "replay failure (NO SAFE REPLAY)")

        # HOW KIRO WAS USED evidence dialog.
        axe_page.click("#evidence-open")
        axe_page.wait_for_selector("#evidence-dialog[open]")
        axe_state(axe_page, "evidence dialog")
        axe_page.click("#evidence-close")

        # 1986 VIEW toggle (Requirement 15): same register as green text on black, display only.
        pick_sample(axe_page)
        axe_page.wait_for_selector("body[data-ready='1']")
        axe_page.click("#daily-details summary")
        axe_page.click("#btn-replay")
        axe_page.wait_for_timeout(400)
        assert axe_page.locator("#daily-table tbody tr").count() == 30
        before = axe_page.evaluate("[...document.querySelectorAll('#rows tr')].map(tr => tr.innerText.replace(/\\s+/g, ' '))")
        axe_page.click("#btn-1986")
        assert axe_page.get_attribute("#btn-1986", "aria-pressed") == "true" and axe_page.evaluate("document.querySelector('.register').classList.contains('v1986')")
        assert axe_page.evaluate("[...document.querySelectorAll('#rows tr')].map(tr => tr.innerText.replace(/\\s+/g, ' '))") == before, "1986 VIEW changed the register"
        print("1986 VIEW toggles, keeps every row and balance, display only")
        axe_page.close()

        # --- widths and zoom (item 5) ---
        # The sample loads at each width; no horizontal page scroll, REPLAY and the stress
        # row visible after scrolling into view, and no clipped text in the score cards.
        def check_width(pg, label):
            pg.goto(url + "#fast")
            # START has focus when boot finishes; press Enter so a short (zoomed) viewport
            # does not have to scroll the button into view before clicking.
            pg.wait_for_function("!document.getElementById('start').classList.contains('hidden')", timeout=120000)
            pg.wait_for_function("document.activeElement && document.activeElement.id === 'start'", timeout=10000)
            pg.keyboard.press("Enter")
            pg.wait_for_selector("body[data-ready='1']")
            # Press REPLAY so the score cards carry real numbers and the ending lines show.
            pg.click("#btn-replay")
            pg.wait_for_function("document.querySelector('#s-replay b').textContent.trim() !== '--'", timeout=10000)
            no_h_scroll = pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert no_h_scroll, f"{label}: horizontal page scroll (scrollWidth > innerWidth)"
            # REPLAY visible after scrolling into view.
            pg.eval_on_selector("#btn-replay", "el => el.scrollIntoView({block:'center'})")
            assert pg.locator("#btn-replay").is_visible(), f"{label}: REPLAY not visible"
            # The payday stress test row visible after scrolling into view.
            pg.eval_on_selector("#stress-btns", "el => el.scrollIntoView({block:'center'})")
            assert pg.locator("#stress-btns .stress-btn").first.is_visible(), f"{label}: stress row not visible"
            assert pg.locator("#stress-btns .stress-btn").count() == 6, f"{label}: stress row incomplete"
            # No clipped text in the score cards (scrollWidth/Height must fit clientWidth/Height).
            clipped = pg.evaluate(
                """() => [...document.querySelectorAll('.score')].filter(c =>
                    c.scrollWidth > c.clientWidth + 1 || c.scrollHeight > c.clientHeight + 1)
                    .map(c => c.id)"""
            )
            assert not clipped, f"{label}: text clipped in score cards {clipped}"
            # Item 6.27: each score amount is one line (offsetHeight <= 1.5 x its line height) and
            # does not overflow its tile. white-space: nowrap keeps the amount on one line.
            amt = pg.evaluate(
                """() => [...document.querySelectorAll('.score')].map(c => {
                    const b = c.querySelector('b'); const cs = getComputedStyle(b);
                    const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2;
                    return {id: c.id, text: b.textContent, multiline: b.offsetHeight > 1.5 * lh,
                            overflow: b.scrollWidth > c.clientWidth + 1};
                })"""
            )
            bad_amt = [a for a in amt if a["multiline"] or a["overflow"]]
            assert not bad_amt, f"{label}: score amount wraps or overflows {bad_amt}"
            # Item 6.28: every Ghost Mode delay button's right edge is within its panel's content box.
            over = pg.evaluate(
                """() => {
                    const btns = [...document.querySelectorAll('#delay-btns button')];
                    const panel = document.querySelector('#delay-btns').closest('.panel');
                    const cs = getComputedStyle(panel); const pr = panel.getBoundingClientRect();
                    const contentRight = pr.right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth);
                    return btns.filter(b => b.getBoundingClientRect().right > contentRight + 1)
                               .map(b => ({t: b.textContent, over: b.getBoundingClientRect().right - contentRight}));
                }"""
            )
            assert not over, f"{label}: delay buttons past the panel content edge {over}"
            # Item 6.28: no two chart axis text boxes overlap.
            axis_overlap = pg.evaluate(
                """() => {
                    const ts = [...document.querySelectorAll('#chart svg text')]
                        .filter(t => /^(Start|D\\d+)$/.test(t.textContent.trim()));
                    const boxes = ts.map(t => ({txt: t.textContent.trim(), b: t.getBoundingClientRect()}));
                    const bad = [];
                    for (let i = 0; i < boxes.length; i++)
                        for (let j = i + 1; j < boxes.length; j++) {
                            const a = boxes[i].b, c = boxes[j].b;
                            if (a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom)
                                bad.push([boxes[i].txt, boxes[j].txt]);
                        }
                    return bad;
                }"""
            )
            assert not axis_overlap, f"{label}: chart axis labels overlap {axis_overlap}"
            # Item 6.31: the stress SAFE/SHORT words are at least 12px, and the move count is in words.
            pg.eval_on_selector("#stress-btns", "el => el.scrollIntoView({block:'center'})")
            st = pg.evaluate(
                """() => {
                    const tags = [...document.querySelectorAll('#stress-btns .st-tag')];
                    const moves = [...document.querySelectorAll('#stress-btns .st-moves')];
                    return {fs: tags.map(t => parseFloat(getComputedStyle(t).fontSize)),
                            moves: moves.map(m => m.textContent.trim())};
                }"""
            )
            assert st["fs"] and min(st["fs"]) >= 12, f"{label}: stress SAFE/SHORT under 12px {st['fs']}"
            assert all(" move" in m or m == "no moves" for m in st["moves"]), (
                f"{label}: stress move count not spelled out {st['moves']}"
            )
            assert not any("mv" in m for m in st["moves"]), f"{label}: stress still shows 'mv' {st['moves']}"
            # Confirm there is still no horizontal scroll after the scroll-into-view calls.
            assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"{label}: horizontal scroll after scrolling"

        phone_widths = {320, 360, 375, 390}
        for w in (320, 360, 375, 390, 768, 1024, 1366):
            heights = [800] + ([844] if w in phone_widths else [])
            for h in heights:
                wp = b.new_page(viewport={"width": w, "height": h})
                check_width(wp, f"{w}x{h}")
                wp.close()
                print(f"width {w}x{h}: no horizontal scroll, REPLAY and stress row visible, score cards not clipped")
        # 200% browser zoom at 1366x768: a 683x384 CSS viewport at device_scale_factor 2.
        zp = b.new_page(viewport={"width": 683, "height": 384}, device_scale_factor=2)
        check_width(zp, "200% zoom (683x384 @2x)")
        zp.close()
        print("width 683x384 @2x (200% zoom at 1366x768): no horizontal scroll, REPLAY and stress row visible, score cards not clipped")

        # --- Session 9: deep links (Requirement 10) ---
        # A deep link drops a judge straight into a state: the boot screen advances on its own
        # once Python is ready (no PRESS START click), and the state matches the query string.
        def open_deeplink(query, auto_yes=True):
            pg = b.new_page(auto_yes=auto_yes, viewport={"width": 1280, "height": 900})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url + query + "#fast")
            # The app readies itself without a click because a deep-link parameter is present.
            pg.wait_for_selector("body[data-ready='1']", timeout=120000)
            return pg, errs

        # ?delay=3&replay=1 : demo month, Ghost +3, NO SAFE REPLAY with the explanation on screen.
        dp3, e3 = open_deeplink("?delay=3&replay=1")
        dp3.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
        dp3.wait_for_selector("#shortfall:not(.hidden)")
        assert dp3.get_attribute("[data-delay='3']", "aria-pressed") == "true", "delay=3 not applied"
        assert "-$30.00" in dp3.inner_text("#shortfall"), dp3.inner_text("#shortfall")
        # Item 6.29: the NO SAFE REPLAY caption names where the shortfall is, not a bare "still short"
        # over on-time balances that are all at or above zero.
        bnote = dp3.inner_text("#balance-note")
        assert "goes short in the late-paycheck timeline" in bnote and "-$30.00 on day 11" in bnote, bnote
        assert "still short" not in bnote, bnote
        assert not e3, e3
        axe_state(dp3, "deep link ?delay=3&replay=1")
        dp3.close()

        # ?delay=2&replay=1 : REPLAY CLEAR.
        dp2, e2 = open_deeplink("?delay=2&replay=1")
        dp2.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        assert dp2.get_attribute("[data-delay='2']", "aria-pressed") == "true"
        assert not e2, e2
        axe_state(dp2, "deep link ?delay=2&replay=1")
        dp2.close()

        # ?delay=2&buffer=100&replay=1 : NO SAFE REPLAY with the cushion explanation, extra cash $35.00.
        dpb, eb = open_deeplink("?delay=2&buffer=100&replay=1")
        dpb.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
        dpb.wait_for_selector("#shortfall:not(.hidden)")
        assert dpb.input_value("#buffer") == "100.00", dpb.input_value("#buffer")
        sfb = dpb.inner_text("#shortfall")
        assert "$35.00" in sfb and "$65.00" in sfb, sfb
        assert not eb, eb
        axe_state(dpb, "deep link ?delay=2&buffer=100&replay=1")
        dpb.close()

        # ?sample=bills-exceed-funds : that scenario loads.
        dps, es = open_deeplink("?sample=bills-exceed-funds")
        dps.wait_for_function("document.querySelector('#scenario-name').textContent.includes('Fixed bills')", timeout=10000)
        assert not es, es
        axe_state(dps, "deep link ?sample=bills-exceed-funds")
        dps.close()

        # ?evidence=1 : the HOW KIRO WAS USED dialog opens on its own.
        dpe, ee = open_deeplink("?evidence=1")
        dpe.wait_for_selector("#evidence-dialog[open]", timeout=10000)
        assert not ee, ee
        axe_state(dpe, "deep link ?evidence=1")
        dpe.close()

        # An invalid value for a known parameter is ignored and named in a notice near the top of the
        # first screen (the Timeline panel), not buried in the result area (Requirement 6.41).
        dpi, ei = open_deeplink("?delay=9")
        dpi.wait_for_function("document.querySelector('#deeplink-notice') && document.querySelector('#deeplink-notice').textContent.includes('delay=9')", timeout=10000)
        notice = dpi.inner_text("#deeplink-notice")
        assert "was ignored" in notice and "Delay must be 0 to 5" in notice, notice
        # The notice sits inside the Timeline panel, within the first screen.
        in_play = dpi.evaluate("!!document.querySelector('section.play #deeplink-notice')")
        assert in_play, "the ignored-link notice is not inside the Timeline panel"
        ntop = dpi.evaluate("document.querySelector('#deeplink-notice').getBoundingClientRect().top")
        assert 0 <= ntop < 900, f"the ignored-link notice top is not on the first screen ({ntop})"
        # delay=9 is ignored, so Ghost Mode keeps the loaded demo month's own delay (2), not 9.
        assert dpi.get_attribute("[data-delay='2']", "aria-pressed") == "true", "invalid delay should not change Ghost Mode"
        assert not ei, ei
        dpi.close()
        print("Deep links: +3 NO SAFE REPLAY (-$30.00), +2 REPLAY CLEAR, +2 $100 NO SAFE REPLAY ($35.00), sample loads, evidence opens, invalid delay=9 named; boot auto-advanced")

        # --- Session 12: COPY SHARE LINK (Requirement 10.13) ---
        # Click it with clipboard permission granted and read the copied text back.
        shp, shp_errors = open_deeplink("?delay=3&replay=1")
        shp.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=url.rstrip("/"))
        shp.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
        assert shp.locator("#btn-share").count() == 1, "COPY SHARE LINK button missing"
        # The button sits next to REPLAY in the controls row.
        assert shp.evaluate("!!document.querySelector('.controls #btn-share')"), "share button not near REPLAY"
        shp.click("#btn-share")
        shp.wait_for_function("document.querySelector('#share-live') && document.querySelector('#share-live').textContent.includes('Link copied')", timeout=5000)
        copied = shp.evaluate("navigator.clipboard.readText()")
        assert copied.startswith("https://alenza.dev/payday-replay/"), copied
        assert "sample=demo" in copied and "delay=3" in copied and "replay=1" in copied, copied
        assert not shp_errors, shp_errors
        # A hand-edited (non-sample) month still copies settings but says so.
        shp.goto(url + "#fast")
        shp.click("#start", timeout=120000)
        shp.wait_for_selector("body[data-ready='1']", timeout=120000)
        # Start on the demo, then edit a row so it is no longer a pristine sample.
        shp.fill("#start-bal", "777.00")
        shp.press("#start-bal", "Tab")
        shp.wait_for_timeout(300)
        shp.click("#btn-share")
        shp.wait_for_function("document.querySelector('#share-live') && document.querySelector('#share-live').textContent.includes('not your own rows')", timeout=5000)
        hand_copied = shp.evaluate("navigator.clipboard.readText()")
        assert hand_copied.startswith("https://alenza.dev/payday-replay/"), hand_copied
        shp.close()
        print("COPY SHARE LINK: copies a live-site deep link (sample=demo, delay=3, replay=1); a hand-edited month says links cover samples and settings, not rows")

        # --- Session 12: calendar dates via ?start= (Requirement 6.42, 10.14) ---
        cdp, cde = open_deeplink("?start=2026-12-04&delay=2&replay=1")
        cdp.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        assert cdp.input_value("#month-start") == "2026-12-04", cdp.input_value("#month-start")
        # Daily table shows the calendar date beside the day number: day 1 is Dec 4, day 9 is Dec 12.
        cdp.click("#daily-details summary")
        row_heads = cdp.evaluate("[...document.querySelectorAll('#daily-table tbody tr th')].map(th => th.textContent)")
        assert "Dec 4" in row_heads[0], row_heads[:3]        # day 1 is the start date
        assert any("Dec 12" in h for h in row_heads), row_heads[:12]   # day 9 is Dec 12
        # REPLAY LOW caption carries the calendar date for its worst day.
        rl = cdp.inner_text("#s-replay")
        assert "Dec" in rl or any("Dec" in cdp.inner_text(s) for s in ("#message", "#balance-note")), rl
        assert not cde, cde
        cdp.close()
        # An invalid start is ignored and named, and leaves the input empty.
        cdi, cdie = open_deeplink("?start=2026-13-40")
        cdi.wait_for_function("document.querySelector('#deeplink-notice') && document.querySelector('#deeplink-notice').textContent.includes('start=2026-13-40')", timeout=10000)
        assert cdi.input_value("#month-start") == "", cdi.input_value("#month-start")
        assert not cdie, cdie
        cdi.close()
        print("Calendar dates: ?start=2026-12-04 shows day 1 (Dec 4) and day 9 (Dec 12); invalid start=2026-13-40 ignored and named")

        # --- Session 10: ghost bored copy respects the delay (Requirement 6.30) ---
        gb = b.new_page(viewport={"width": 1280, "height": 900})
        gb.goto(url + "#fast"); gb.click("#start", timeout=120000); gb.wait_for_selector("body[data-ready='1']")
        # Delay 0, nothing short: the original sentence.
        gb.click("[data-delay='0']")
        gb.fill("#start-bal", "5000.00"); gb.press("#start-bal", "Tab"); gb.wait_for_timeout(500)
        assert gb.inner_text("#message").strip() == "Nothing dips below zero. The ghost is bored. Try Ghost Mode to see a late paycheck.", gb.inner_text("#message")
        # Ghost +3 on, still nothing short: the sentence names the delay instead.
        gb.click("[data-delay='3']"); gb.wait_for_timeout(500)
        assert gb.inner_text("#message").strip() == "Nothing dips below zero, even with the paycheck 3 days late. The ghost is bored.", gb.inner_text("#message")
        gb.close()
        print("Ghost bored copy: delay 0 keeps the original sentence, delay +3 names the 3-day delay")

        # --- Session 9: cushion line on the chart (Requirement 9.7) ---
        cp = b.new_page(viewport={"width": 1280, "height": 900})
        cp.goto(url + "#fast"); cp.click("#start", timeout=120000); cp.wait_for_selector("body[data-ready='1']")
        cp.click("[data-delay='2']")
        cp.wait_for_function("document.querySelector('#chart svg') !== null")
        # At $0 there is no cushion line.
        cp.select_option("#buffer", "0.00")
        cp.wait_for_timeout(400)
        assert "CUSHION" not in cp.inner_html("#chart"), "a cushion line was drawn at $0"
        # At $100 the chart carries a dashed line labelled CUSHION $100.
        cp.select_option("#buffer", "100.00")
        cp.wait_for_timeout(400)
        cp.wait_for_function("document.querySelector('#chart').innerHTML.includes('CUSHION')", timeout=10000)
        chart = cp.inner_html("#chart")
        assert "CUSHION $100" in chart, chart
        cp.close()
        print("Cushion line: absent at $0, drawn as CUSHION $100 at a $100 cushion")

        # --- Session 9: REPLAY LOW coloured by the cushion (Requirement 9.8) ---
        wp9 = b.new_page(viewport={"width": 1280, "height": 900})
        wp9.goto(url + "#fast"); wp9.click("#start", timeout=120000); wp9.wait_for_selector("body[data-ready='1']")
        wp9.click("[data-delay='2']")
        wp9.select_option("#buffer", "100.00")
        wp9.wait_for_timeout(400)
        wp9.click("#btn-replay")
        wp9.wait_for_function("document.querySelector('#s-replay b').textContent.trim() === '$65.00'", timeout=10000)
        # REPLAY LOW is $65.00, at or above zero, but below the $100 cushion, so it is NOT the success colour.
        rc = wp9.evaluate("(() => { const b = document.querySelector('#s-replay b'); const c = getComputedStyle(b).color; return {text: b.textContent.trim(), neg: b.classList.contains('neg'), pos: b.classList.contains('pos'), color: c}; })()")
        assert rc["text"] == "$65.00", rc
        assert not rc["pos"], f"REPLAY LOW $65.00 must not use the success (pos) colour below the cushion: {rc}"
        # The replay line in the SVG must not use the success colour (#72E0B4) when below the cushion.
        used_success = wp9.evaluate("""(() => {
            const svg = document.querySelector('#chart svg');
            return [...svg.querySelectorAll('path')].some(p => (p.getAttribute('stroke') || '').toUpperCase() === '#72E0B4');
        })()""")
        assert not used_success, "the replay line used the success colour while below the cushion"
        wp9.close()
        print("REPLAY LOW below the cushion: $65.00 shown in the warning colour, not success")

        # --- Session 9: invalid field marking (Requirement 6.25) ---
        iv = b.new_page(viewport={"width": 1280, "height": 900})
        iv.goto(url + "#fast"); iv.click("#start", timeout=120000); iv.wait_for_selector("body[data-ready='1']")
        pick_sample(iv)
        iv.wait_for_selector("body[data-ready='1']")

        def set_field(sel, value):
            el = iv.locator(sel)
            el.click(); el.press("Control+a"); el.fill(value); el.dispatch_event("change")

        def outline_px(sel):
            return iv.evaluate(
                "sel => { const el = document.querySelector(sel); const s = getComputedStyle(el);"
                " return parseFloat(s.outlineWidth) || parseFloat(s.borderWidth) || 0; }",
                sel,
            )

        def invalid_check(label, sel, bad, good):
            set_field(sel, bad)
            iv.wait_for_function("s => { const el = document.querySelector(s); return el && el.getAttribute('aria-invalid') === 'true'; }", arg=sel, timeout=10000)
            assert iv.get_attribute(sel, "aria-describedby"), f"{label}: aria-describedby missing"
            msg_id = iv.get_attribute(sel, "aria-describedby")
            assert "Check the red box" not in iv.inner_text(f"#{msg_id}"), f"{label}: message still the generic 'Check the red box'"
            assert iv.inner_text(f"#{msg_id}").strip(), f"{label}: empty field error message"
            assert outline_px(sel) >= 2, f"{label}: outline under 2px ({outline_px(sel)})"
            set_field(sel, good)
            iv.wait_for_function("s => { const el = document.querySelector(s); return el && el.getAttribute('aria-invalid') !== 'true'; }", arg=sel, timeout=10000)
            print(f"invalid field {label}: aria-invalid set and cleared, outline >= 2px")

        invalid_check("register amount", '#rows tr:first-child input[data-f="amount"]', "abc", "-350.00")
        invalid_check("day out of range", '#rows tr:first-child input[data-f="day"]', "45", "2")
        invalid_check("empty description", '#rows tr:first-child input[data-f="label"]', "", "Rent share")
        invalid_check("starting balance", "#start-bal", "abc", "540.00")
        # axe over the invalid-field state.
        set_field('#rows tr:first-child input[data-f="amount"]', "abc")
        iv.wait_for_selector('#rows tr:first-child input[aria-invalid="true"]')
        axe_state(iv, "invalid field (aria-invalid)")
        iv.close()

        # --- Session 9: RETRY warning at the top of the Timeline panel (Requirement 6.26) ---
        rp = b.new_page(auto_yes=False, viewport={"width": 1024, "height": 768})
        rp_errors = []
        rp.on("pageerror", lambda e: rp_errors.append(str(e)))
        _rserved = {"n": 0}

        def route_sample9(route):
            if "sample.json" in route.request.url and _rserved["n"] == 0:
                _rserved["n"] += 1
                route.fulfill(status=503, body="service unavailable")
            else:
                route.continue_()

        rp.route("**/sample.json*", route_sample9)
        rp.goto(url + "#fast")
        rp.click("#start", timeout=120000)
        rp.wait_for_selector("body[data-ready='1']")
        rp.wait_for_selector("#sample-warning", timeout=10000)
        # The warning sits inside the Timeline panel, before the register and chart, and its top is on screen.
        in_play = rp.evaluate("!!document.querySelector('section.play #sample-warning')")
        assert in_play, "the RETRY warning is not inside the Timeline panel"
        wtop = rp.evaluate("document.querySelector('#sample-warning').getBoundingClientRect().top")
        assert 0 <= wtop < 768, f"the RETRY warning top is not within the first 768px ({wtop})"
        # Focus is not stolen by the warning.
        focused_in_warning = rp.evaluate("!!(document.activeElement && document.activeElement.closest('#sample-warning'))")
        assert not focused_in_warning, "focus was moved into the RETRY warning"
        # RETRY still loads the sample.
        rp.click("#sample-retry")
        rp.wait_for_function("document.querySelector('#s-on b').textContent.trim() === '-$85.00'", timeout=10000)
        assert rp.locator("#sample-warning").count() == 0, "the warning should clear after a successful RETRY"
        assert not rp_errors, rp_errors
        rp.close()
        print("RETRY warning: top of the Timeline panel, within the first 768px at 1024x768, focus kept, RETRY recovers the sample")

        # ===== Session 11 reviewer fixes (Build 16) =====

        # --- item 1: skip link not over the title on a deep link (Requirement 6.33) ---
        sl = b.new_page(viewport={"width": 1366, "height": 768})
        sl.goto(url + "?delay=2&replay=1#fast")
        sl.wait_for_selector("body[data-ready='1']", timeout=120000)
        skip = sl.evaluate("""() => {
            const el = document.getElementById('skip');
            const r = el.getBoundingClientRect();
            const h1 = document.querySelector('h1.title').getBoundingClientRect();
            const overlaps = r.left < h1.right && h1.left < r.right && r.top < h1.bottom && h1.top < r.bottom;
            return {top: r.top, w: r.width, h: r.height, overlaps, active: document.activeElement.tagName};
        }""")
        assert skip["top"] < 0 or skip["w"] == 0 or skip["h"] == 0, f"skip link is visible on a deep link: {skip}"
        assert not skip["overlaps"], f"skip link overlaps the title on a deep link: {skip}"
        sl.close()
        print("Deep link skip link: off-screen and not over the title at 1366x768")

        # --- item 2: verdict scrolled into view at every width after REPLAY and after replay=1 (Requirement 6.34) ---
        def result_in_view(pg):
            return pg.evaluate("""() => {
                const v = document.querySelector('#result #verdict').getBoundingClientRect();
                return v.top >= 0 && v.bottom <= window.innerHeight;
            }""")

        for w, h in ((1024, 768), (1280, 720), (1366, 768), (1440, 900), (1536, 864)):
            # After pressing REPLAY.
            rp2 = b.new_page(viewport={"width": w, "height": h})
            rp2.goto(url + "#fast")
            rp2.click("#start", timeout=120000)
            rp2.wait_for_selector("body[data-ready='1']")
            rp2.click("[data-delay='2']")
            rp2.click("#btn-replay")
            rp2.wait_for_function("document.querySelector('#s-replay b').textContent.trim() !== '--'", timeout=10000)
            rp2.wait_for_timeout(300)
            assert result_in_view(rp2), f"{w}x{h}: verdict not in view after REPLAY"
            rp2.close()
            # After a replay=1 deep link.
            dl2 = b.new_page(viewport={"width": w, "height": h})
            dl2.goto(url + "?delay=2&replay=1#fast")
            dl2.wait_for_selector("body[data-ready='1']", timeout=120000)
            dl2.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
            dl2.wait_for_timeout(300)
            assert result_in_view(dl2), f"{w}x{h}: verdict not in view after ?delay=2&replay=1"
            dl2.close()
            print(f"verdict in view after REPLAY and after ?delay=2&replay=1 at {w}x{h}")

        # --- item 3: a deep link does not wipe the save slot (Requirement 6.35) ---
        # One shared browser context so localStorage persists across the save, the deep link and the reload.
        ss_ctx = b.new_context(viewport={"width": 1280, "height": 900})
        ss = ss_ctx.new_page()
        ss.add_locator_handler(ss.locator("#confirm-yes"), lambda: ss.click("#confirm-yes"))
        ss.goto(url + "#fast")
        ss.click("#start", timeout=120000)
        ss.wait_for_selector("body[data-ready='1']")
        # Build a month with 8 rows and start 999.00, keep a save slot, and let it store.
        saved_sc = {
            "name": "Saved month", "start_balance": "999.00", "horizon_days": 30, "ghost_delay_days": 0,
            "transactions": [{"id": f"r{i}", "label": f"Bill {i}", "amount": "-10.00", "day": i + 1, "kind": "fixed"} for i in range(7)]
                            + [{"id": "pay", "label": "Paycheck", "amount": "500.00", "day": 15, "kind": "income", "delayable": True}],
        }
        ss.check("#slot")
        ss.evaluate("sc => window.__payday.load(sc)", saved_sc)
        ss.wait_for_timeout(300)
        # Force a save (a real user action), then read the stored slot.
        ss.evaluate("() => { window.__payday.state.deepActive = false; window.__payday.refresh(); }")
        ss.wait_for_timeout(200)
        stored_before = ss.evaluate("() => localStorage.getItem('payday-replay-slot')")
        assert stored_before and "999.00" in stored_before and '"r6"' in stored_before, stored_before
        ss.close()
        # Open a deep link in the same context (shares localStorage): it must not overwrite the slot.
        dlk = ss_ctx.new_page()
        dlk.add_locator_handler(dlk.locator("#confirm-yes"), lambda: dlk.click("#confirm-yes"))
        dlk.goto(url + "?delay=2&replay=1#fast")
        dlk.wait_for_selector("body[data-ready='1']", timeout=120000)
        dlk.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        dlk.wait_for_timeout(400)
        stored_after = dlk.evaluate("() => localStorage.getItem('payday-replay-slot')")
        assert stored_after == stored_before, f"deep link overwrote the save slot:\n{stored_before}\n--- became ---\n{stored_after}"
        # A notice says the saved month is still kept.
        notice = dlk.inner_text("#result")
        assert "Your saved month is still kept" in notice, notice
        dlk.close()
        # Reload with no query: the saved month comes back unchanged.
        rel = ss_ctx.new_page()
        rel.add_locator_handler(rel.locator("#confirm-yes"), lambda: rel.click("#confirm-yes"))
        rel.goto(url + "#fast")
        rel.click("#start", timeout=120000)
        rel.wait_for_selector("body[data-ready='1']")
        rel.wait_for_timeout(300)
        back = rel.evaluate("() => window.__payday.state.scenario")
        assert back["start_balance"] == "999.00" and len(back["transactions"]) == 8, back
        assert back["name"] == "Saved month", back
        rel.close()
        ss_ctx.close()
        print("Deep link keeps the save slot: 8 rows and 999.00 survive a deep link and a plain reload")

        # --- item 4: four-digit amounts fit the tile across all seven samples (Requirement 6.36) ---
        samples = ["demo", "student", "hourly-worker", "freelancer", "multiple-paychecks", "bills-exceed-funds", "deposit-outside-window"]
        for w in (320, 360, 375, 390, 768, 1024, 1366):
            amp = b.new_page(viewport={"width": w, "height": 900})
            amp.goto(url + "#fast")
            amp.click("#start", timeout=120000)
            amp.wait_for_selector("body[data-ready='1']")
            for sid in samples:
                pick_sample(amp, sid)
                accept_if_asked(amp)
                amp.wait_for_timeout(250)
                # Try a REPLAY where it is possible (a flexible row and a valid register).
                can_replay = amp.evaluate("() => !document.getElementById('btn-replay').disabled")
                if can_replay:
                    amp.click("#btn-replay")
                    amp.wait_for_timeout(250)
                bad = amp.evaluate(
                    """() => [...document.querySelectorAll('.score')].map(c => {
                        const b = c.querySelector('b');
                        const cs = getComputedStyle(b);
                        const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.2;
                        const cc = getComputedStyle(c);
                        const inner = c.clientWidth - parseFloat(cc.paddingLeft) - parseFloat(cc.paddingRight);
                        return {id: c.id, text: b.textContent,
                                multiline: b.offsetHeight > 1.5 * lh,
                                overflow: b.scrollWidth > inner + 1,
                                nowrap: cs.whiteSpace === 'nowrap'};
                    }).filter(a => a.text !== '--' && (a.multiline || a.overflow || !a.nowrap))"""
                )
                assert not bad, f"{w}px sample {sid}: score amount wraps or overflows {bad}"
            amp.close()
            print(f"score amounts fit all seven samples at {w}px")

        # --- item 5: no chart <text> is clipped by the SVG at any width (Requirement 6.37) ---
        for w in (320, 360, 375, 390, 768, 1024, 1366):
            cc = b.new_page(viewport={"width": w, "height": 900})
            cc.goto(url + "#fast")
            cc.click("#start", timeout=120000)
            cc.wait_for_selector("body[data-ready='1']")
            cc.click("[data-delay='2']")
            cc.wait_for_function("document.querySelector('#chart svg') !== null")
            cc.wait_for_timeout(200)
            clipped = cc.evaluate(
                """() => {
                    const svg = document.querySelector('#chart svg');
                    const s = svg.getBoundingClientRect();
                    return [...svg.querySelectorAll('text')].map(t => {
                        const r = t.getBoundingClientRect();
                        return {txt: t.textContent.trim(),
                                clipped: r.left < s.left - 0.5 || r.right > s.right + 0.5};
                    }).filter(o => o.clipped);
                }"""
            )
            assert not clipped, f"{w}px: chart text clipped by the SVG {clipped}"
            cc.close()
            print(f"chart labels inside the SVG box at {w}px")

        # --- item 6: cushion honoured before REPLAY in Ghost Mode (Requirement 9.9) ---
        cvp = b.new_page(viewport={"width": 1280, "height": 900})
        cvp.goto(url + "?buffer=100&delay=2#fast")
        cvp.wait_for_selector("body[data-ready='1']", timeout=120000)
        cvp.wait_for_timeout(400)
        assert cvp.input_value("#buffer") == "100.00", cvp.input_value("#buffer")
        # Raise the start so the ghost low is $70.00: above zero but below the $100 cushion.
        cvp.fill("#start-bal", "740.00"); cvp.press("#start-bal", "Tab")
        cvp.wait_for_function("document.querySelector('#s-ghost b').textContent.trim() === '$70.00'", timeout=10000)
        # Before any REPLAY the verdict must not be the green LOOKING SAFE; it names the cushion.
        vinfo = cvp.evaluate("""() => {
            const v = document.querySelector('#verdict');
            const g = document.querySelector('#s-ghost b');
            return {verdict: v.textContent.trim(), cls: v.className,
                    message: document.querySelector('#message').textContent.trim(),
                    ghostGreen: g.classList.contains('pos')};
        }""")
        assert vinfo["verdict"] != "LOOKING SAFE... FOR NOW", f"cushion ignored before REPLAY: {vinfo}"
        assert "clear" not in vinfo["cls"], f"cushion ignored before REPLAY (still green): {vinfo}"
        assert "cushion" in vinfo["message"].lower() or "cushion" in vinfo["verdict"].lower(), vinfo
        assert not vinfo["ghostGreen"], f"GHOST LOW $70.00 under the cushion must not be green: {vinfo}"
        cvp.close()
        print("Cushion before REPLAY: Ghost +2, GHOST LOW $70.00 under a $100 cushion warns, not LOOKING SAFE and not green")

        # --- item 7: cushion caption names the timeline that holds the low (Requirement 9.10) ---
        cap = b.new_page(viewport={"width": 1280, "height": 900})
        cap.goto(url + "?buffer=100&delay=2&replay=1#fast")
        cap.wait_for_selector("body[data-ready='1']", timeout=120000)
        cap.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
        cap.wait_for_timeout(200)
        bncap = cap.inner_text("#balance-note")
        assert "$65.00" in bncap and "day 9" in bncap, bncap
        assert "the late-paycheck timeline, 2 days late" in bncap, bncap
        assert "$110.00" not in bncap, bncap  # the on-time low must not be labelled as the shortfall low
        cap.close()
        print("Cushion caption: names the late-paycheck timeline (2 days late) with $65.00 on day 9")

        # --- item 8: invalid-field focus ring and real error text (Requirement 6.38) ---
        ife = b.new_page(viewport={"width": 1280, "height": 900})
        ife.goto(url + "#fast"); ife.click("#start", timeout=120000); ife.wait_for_selector("body[data-ready='1']")
        pick_sample(ife); accept_if_asked(ife); ife.wait_for_selector("body[data-ready='1']")
        amt_sel = '#rows tr:first-child input[data-f="amount"]'
        el = ife.locator(amt_sel)
        el.click(); el.press("Control+a"); el.fill("12.345"); el.dispatch_event("change")
        ife.wait_for_function("s => { const el = document.querySelector(s); return el && el.getAttribute('aria-invalid') === 'true'; }", arg=amt_sel, timeout=10000)
        msg_id = ife.get_attribute(amt_sel, "aria-describedby")
        assert msg_id, "invalid amount: aria-describedby missing"
        desc = ife.inner_text(f"#{msg_id}")
        assert "Check the red box" not in desc, f"field description still generic: {desc!r}"
        assert "2 decimal" in desc.lower() or "12.34" in desc, f"field description is not the real error: {desc!r}"
        # With focus on the invalid field, the gold focus ring survives alongside the red cue.
        el.focus()
        fr = ife.evaluate(
            "s => { const el = document.querySelector(s); const cs = getComputedStyle(el);"
            " return {outline: cs.outlineColor, outlineW: cs.outlineWidth, shadow: cs.boxShadow}; }",
            amt_sel,
        )
        # Gold ring (gold outline) stays; a red box-shadow is the second cue.
        assert fr["outlineW"] and float(fr["outlineW"].replace("px", "")) >= 2, fr
        assert fr["shadow"] and fr["shadow"] != "none", f"no second (box-shadow) cue on the invalid focused field: {fr}"
        ife.wait_for_selector(f'{amt_sel}[aria-invalid="true"]')
        axe_state(ife, "invalid field focus (real error)")
        ife.close()
        print("Invalid-field focus: gold ring kept, red box-shadow second cue, real error text shown")

        # --- item 9: evidence dialog opens scrolled to its top (Requirement 6.39) ---
        for w, h in ((1024, 768), (390, 844)):
            ev = b.new_page(viewport={"width": w, "height": h})
            ev.goto(url + "#fast"); ev.click("#start", timeout=120000); ev.wait_for_selector("body[data-ready='1']")
            ev.eval_on_selector("#evidence-open", "el => el.scrollIntoView()")
            ev.click("#evidence-open")
            ev.wait_for_selector("#evidence-dialog[open]", timeout=10000)
            ev.wait_for_timeout(200)
            top = ev.evaluate("() => document.getElementById('evidence-dialog').scrollTop")
            assert top == 0, f"{w}x{h}: evidence dialog opened scrolled {top}px down"
            focused_h = ev.evaluate("() => document.activeElement && document.activeElement.id === 'evidence-h'")
            assert focused_h, f"{w}x{h}: evidence dialog did not focus its heading"
            ev.close()
            print(f"evidence dialog opens at scrollTop 0 and focuses its heading at {w}x{h}")

        # --- item 10: tab order follows reading order, Timeline before register (Requirement 6.40) ---
        for w, h in ((1024, 768), (390, 844)):
            to = b.new_page(viewport={"width": w, "height": h})
            to.goto(url + "#fast"); to.click("#start", timeout=120000); to.wait_for_selector("body[data-ready='1']")
            order = to.evaluate(
                """() => {
                    const focusable = [...document.querySelectorAll(
                        'main input, main select, main button, main a[href], main [tabindex]:not([tabindex="-1"])')]
                        .filter(el => !el.disabled && el.offsetParent !== null);
                    const play = document.querySelector('section.play');
                    const reg = document.querySelector('section.register');
                    const firstPlay = focusable.find(el => play.contains(el));
                    const firstReg = focusable.find(el => reg.contains(el) && (el.tagName === 'INPUT' || el.tagName === 'SELECT'));
                    const i = el => focusable.indexOf(el);
                    return {playIdx: i(firstPlay), regIdx: i(firstReg),
                            playOk: !!firstPlay, regOk: !!firstReg};
                }"""
            )
            assert order["playOk"] and order["regOk"], f"{w}x{h}: could not find the controls {order}"
            assert order["playIdx"] < order["regIdx"], (
                f"{w}x{h}: Timeline control comes after the register in tab order {order}"
            )
            to.close()
            print(f"tab order: Timeline control before the first register input at {w}x{h}")

        # --- item 11: small items (Requirement 6.41) ---
        si = b.new_page(viewport={"width": 1280, "height": 900})
        si.goto(url + "#fast"); si.click("#start", timeout=120000); si.wait_for_selector("body[data-ready='1']")
        # The footer judges.html link is stamped ?v=18.
        jl = si.get_attribute("footer a[href*='judges.html']", "href")
        assert jl and "?v=18" in jl, f"footer judges.html link not stamped: {jl}"
        # Field border contrast at least 3:1 against the panel.
        contrast = si.evaluate(
            """() => {
                const parse = c => c.match(/\\d+/g).slice(0,3).map(Number);
                const lin = v => { v /= 255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); };
                const lum = ([r,g,b]) => 0.2126*lin(r) + 0.7152*lin(g) + 0.0722*lin(b);
                const inp = document.querySelector('#start-bal');
                const panel = inp.closest('.panel');
                const bc = parse(getComputedStyle(inp).borderTopColor);
                const pb = parse(getComputedStyle(panel).backgroundColor);
                const l1 = lum(bc) + 0.05, l2 = lum(pb) + 0.05;
                return (Math.max(l1,l2) / Math.min(l1,l2));
            }"""
        )
        assert contrast >= 3.0, f"field border contrast against the panel is {contrast:.2f}:1, under 3:1"
        si.close()
        print(f"Small items: footer judges.html stamped ?v=18, field border contrast {contrast:.2f}:1")
        # RETRY warning role="alert" is checked on a page where the sample actually fails.
        ra = b.new_page(auto_yes=False, viewport={"width": 1024, "height": 768})
        _raserved = {"n": 0}

        def route_sample_ra(route):
            if "sample.json" in route.request.url and _raserved["n"] == 0:
                _raserved["n"] += 1
                route.fulfill(status=503, body="service unavailable")
            else:
                route.continue_()

        ra.route("**/sample.json*", route_sample_ra)
        ra.goto(url + "#fast"); ra.click("#start", timeout=120000); ra.wait_for_selector("body[data-ready='1']")
        ra.wait_for_selector("#sample-warning", timeout=10000)
        role = ra.get_attribute("#sample-warning", "role")
        assert role == "alert", f"RETRY warning role is {role!r}, expected 'alert'"
        ra.close()
        print("Small items: RETRY warning has role=alert")

        # ================= Session 14: review fixes =================

        # --- 6.49: controls row keeps REWIND and REPLAY on one row, COPY SHARE LINK on its own,
        # no clip, no overlap, bar no taller than 140px, after PRESS START. ---
        def controls_measure(pg):
            return pg.evaluate(r"""() => {
                const rewind = document.getElementById('btn-rewind');
                const replay = document.getElementById('btn-replay');
                const share = document.getElementById('btn-share');
                const bar = document.querySelector('.play .controls');
                const cs = (el) => getComputedStyle(el);
                const rr = rewind.getBoundingClientRect(), rp = replay.getBoundingClientRect(), rs = share.getBoundingClientRect();
                const inside = (btn) => { const b = btn.getBoundingClientRect();
                    return [...btn.querySelectorAll('img')].every(k => { const r = k.getBoundingClientRect();
                        return r.left >= b.left - 0.5 && r.right <= b.right + 0.5 && r.top >= b.top - 0.5 && r.bottom <= b.bottom + 0.5; }); };
                return {
                    rewindNowrap: cs(rewind).whiteSpace === 'nowrap', replayNowrap: cs(replay).whiteSpace === 'nowrap',
                    rewindClip: rewind.scrollWidth - rewind.clientWidth, replayClip: replay.scrollWidth - replay.clientWidth,
                    overlap: rr.right > rp.left + 0.5 && rp.right > rr.left + 0.5,
                    rewindInside: inside(rewind), replayInside: inside(replay),
                    shareBelowReplay: rs.top >= rp.bottom - 0.5, barHeight: Math.round(bar.getBoundingClientRect().height),
                };
            }""")

        for w, h in ((320, 568), (375, 667), (390, 844), (1024, 768), (1366, 768), (1440, 900)):
            cw = b.new_page(viewport={"width": w, "height": h})
            cw.goto(url + "#fast")
            cw.click("#start", timeout=120000)
            cw.wait_for_selector("body[data-ready='1']")
            cw.wait_for_timeout(100)
            m = controls_measure(cw)
            assert m["rewindNowrap"] and m["replayNowrap"], f"{w}x{h}: big button label can wrap: {m}"
            assert m["rewindClip"] <= 0 and m["replayClip"] <= 0, f"{w}x{h}: a big button is clipped: {m}"
            assert not m["overlap"], f"{w}x{h}: REWIND and REPLAY overlap: {m}"
            assert m["rewindInside"] and m["replayInside"], f"{w}x{h}: button content outside its box: {m}"
            assert m["shareBelowReplay"], f"{w}x{h}: COPY SHARE LINK is not on its own row below REPLAY: {m}"
            assert m["barHeight"] <= 140, f"{w}x{h}: controls bar is {m['barHeight']}px, over 140px"
            cw.close()
        print("Controls row: REWIND and REPLAY share one row (no clip, no overlap), COPY SHARE LINK on its own row, bar <=140px, at six widths")

        # --- 6.50: the whole verdict headline stays in view for tall results, at the eight viewports,
        # for REPLAY CLEAR and NO SAFE REPLAY, after a replay=1 deep link and after pressing REPLAY. ---
        def verdict_in_view(pg):
            return pg.evaluate("""() => {
                const v = document.querySelector('#result #verdict').getBoundingClientRect();
                return v.top >= 0 && v.bottom <= window.innerHeight;
            }""")

        verdict_viewports = ((320, 568), (320, 640), (360, 640), (375, 553), (390, 664), (390, 844), (1024, 768), (1366, 768))
        for query, verdict in (("?delay=2&replay=1", "REPLAY CLEAR"),
                               ("?delay=3&replay=1", "NO SAFE REPLAY"),
                               ("?sample=bills-exceed-funds&replay=1", None)):
            for w, h in verdict_viewports:
                vp = b.new_page(viewport={"width": w, "height": h})
                vp.goto(url + query + "#fast")
                vp.wait_for_selector("body[data-ready='1']", timeout=120000)
                vp.wait_for_function("document.querySelector('#verdict') && document.querySelector('#verdict').textContent.trim().length > 0", timeout=15000)
                if verdict:
                    vp.wait_for_function(f"document.querySelector('#verdict').textContent.trim() === {json.dumps(verdict)}", timeout=10000)
                vp.wait_for_timeout(300)
                assert verdict_in_view(vp), f"{query} at {w}x{h}: verdict headline not fully in view"
                vp.close()
        # After pressing +3 then REPLAY at two small heights (NO SAFE REPLAY, a tall box).
        for w, h in ((320, 640), (375, 553)):
            pr3 = b.new_page(viewport={"width": w, "height": h})
            pr3.goto(url + "#fast")
            pr3.click("#start", timeout=120000)
            pr3.wait_for_selector("body[data-ready='1']")
            pr3.click("[data-delay='3']")
            pr3.click("#btn-replay")
            pr3.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'NO SAFE REPLAY'", timeout=10000)
            pr3.wait_for_timeout(300)
            assert verdict_in_view(pr3), f"+3 REPLAY at {w}x{h}: verdict headline not fully in view"
            pr3.close()
        print("Verdict in view: the whole headline stays on screen for REPLAY CLEAR and NO SAFE REPLAY at eight viewports and after +3 REPLAY")

        # --- 10.15, 10.16: the save slot is held for the whole visit after a deep link. ---
        held_ctx = b.new_context(viewport={"width": 1280, "height": 900})
        hp = held_ctx.new_page()
        hp.add_locator_handler(hp.locator("#confirm-yes"), lambda: hp.click("#confirm-yes"))
        hp.goto(url + "#fast")
        hp.click("#start", timeout=120000)
        hp.wait_for_selector("body[data-ready='1']")
        saved_sc = {
            "name": "Held month", "start_balance": "888.00", "horizon_days": 30, "ghost_delay_days": 0,
            "transactions": [{"id": f"r{i}", "label": f"Bill {i}", "amount": "-10.00", "day": i + 1, "kind": "fixed"} for i in range(6)]
                            + [{"id": "pay", "label": "Paycheck", "amount": "500.00", "day": 15, "kind": "income", "delayable": True}],
        }
        hp.check("#slot")
        hp.evaluate("sc => window.__payday.load(sc)", saved_sc)
        hp.wait_for_timeout(200)
        hp.evaluate("() => { window.__payday.state.deepActive = false; window.__payday.refresh(); }")
        hp.wait_for_timeout(200)
        held_stored = hp.evaluate("() => localStorage.getItem('payday-replay-slot')")
        assert held_stored and "888.00" in held_stored, held_stored
        hp.close()
        # Open a deep link over the held slot; the box is unticked and the notice says it is kept.
        dh = held_ctx.new_page()
        dh.goto(url + "?delay=2&replay=1#fast")
        dh.wait_for_selector("body[data-ready='1']", timeout=120000)
        dh.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        dh.wait_for_timeout(300)
        assert dh.is_checked("#slot") is False, "save-slot box should be unticked while held"
        notice = dh.inner_text("#result")
        assert "Your saved month is still kept" in notice and "Tick the box to replace it" in notice, notice
        # Press +3, REPLAY and change the cushion: the first gesture must not clear the hold.
        dh.click("[data-delay='3']")
        dh.click("#btn-replay")
        dh.wait_for_timeout(200)
        dh.select_option("#buffer", "100.00")
        dh.wait_for_timeout(300)
        after_actions = dh.evaluate("() => localStorage.getItem('payday-replay-slot')")
        assert after_actions == held_stored, f"an action after the deep link changed the held slot:\n{held_stored}\n--became--\n{after_actions}"
        dh.close()
        print("Deep link holds the save slot: box unticked, notice names the hold, +3/REPLAY/cushion leave the stored month unchanged")

        # Tick then KEEP MY MONTH: the slot is unchanged and the box unticks. Use a page that does not auto-accept.
        kp = held_ctx.new_page()
        kp.goto(url + "?delay=2&replay=1#fast")
        kp.wait_for_selector("body[data-ready='1']", timeout=120000)
        kp.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        kp.check("#slot")
        kp.wait_for_selector("#confirm-dialog[open]", timeout=5000)
        assert "Replace your saved month" in kp.inner_text("#confirm-dialog"), kp.inner_text("#confirm-dialog")
        kp.click("#confirm-no")   # KEEP MY MONTH
        kp.wait_for_timeout(300)
        assert kp.is_checked("#slot") is False, "box should untick after KEEP MY MONTH"
        kept_stored = kp.evaluate("() => localStorage.getItem('payday-replay-slot')")
        assert kept_stored == held_stored, f"KEEP MY MONTH changed the slot:\n{held_stored}\n--became--\n{kept_stored}"
        kp.close()
        # Plain reload after the KEEP path brings the saved month back.
        kr = held_ctx.new_page()
        kr.goto(url + "#fast")
        kr.click("#start", timeout=120000)
        kr.wait_for_selector("body[data-ready='1']")
        kr.wait_for_timeout(300)
        back = kr.evaluate("() => window.__payday.state.scenario")
        assert back["start_balance"] == "888.00" and back["name"] == "Held month", back
        kr.close()
        print("Deep link + KEEP MY MONTH: the saved month is unchanged, the box unticks, and a plain reload brings it back")

        # Tick then REPLACE IT: the slot holds the linked month and the hold ends.
        rpl = held_ctx.new_page()
        rpl.goto(url + "?delay=2&replay=1#fast")
        rpl.wait_for_selector("body[data-ready='1']", timeout=120000)
        rpl.wait_for_function("document.querySelector('#verdict').textContent.trim() === 'REPLAY CLEAR'", timeout=10000)
        rpl.check("#slot")
        rpl.wait_for_selector("#confirm-dialog[open]", timeout=5000)
        rpl.click("#confirm-yes")   # REPLACE IT
        rpl.wait_for_timeout(300)
        replaced = rpl.evaluate("() => localStorage.getItem('payday-replay-slot')")
        assert replaced and replaced != held_stored, "REPLACE IT should write the linked month to the slot"
        assert "888.00" not in replaced, f"the held month should be gone after REPLACE IT: {replaced}"
        rpl.close()
        held_ctx.close()
        print("Deep link + REPLACE IT: the linked month replaces the saved slot and the hold ends")

        # --- 10.17: the share link names the sample on screen when its rows are unchanged. ---
        sh14, sh14_errs = open_deeplink("?sample=freelancer&replay=1")
        sh14.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=url.rstrip("/"))
        sh14.wait_for_function("document.querySelector('#verdict') && document.querySelector('#verdict').textContent.trim().length > 0", timeout=15000)
        sh14.click("#btn-share")
        sh14.wait_for_function("document.querySelector('#share-live') && document.querySelector('#share-live').textContent.includes('Link copied')", timeout=5000)
        link = sh14.evaluate("navigator.clipboard.readText()")
        assert "sample=freelancer" in link and "replay=1" in link, link
        assert "not your own rows" not in sh14.inner_text("#share-live"), sh14.inner_text("#share-live")
        assert not sh14_errs, sh14_errs
        # Edit one amount: now the rows differ from the sample, so the sentence appears.
        amt = sh14.locator('#rows input[data-f="amount"]').first
        amt.click(); amt.press("Control+a"); amt.fill("-12.34"); amt.dispatch_event("change")
        sh14.wait_for_timeout(300)
        sh14.click("#btn-share")
        sh14.wait_for_function("document.querySelector('#share-live') && document.querySelector('#share-live').textContent.includes('not your own rows')", timeout=5000)
        sh14.close()
        print("Share link: ?sample=freelancer&replay=1 names sample=freelancer with no rows sentence; editing one amount adds the sentence")

        # --- 7.25: the QIF status line counts skipped records. ---
        import re as _re14
        def qif_status_for(path_text):
            qf = b.new_page(viewport={"width": 1280, "height": 900})
            qf.goto(url + "#fast")
            qf.click("#start", timeout=120000)
            qf.wait_for_selector("body[data-ready='1']")
            qf.click("#btn-bills")
            qf.set_input_files("#bills-file", files={"name": "padded.qif", "mimeType": "application/octet-stream",
                                                     "buffer": path_text.encode("utf-8")})
            qf.wait_for_function("!document.querySelector('#bills-review').classList.contains('hidden') "
                                 "|| document.querySelector('#bills-status').classList.contains('bad')", timeout=60000)
            txt = qf.inner_text("#bills-status")
            qf.close()
            return txt
        padded = (ROOT / "tests" / "fixtures" / "quicken-padded.qif").read_text()
        clean_status = qif_status_for(padded)
        assert "skipped" not in clean_status.lower(), f"clean QIF should have no skipped sentence: {clean_status}"
        # Break one date: 15 records, 1 skipped.
        broken = padded.replace("D9/ 1'26", "Dnot-a-date", 1)
        broken_status = qif_status_for(broken)
        assert "Read 15 QIF records, skipped 1" in broken_status, broken_status
        print("QIF status: clean padded file has no skipped sentence; one broken date reads 'Read 15 QIF records, skipped 1'")

        b.close()


if __name__ == "__main__":
    main()
