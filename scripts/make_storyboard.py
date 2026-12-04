"""Takes the five storyboard pictures on the judges page from the real app (local docs/ or a URL).

Usage: python scripts/make_storyboard.py [URL]
Saves docs/assets/storyboard/01-payday-is-late.jpg to 05-engineering-evidence.jpg. Every picture is taken by a
browser driving this build, so they match the code in this commit.
"""
import functools
import http.server
import os
import pathlib
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "storyboard"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "docs")))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_port}/"


def save(target, name):
    target.screenshot(path=OUT / name, type="jpeg", quality=82)
    print(name, (OUT / name).stat().st_size, "bytes")


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else serve()
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        pg = b.new_page(viewport={"width": 1280, "height": 800})
        pg.goto(url + "#fast")
        pg.click("#start", timeout=180000)
        pg.wait_for_selector("body[data-ready='1']", timeout=180000)
        pg.wait_for_timeout(500)
        if pg.is_visible("#steps-x"):
            pg.click("#steps-x")
        assert pg.inner_text("#s-ghost b").strip() == "-$130.00"
        pg.locator("#reg-h").scroll_into_view_if_needed()
        save(pg, "01-payday-is-late.jpg")
        panel = pg.locator("#tl-h").locator("xpath=ancestor::section[1]")
        save(panel, "02-ghost-mode.jpg")
        pg.click("#btn-replay"); pg.wait_for_timeout(700)
        assert pg.inner_text("#s-replay b").strip() == "$65.00"
        pg.locator("#result").scroll_into_view_if_needed()
        pg.wait_for_timeout(200)
        save(panel, "03-replay.jpg")
        pg.click("#btn-rewind"); pg.click("#delay-btns [data-delay='3']"); pg.click("#btn-replay"); pg.wait_for_timeout(700)
        assert pg.inner_text("#verdict").strip() == "NO SAFE REPLAY"
        save(pg.locator("#result"), "04-honest-failure.jpg")
        pg.click("#evidence-open"); pg.wait_for_timeout(500)
        save(pg.locator("#evidence-dialog"), "05-engineering-evidence.jpg")
        b.close()


if __name__ == "__main__":
    main()
