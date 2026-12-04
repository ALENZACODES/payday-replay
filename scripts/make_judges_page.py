"""Builds docs/judges.html from JUDGES.md so the two never drift.

Run: python3 scripts/make_judges_page.py (needs the markdown package).

The page is generated, never hand-edited, so the accessibility and stamping
rules live here (Requirements 6.43–6.45):

* every scrollable table wrapper (div.tw) is a focusable region with an
  accessible name and a visible focus ring, so a keyboard user can scroll it
  and axe-core raises no "scrollable region must have keyboard access";
* no empty <th> survives (axe "table header must have text"): an all-empty
  header row becomes a plain body row, a mixed header row keeps the row but
  fills each empty cell with visually-hidden text;
* every local asset and font is stamped ?v=17 and every GitHub repo link is
  pinned to the submission tag below.
"""
import re
import pathlib

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The shared build stamp for every local asset the page loads.
VERSION = "17"
STAMP = f"?v={VERSION}"
# Links are pinned to the submission tag so judges see exactly what was submitted.
TAG = "kiroween-submission-2026-12-04-b17"
REPO = f"https://github.com/ALENZACODES/payday-replay/blob/{TAG}/"
TREE = f"https://github.com/ALENZACODES/payday-replay/tree/{TAG}/"


def _pin_links(md):
    """Rewrite relative markdown links to the pinned repo tag."""
    md = md.replace("](docs/assets/", "](assets/")

    def fix(m):
        url = m.group(2)
        if url.startswith(("http", "#", "assets/", "docs/assets/")):  # on-page pictures
            return m.group(0)
        base = TREE if url.endswith("/") or url in (".kiro", "tests") else REPO
        return f"[{m.group(1)}]({base}{url})"

    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", fix, md)


# A header row (inside <thead>) whose every <th> is empty, captured as a block.
_HEADER_ROW = re.compile(r"<thead>\s*<tr>(.*?)</tr>\s*</thead>", re.S)
_TH = re.compile(r"<th>(.*?)</th>", re.S)


def _fix_table_headers(body):
    """Remove empty <th>: drop all-empty header rows, fill mixed ones.

    An all-empty header row (e.g. the storyboard grid's two blank cells) is
    dropped entirely so the table becomes headerless. A header row with a mix
    of empty and filled cells keeps the row, but each empty <th> is filled with
    visually-hidden real text ("Feature", the row axis of a comparison table),
    so screen readers read a header while the corner still looks empty.
    """

    def on_header(m):
        inner = m.group(1)
        cells = _TH.findall(inner)
        if not cells:
            return m.group(0)
        if all(not c.strip() for c in cells):
            return ""  # whole header row is blank: drop the <thead>

        # Mixed row: fill each empty cell with a visually-hidden label.
        def fill(cell):
            if cell.group(1).strip():
                return cell.group(0)
            return '<th><span class="vh">Feature</span></th>'

        new_inner = _TH.sub(fill, inner)
        return f"<thead>\n<tr>{new_inner}</tr>\n</thead>"

    return _HEADER_ROW.sub(on_header, body)


def _heading_before(body, pos):
    """The text of the nearest <h1>/<h2> heading that opens before pos."""
    last = None
    for m in re.finditer(r"<h[12][^>]*>(.*?)</h[12]>", body[:pos], re.S):
        last = re.sub(r"<[^>]+>", "", m.group(1)).strip()
    return last


def _wrap_tables(body):
    """Wrap each <table> in a focusable, named region with a unique name (Requirements 6.43, 6.51).

    Each region's name comes from the nearest heading before it. When more than one table follows the
    same heading, the first region keeps the heading text and each later one gets the table's position
    appended (e.g. "Resurrection, table 2"), so no two regions share an accessible name and axe-core's
    landmark-unique rule raises no violation.
    """
    out = []
    pos = 0
    n = 0
    seen = {}   # heading text -> how many regions have used it so far
    for m in re.finditer(r"<table>.*?</table>", body, re.S):
        n += 1
        out.append(body[pos:m.start()])
        heading = _heading_before(body, m.start()) or f"Table {n}"
        count = seen.get(heading, 0) + 1
        seen[heading] = count
        label = heading if count == 1 else f"{heading}, table {count}"
        label = label.replace('"', "&quot;")
        out.append(
            f'<div class="tw" tabindex="0" role="region" aria-label="{label}">'
            f"{m.group(0)}</div>"
        )
        pos = m.end()
    out.append(body[pos:])
    return "".join(out)


def build_html():
    """Return the full judges.html as a string (no disk, no network)."""
    md = _pin_links((ROOT / "JUDGES.md").read_text())
    body = markdown.markdown(md, extensions=["tables"])
    body = _fix_table_headers(body)
    body = _wrap_tables(body)
    body = re.sub(r'<a href="(http[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Payday Replay: for the judges</title>
<meta name="description" content="Why Payday Replay should win Kiroween 2026, with a 60 second test and proof links.">
<link rel="icon" href="assets/ghost.svg{STAMP}">
<style>
@font-face {{ font-family: "Press Start 2P"; src: url("fonts/PressStart2P-Regular.ttf{STAMP}") format("truetype"); font-display: swap; }}
@font-face {{ font-family: "VT323"; src: url("fonts/VT323-Regular.ttf{STAMP}") format("truetype"); font-display: swap; }}
body {{ margin: 0; background: #111526; color: #F7EFD6; font-family: "VT323", monospace; font-size: 23px; line-height: 1.35;
  background-image: radial-gradient(#1f2742 1px, transparent 1px); background-size: 16px 16px; }}
main {{ max-width: 860px; margin: 0 auto; padding: 28px 18px 60px; }}
.card {{ background: #1B2338; border: 4px solid #425475; box-shadow: 6px 6px 0 #070A14; padding: 8px 26px 22px; }}
h1 {{ font-family: "Press Start 2P", monospace; font-size: clamp(16px, 4vw, 24px); color: #F9DC89; line-height: 1.5; }}
h2 {{ font-family: "Press Start 2P", monospace; font-size: 14px; color: #72E0B4; margin-top: 30px; letter-spacing: 1px; }}
a {{ color: #72E0B4; }} a:focus-visible {{ outline: 3px solid #F9DC89; outline-offset: 2px; }}
strong {{ color: #F9DC89; }}
li {{ margin: 6px 0; }}
.tw {{ overflow-x: auto; margin: 14px 0; }}
.tw:focus-visible {{ outline: 3px solid #F9DC89; outline-offset: 2px; }}
.vh {{ position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; border: 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 19px; line-height: 1.25; }}
th, td {{ border: 2px solid #425475; padding: 6px 9px; text-align: left; vertical-align: top; }}
th {{ color: #F9DC89; background: #232d47; }}
code {{ font-size: 17px; overflow-wrap: anywhere; }}
img {{ max-width: 100%; height: auto; }}
.story img, td img {{ display: block; width: 100%; height: 180px; object-fit: cover; object-position: top; margin-top: 8px; background: #111526; border: 2px solid #425475; }}
.top {{ display: flex; gap: 14px; align-items: center; margin-bottom: 16px; }}
.top img {{ image-rendering: pixelated; }}
.play {{ display: inline-block; font-family: "Press Start 2P", monospace; font-size: 13px; background: #1f6e52; color: #F7EFD6; padding: 14px 18px;
  text-decoration: none; box-shadow: inset -4px -4px 0 #145a40, inset 4px 4px 0 #8cf5a6; }}
</style></head>
<body><main>
<div class="top"><img src="assets/ghost.svg{STAMP}" width="56" height="56" alt=""><a class="play" href="./{STAMP}">PLAY PAYDAY REPLAY</a></div>
<div class="card">
{body}
</div>
<p>MIT licensed. Made by John Khan in Toronto, Ontario. <a href="https://github.com/ALENZACODES/payday-replay">Source on GitHub</a>. Build {VERSION}, Dec 4 2026, links pinned to <a href="https://github.com/ALENZACODES/payday-replay/tree/{TAG}">{TAG}</a>.</p>
</main></body></html>
"""
    # Stamp every local asset src with the shared build stamp.
    html = re.sub(r'(?:src)="(assets/[^"?]+)"', rf'src="\1{STAMP}"', html)
    return html


def main():
    (ROOT / "docs" / "judges.html").write_text(build_html())
    print("wrote docs/judges.html")


if __name__ == "__main__":
    main()
