# Session 16 (lane 3): answer-first headline and a transport bar

Both parts A (headline) and B (transport) are complete, every check green. Started from the
merged state at commit 2d995f9 (later than 2f13fdf / tag b16, which the brief allows).

## What was added (all new files, plus four lines in docs/app.js)
- `.kiro/specs/transport/requirements.md`, `design.md`, `tasks.md` — the lane's own spec folder.
- `docs/headline.js`, `docs/headline.css` — the answer-first headline card.
- `docs/transport.js`, `docs/transport.css` — the transport bar and chart overlay.
- `tests/test_headline_static.py`, `tests/test_transport_static.py` — plain-text static checks.
- `scripts/smoke_transport.py` — browser checks (part A headline, part B transport), importing
  helpers from `scripts/smoke_test.py` and copying its style (CHROME env, serve, axe).
- `evidence/session-16-first-run.txt` — the first failing run, before any implementation.
- `evidence/smoke-session-16.txt` — the final smoke output (smoke_test + smoke_transport).

### docs/app.js, the four edits (exactly the lines given, nothing else)
1. Two imports before `import { createAudio } from "./audio.js?v=16";`:
   `import "./headline.js?v=16";` and `import "./transport.js?v=16";`
2. renderChart's `<svg ...>` opening tag carries `data-w/h/l/r/t/b/n` so the overlay reads the chart's own scale.
3. In `refresh()`, inside `if (!ok) {` after `clearResult();`: dispatch `payday:refresh` with `{ ok: false }`.
4. In `refresh()`, after the `renderStress(); saveSlot();` line: dispatch `payday:refresh` with `{ ok: true }`.
`git diff docs/app.js` shows five added lines and nothing else.

## Spec-first, tests-first
Wrote the three spec files, then the checks, then ran them before writing any module. The first
run failed as recorded in `evidence/session-16-first-run.txt`:
- pytest: 6 static tests failed (modules not imported, files missing, data attributes absent,
  dispatch lines absent).
- smoke_transport part A: TimeoutError waiting for `#headline:not(.hidden)` (no headline existed).

## No money math in JavaScript
Neither module does arithmetic on an amount. The headline copies amount text from the score tiles
(`#s-on`, `#s-ghost`, `#s-replay`) and mirrors the tile's `pos`/`neg` colour class. The transport
readout copies cell text from `#daily-table`. The static tests forbid `toFixed`, `toLocaleString`,
`Intl.NumberFormat`, `/ 100` and `* 100` in both files (property T-3). "Which low is lower" is a
comparison of the integer `baseline[i].worst` fields, used only to pick which tile to copy.

## Two small fixes during the build
- `window.__payday` is set by `main()` just after the first `refresh()`, so the very first
  `payday:refresh` can arrive before it exists. Both modules retry on the next tick when it is
  absent, so the headline and transport appear after a plain PRESS START.
- Two assertions in my own smoke_transport script were corrected: a hidden element is never
  "visible" to Playwright (switched to `wait_for_function` on the class), and the control-order
  check now reads the last class token (`tp-start` … `tp-slider`). These were test bugs, not
  implementation changes.

## Verification (final)
- `python3 -m pytest -q` → 365 passed (was 359; +6 new static tests). `tests/test_build_version.py`
  unchanged and passing.
- `python3 scripts/check_sample.py` → on time -$85.00, ghost -$130.00, replay $65.00, ending $470.00.
- `python3 scripts/smoke_test.py` → passed, UNCHANGED. The headline did not push REPLAY or the
  stress row off the first screen at any checked width, so it was NOT moved below the stress row.
- `python3 scripts/smoke_transport.py` → part A and part B passed, axe 0 violations at every width.

## Where the headline sits
First element inside `section.play`, directly after `.panel-head` (before the stress row). It did
not need to move: smoke_test still finds REPLAY and the stress row in the first screen at
320/360/375/390/768/1024/1366/1440 px.

## Build stamps
Each module reads its build from its own URL (`new URL(import.meta.url).searchParams.get("v")`) and
stamps its stylesheet `?v=${BUILD}`. The only literal `?v=16` in the new JS is the rules.js import,
so `test_no_stamp_other_than_the_build_anywhere_in_docs` stays green.
