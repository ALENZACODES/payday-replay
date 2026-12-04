---
inclusion: fileMatch
fileMatchPattern: ["docs/**/*.html", "docs/**/*.css", "docs/**/*.js", "docs/assets/**"]
---
# Visual design

Look: a fictional late 1980s home finance cartridge on a 16 bit console. Hard edges, pixel shadows, stepped charts.

Palette (use these hex values only; the shades table below lists every extra hex in the code):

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

Shades (each one is a lighter or darker step of a palette colour above):

| Name | Hex | Shade of | Use |
| --- | --- | --- | --- |
| Mist | #CFD6EA | Cream | hints and secondary text |
| Rule | #2A3452 | Panel | dashed register row lines |
| Dot | #1F2742 | Midnight | page dot grid |
| Steel Light | #6378A0 | Steel | button top bevel |
| Ink Steel | #2E3B5C | Steel | sprite outlines |
| Ghost Dark | #7C68D9 | Ghost | pressed Ghost Mode bevel |
| Ghost Deep | #6A58C4 | Ghost | pressed toggle buttons |
| Replay Deep | #1F6E52 | Replay | Replay button face |
| Replay Shadow | #145A40 | Replay | Replay button bevel |
| Phosphor | #8CF5A6 | Replay | boot screen text |
| Gold Light | #FFF3C4 | Gold | gold button top bevel |
| Gold Dark | #B8922E | Gold | gold button bottom bevel |
| Coin Edge | #D9A441 | Gold | coin sprite edge |
| Danger Deep | #4A1620 | Danger | error panel background |
| Boot Black | #050806 | Shadow | boot screen background |

Rules:
- All sprites are original and drawn on a pixel grid in `scripts/make_assets.py`.
- No console names, logos, characters or borrowed sprites anywhere.
- Fonts: Press Start 2P for headings, VT323 for body, both under the SIL Open Font License.
- Body text at least 20px VT323. Contrast at least 4.5 to 1.
- Never rely on color alone: every timeline also has a label and a line pattern.

## Controls row

- No control label may wrap or leave its button.
- A full-width button (COPY SHARE LINK) never shares a no-wrap row with the big buttons; the controls row wraps so the share button drops onto its own line under REWIND and REPLAY.
- After any change to `docs/*.css` or `docs/index.html`, run `python3 scripts/layout_check.py`.
