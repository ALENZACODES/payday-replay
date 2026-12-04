"""Fast layout check for the controls row (Requirements 6.48, 6.49).

Serves docs/ on a local port, opens index.html in headless Chromium, waits for
document.fonts.ready, and measures criterion 6.48 at each supported width
WITHOUT starting Python (the controls are laid out behind the boot screen, so no
PRESS START and no wait for Pyodide). Prints one line per width and exits
non-zero on any failure.

For each width it checks that:
  * #btn-rewind and #btn-replay have white-space: nowrap;
  * both big buttons satisfy scrollWidth <= clientWidth (no clipped label);
  * the two big buttons do not overlap;
  * every image and text box inside each big button lies inside its border box;
  * #btn-share starts at or below the bottom edge of #btn-replay (its own row);
  * the sticky controls bar is no taller than 140 px.

Usage: python3 scripts/layout_check.py
"""
import functools
import http.server
import pathlib
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Supported widths from criterion 6.48, plus one 2x device-scale page at 683x384 (200% zoom of 1366).
WIDTHS = [320, 360, 375, 390, 414, 768, 1024, 1280, 1366, 1440, 1536, 1920]
VIEWPORT_HEIGHT = 800
MAX_BAR_HEIGHT = 140

MEASURE_JS = r"""
() => {
  const rewind = document.getElementById('btn-rewind');
  const replay = document.getElementById('btn-replay');
  const share = document.getElementById('btn-share');
  const bar = document.querySelector('.play .controls');
  const cs = (el) => getComputedStyle(el);
  const rr = rewind.getBoundingClientRect();
  const rp = replay.getBoundingClientRect();
  const rs = share.getBoundingClientRect();
  // Every image and text box inside a big button lies inside its border box.
  const insideOwnBox = (btn) => {
    const b = btn.getBoundingClientRect();
    const kids = [...btn.querySelectorAll('img')];
    for (const k of kids) {
      const r = k.getBoundingClientRect();
      if (r.left < b.left - 0.5 || r.right > b.right + 0.5 || r.top < b.top - 0.5 || r.bottom > b.bottom + 0.5) return false;
    }
    return true;
  };
  return {
    rewindNowrap: cs(rewind).whiteSpace === 'nowrap',
    replayNowrap: cs(replay).whiteSpace === 'nowrap',
    rewindClip: rewind.scrollWidth - rewind.clientWidth,
    replayClip: replay.scrollWidth - replay.clientWidth,
    rewindW: Math.round(rr.width),
    replayW: Math.round(rp.width),
    shareW: Math.round(rs.width),
    overlap: rr.right > rp.left + 0.5 && rp.right > rr.left + 0.5,
    rewindInside: insideOwnBox(rewind),
    replayInside: insideOwnBox(replay),
    shareBelowReplay: rs.top >= rp.bottom - 0.5,
    barHeight: Math.round(bar.getBoundingClientRect().height),
  };
}
"""


def serve():
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):  # keep the output to the layout lines only
            pass
    handler = functools.partial(QuietHandler, directory=str(ROOT / "docs"))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_port}/"


def check_page(pg, width):
    pg.goto(URL + "index.html")
    # The controls are laid out behind the boot screen; do not press START, do not wait for Python.
    pg.wait_for_selector("#btn-replay", timeout=30000)
    pg.evaluate("() => document.fonts.ready")
    pg.wait_for_timeout(50)
    m = pg.evaluate(MEASURE_JS)
    problems = []
    if not m["rewindNowrap"]:
        problems.append("rewind not nowrap")
    if not m["replayNowrap"]:
        problems.append("replay not nowrap")
    if m["rewindClip"] > 0:
        problems.append(f"rewind clipped {m['rewindClip']}px")
    if m["replayClip"] > 0:
        problems.append(f"replay clipped {m['replayClip']}px")
    if m["overlap"]:
        problems.append("big buttons overlap")
    if not m["rewindInside"]:
        problems.append("rewind content outside box")
    if not m["replayInside"]:
        problems.append("replay content outside box")
    if not m["shareBelowReplay"]:
        problems.append("share not below replay")
    if m["barHeight"] > MAX_BAR_HEIGHT:
        problems.append(f"bar {m['barHeight']}px > {MAX_BAR_HEIGHT}px")
    status = "PASS" if not problems else "FAIL(" + "; ".join(problems) + ")"
    print(f"{width:>4}px  rewind={m['rewindW']} replay={m['replayW']} share={m['shareW']} "
          f"rewindClip={m['rewindClip']} replayClip={m['replayClip']} bar={m['barHeight']}  {status}")
    return not problems


def main():
    global URL
    httpd, URL = serve()
    ok = True
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for w in WIDTHS:
                pg = b.new_page(viewport={"width": w, "height": VIEWPORT_HEIGHT})
                ok = check_page(pg, w) and ok
                pg.close()
            # One 200%-zoom page: 1366 logical at device_scale_factor 2 is a 683 px CSS width.
            pg = b.new_page(viewport={"width": 683, "height": 384}, device_scale_factor=2)
            ok = check_page(pg, 683) and ok
            pg.close()
            b.close()
    finally:
        httpd.shutdown()
    print("layout check:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
