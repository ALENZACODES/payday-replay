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
        assert "4 permitted schedules checked. 2 authorized changes. Same ending balance." == text("#proof")
        page.click("#btn-rewind")
        assert text("#verdict") == "SHORTFALL AHEAD"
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
            page.wait_for_selector("body[data-ready='1']")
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

        b.close()


if __name__ == "__main__":
    main()
