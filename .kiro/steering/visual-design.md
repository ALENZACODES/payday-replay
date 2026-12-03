---
inclusion: fileMatch
fileMatchPattern: ["docs/**/*.html", "docs/**/*.css", "docs/**/*.js", "docs/assets/**"]
---
# Visual design

Look: a fictional late 1980s home finance cartridge on a 16 bit console. Hard edges, pixel shadows, stepped charts.

Palette (use these hex values only):

| Name | Hex | Use |
| --- | --- | --- |
| Midnight | #111526 | page |
| Panel | #1B2338 | cards |
| Steel | #425475 | borders |
| Cream | #F7EFD6 | text |
| Gold | #F9DC89 | on time timeline, coins |
| Ghost | #B6A4FF | ghost timeline |
| Replay | #72E0B4 | replay timeline, success |
| Danger | #FF8994 | shortfalls |
| Shadow | #070A14 | pixel shadows |

Rules:
- All sprites are original and drawn on a pixel grid in `scripts/make_assets.py`.
- No console names, logos, characters or borrowed sprites anywhere.
- Fonts: Press Start 2P for headings, VT323 for body, both under the SIL Open Font License.
- Body text at least 20px VT323. Contrast at least 4.5 to 1.
- Never rely on color alone: every timeline also has a label and a line pattern.
