"""Takes the current screenshots in media/screens from the real app (local docs/ or a URL).

Usage: python scripts/make_screenshots.py [URL]
Every picture is taken by a browser driving the app, so they always match the code in this commit.
"""
import functools
import http.server
import os
import pathlib
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "media" / "screens"


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "docs")))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{httpd.server_port}/"


def start(pg, url, fast=True):
    pg.goto(url + ("#fast" if fast else ""))
    pg.click("#start", timeout=180000)
    pg.wait_for_selector("body[data-ready='1']", timeout=180000)
    pg.wait_for_timeout(400)


_BOX_JS = "el => { const r = el.getBoundingClientRect(); return {x: r.x, y: r.y, width: r.width, height: r.height}; }"


def assert_in_frame(pg, path):
    """Fail unless the verdict and REPLAY LOW tile lie inside the captured frame.

    Requirement 6.47: 3-replay.png and 4-no-safe-replay.png must show both the
    verdict (#verdict) and the REPLAY LOW tile (#s-replay). This reads their
    bounding boxes and the viewport and raises (so the script exits non-zero)
    when either box is not fully inside the viewport rectangle.
    """
    vp = pg.viewport_size
    if callable(vp):
        vp = vp()
    for sel in ("#verdict", "#s-replay"):
        b = pg.eval_on_selector(sel, _BOX_JS)
        inside = (
            b["x"] >= 0
            and b["y"] >= 0
            and b["x"] + b["width"] <= vp["width"] + 1
            and b["y"] + b["height"] <= vp["height"] + 1
        )
        assert inside, (
            f"{path}: {sel} is outside the captured {vp['width']}x{vp['height']} frame: {b}"
        )


def main():
    from playwright.sync_api import sync_playwright
    url = sys.argv[1] if len(sys.argv) > 1 else serve()
    OUT.mkdir(parents=True, exist_ok=True)
    shots = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        pg = b.new_page(viewport={"width": 1440, "height": 900})
        pg.goto(url)
        pg.wait_for_timeout(2500)
        pg.screenshot(path=OUT / "1-boot.png"); shots.append("1-boot.png")
        start(pg, url)
        pg.screenshot(path=OUT / "2-original-balance.png"); shots.append("2-original-balance.png")
        pg.click("#steps-x")
        pg.click("#btn-replay"); pg.wait_for_timeout(600)
        assert pg.inner_text("#s-replay b").strip() == "$65.00"
        pg.locator("#result").scroll_into_view_if_needed(); pg.wait_for_timeout(200)
        assert_in_frame(pg, "3-replay.png")
        pg.screenshot(path=OUT / "3-replay.png"); shots.append("3-replay.png")
        pg.click("#btn-rewind"); pg.click("[data-delay='3']"); pg.click("#btn-replay"); pg.wait_for_timeout(600)
        assert pg.inner_text("#verdict").strip() == "NO SAFE REPLAY"
        # The NO SAFE REPLAY box (with EXTRA LIFE under it) is taller than 900 px, so put the score tiles at the top.
        pg.evaluate("window.scrollBy(0, document.querySelector('#s-replay').getBoundingClientRect().top - 12)"); pg.wait_for_timeout(200)
        assert_in_frame(pg, "4-no-safe-replay.png")
        pg.screenshot(path=OUT / "4-no-safe-replay.png"); shots.append("4-no-safe-replay.png")
        pg.click("#btn-rewind"); pg.click("[data-delay='2']")
        pg.click("#btn-1986"); pg.wait_for_timeout(300)
        pg.screenshot(path=OUT / "7-1986-view.png"); shots.append("7-1986-view.png")
        pg.click("#btn-1986")
        pg.click("#daily-details summary"); pg.click("#btn-replay"); pg.wait_for_timeout(500)
        pg.locator("#daily-details").scroll_into_view_if_needed()
        pg.screenshot(path=OUT / "8-daily-balance-table.png"); shots.append("8-daily-balance-table.png")
        imp = b.new_page(viewport={"width": 1440, "height": 900})
        start(imp, url)
        imp.click("#btn-bills"); imp.click("#bills-sample")
        imp.wait_for_function("!document.querySelector('#bills-review').classList.contains('hidden')", timeout=60000)
        imp.wait_for_timeout(400)
        imp.screenshot(path=OUT / "5-import-bills.png"); shots.append("5-import-bills.png")
        mob = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        start(mob, url)
        mob.screenshot(path=OUT / "6-mobile.png"); shots.append("6-mobile.png")
        b.close()
    for s in sorted(shots):
        print(s, (OUT / s).stat().st_size, "bytes")


if __name__ == "__main__":
    main()
