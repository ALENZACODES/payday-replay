"""Builds docs/judges.html from JUDGES.md so the two never drift. Run: python3 scripts/make_judges_page.py (needs the markdown package)."""
import re, pathlib, markdown
ROOT = pathlib.Path(__file__).resolve().parent.parent
# Links are pinned to the submission tag so judges see exactly what was submitted.
TAG = "kiroween-submission-2026-12-04-b14"
REPO = f"https://github.com/ALENZACODES/payday-replay/blob/{TAG}/"
TREE = f"https://github.com/ALENZACODES/payday-replay/tree/{TAG}/"
md = (ROOT / "JUDGES.md").read_text()
def fix(m):
    url = m.group(2)
    if url.startswith(("http", "#", "assets/")):   # assets/ are the page's own pictures, served next to it
        return m.group(0)
    base = TREE if url.endswith("/") or url in (".kiro", "tests") else REPO
    return f"[{m.group(1)}]({base}{url})"
md = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", fix, md)
body = markdown.markdown(md, extensions=["tables"])
body = body.replace('src="docs/assets/', 'src="assets/')   # JUDGES.md points at docs/assets so GitHub shows the pictures too
body = re.sub(r"(<table>.*?</table>)", r'<div class="tw">\1</div>', body, flags=re.S)
body = re.sub(r'<a href="(http[^"]+)"', r'<a href="\1" target="_blank" rel="noopener"', body)
html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Payday Replay: for the judges</title>
<meta name="description" content="Why Payday Replay should win Kiroween 2026, with a 60 second test and proof links.">
<link rel="icon" href="assets/ghost.svg">
<style>
@font-face {{ font-family: "Press Start 2P"; src: url("fonts/PressStart2P-Regular.ttf") format("truetype"); font-display: swap; }}
@font-face {{ font-family: "VT323"; src: url("fonts/VT323-Regular.ttf") format("truetype"); font-display: swap; }}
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
table {{ border-collapse: collapse; width: 100%; font-size: 19px; line-height: 1.25; }}
th, td {{ border: 2px solid #425475; padding: 6px 9px; text-align: left; vertical-align: top; }}
th {{ color: #F9DC89; background: #232d47; }}
code {{ font-size: 17px; overflow-wrap: anywhere; }}
img {{ max-width: 100%; height: auto; }}
.lead {{ font-size: 25px; }}
.go {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 14px 0 4px; padding: 0; list-style: none; }}
.go li {{ margin: 0; }}
.go a {{ display: inline-block; font-family: "Press Start 2P", monospace; font-size: 11px; line-height: 1.6; padding: 10px 12px; border: 3px solid #72E0B4; text-decoration: none; }}
.story {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; margin: 14px 0; }}
.story figure {{ margin: 0; background: #111526; border: 2px solid #425475; padding: 8px; }}
.story img {{ display: block; width: 100%; height: 170px; object-fit: cover; object-position: top; }}
.story figcaption {{ font-size: 19px; line-height: 1.25; margin-top: 6px; }}
.top {{ display: flex; gap: 14px; align-items: center; margin-bottom: 16px; }}
.top img {{ image-rendering: pixelated; }}
.play {{ display: inline-block; font-family: "Press Start 2P", monospace; font-size: 13px; background: #1f6e52; color: #F7EFD6; padding: 14px 18px;
  text-decoration: none; box-shadow: inset -4px -4px 0 #145a40, inset 4px 4px 0 #8cf5a6; }}
</style></head>
<body><main>
<div class="top"><img src="assets/ghost.svg" width="56" height="56" alt=""><a class="play" href="./">PLAY PAYDAY REPLAY</a></div>
<div class="card">
{body}
</div>
<p>MIT licensed. Made by John Khan in Toronto, Ontario. <a href="https://github.com/ALENZACODES/payday-replay">Source on GitHub</a>. Build 14, Dec 4 2026, links pinned to <a href="https://github.com/ALENZACODES/payday-replay/tree/{TAG}">{TAG}</a>.</p>
</main></body></html>
"""
(ROOT / "docs" / "judges.html").write_text(html)
print("wrote docs/judges.html")
