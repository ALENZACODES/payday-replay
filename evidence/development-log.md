# Development log

Real notes from building Payday Replay, in order. Times are Eastern (Toronto).

## Dec 3, 2026

**Spec first.** Wrote `requirements.md`, `design.md` and `tasks.md` under `.kiro/specs/payday-replay/` and the steering files before any code. The key decisions were settled in the spec: integer cents, outflows before inflows on the same day, one authorized alternative day per flexible expense, and an exact search capped at 10 flexible expenses (1,024 schedules).

**Tasks 2 to 8.** Built `model.py`, `engine.py`, `optimizer.py` and `api.py`, then the unit tests and the Hypothesis property tests. The first full run had 3 failures, and all three were wrong expectations in my tests, not engine bugs. Each one taught me something about the rules in the spec:

1. Shortfall days in the sample month are 4, not 2. Under the outflows first rule, day 8 is still short in the morning because the paycheck posts after that day's bills. Days 5, 6 and 7 stay below zero because nothing posts on day 6. The test now says so.
2. In the impossible case, moving the flexible expense does not raise the worst balance because it only shifts the same low to a later day. The closest option is to change nothing, which the ranking rule already picks.
3. In the tie break case, no single move is enough. Two pairs reach the same $10 low with the same 10 days of shifting, so the deterministic id order decides. The test now checks that rule directly.

After those fixes the suite passed: 40 tests, including 250 generated scenarios checked against an independent brute force oracle. The hook script output is in `hook-runs.log`.

**Tasks 9 to 11.** Built the interface in `docs/` with no framework: boot screen, register editor, Ghost Mode delay buttons, a stepped pixel chart drawn as SVG, score cards, Rewind and Replay, save files and the opt in browser save slot. All sprites come from character grids in `scripts/make_assets.py`. Money math stays in Python; `app.js` only formats cents for display.

**Task 12.** `scripts/smoke_test.py` drives a real headless Chrome: it boots Pyodide 0.27.7 (Python 3.12.7), checks the sample scores, presses Replay, checks both moves and the proof line, then Rewind and Ghost off. It passed on the first browser run.

**Kiro sessions, Dec 3 afternoon.** Signed Kiro CLI in with a Builder ID and ran two headless sessions on the repo, then checked the hook trigger names with a live probe. Details and transcripts are in `kiro-sessions/`. After session 2 I bumped the cache key on the Python module fetch in `app.js` from `v=1` to `v=2` so browsers pick up the new `api.py`.

## Dec 4, 2026

**Session 7: payday stress test and minimum cash buffer, spec first.** Added Requirement 8 (payday stress test) and Requirement 9 (minimum cash buffer) to `requirements.md`, matching design sections to `design.md`, and tasks 57 to 65 to `tasks.md`, each with its `_Requirements:_` line.

Tests before code. Wrote `tests/test_stress.py` and `tests/test_buffer.py` first and watched them fail; the first failing run is saved in `evidence/stress-buffer-first-run.txt` (27 failed, 6 passed, the 6 being the buffer-0 regression checks that already held). The stress tests use an oracle written inside the test file that enumerates the permitted schedules itself and never calls `optimizer.replay`.

Then implemented in `docs/py`: `model.parse_scenario` reads `min_buffer` (dollars, same strict grammar as `start_balance`, 0 to 1000.00, default 0) into `Scenario.buffer_cents`; `optimizer.replay` uses `sc.buffer_cents` for feasibility and the days-below count, so buffer 0 is byte-identical to before; `api.analyze` adds a `shortfall` dict ({lowest, first_day, days, cash_needed, buffer}) and names the buffer in the message when there is no safe replay and a cushion is set; `api.stress_test(data)` and `api.run_stress(text)` evaluate delays 0 to 5 in one call without mutating the scenario, report `max_survivable_delay`, and never raise. The save file round-trips `min_buffer`, written only when it is not 0 so old saves stay byte-identical.

Browser: a Safety cushion select ($0, $25, $50, $100) next to Starting balance and Days that re-runs analyze; a compact PAYDAY STRESS TEST row of six result buttons (+0 to +5) showing SAFE or SHORT, moves and worst balance, with a Maximum survivable delay line, keyboard and screen-reader friendly (aria-label and aria-pressed), fitting with no horizontal scroll at 320 and 390 px; on NO SAFE REPLAY a short informational list (lowest achievable balance, first day below the cushion, days below the cushion, extra cash needed) ending "Informational only, under these assumptions. Not advice." No borrowing is ever suggested. Clicking a stress result sets the Ghost delay and runs Replay.

Extended `scripts/smoke_test.py`: the stress row reads SAFE SAFE SAFE SHORT SHORT SHORT with max 2 days for the demo month, clicking +3 shows NO SAFE REPLAY, and the $100 cushion at +2 shows extra cash needed $35.00; added 320 px width checks. Final run: `python3 -m pytest -q` is 285 passed (252 before plus 33 new), `scripts/check_sample.py` passes, `scripts/smoke_test.py` passes with axe-core at 0 violations.

**Session 8: production interface checks, spec first.** Added acceptance criteria to Requirement 6 (retro interface, new criteria 19 to 24) and Requirement 9 (new criterion 6) in `requirements.md`, and tasks 66 to 73 in `tasks.md`, each with a `_Requirements:_` line. Kept the Session 7 stress test and safety cushion working.

Changes:

1. One build number. `docs/app.js` now carries a single `BUILD` constant ("14") used for every fetch (the Python modules, `sample.json`, `scenarios.json`, `kiro-share.json`); `docs/index.html` stamps every local asset with `?v=14` and the footer reads "Build 14, Dec 4 2026". New `tests/test_build_version.py` fails if any local asset in `index.html` or any fetch in `app.js` lacks `?v=14`, or if the footer build number differs.
2. Sample download failure. `main()` no longer swaps in a blank month silently. On a failed `sample.json` fetch the app opens on the STARTER MONTH and shows a warning in the result area ("The sample month did not load. Check your connection and press RETRY.") with a RETRY button that re-fetches and loads the sample numbers.
3. Ending balance clarity. The ending score keeps the ON-TIME ENDING label and, when the ghost timeline is on screen, shows a second small line "Late payday ending $X" from `baseline[1].ending`; when a delayed deposit lands past the last day it reads "(paycheck lands after day N, not counted)" from `outside_window_labels`. The browser only formats.
4. axe across states. `scripts/smoke_test.py` runs axe-core on seven interface states (boot before PRESS START, sample selector dialog, IMPORT BILLS dialog, invalid register, replay success, replay failure with the NO SAFE REPLAY list visible, evidence dialog), printing one line per state, loading axe from the pinned CDN with one retry and FAILING (not skipping) if it cannot load.
5. Widths and zoom. The smoke test loads the sample at 320, 360, 375, 390, 768, 1024 and 1366 wide (height 800, plus 844 for phones) and at 200% zoom (683x384 at device scale factor 2), asserting no horizontal page scroll, REPLAY and the stress row visible after scrolling into view, and no clipped text in the score cards, with one line per width.
6. Evidence dialog. The Crew sentence now reads "The Crew companion has 58 tests: 57 pass on their own and 1 more runs when the web repository sits next to it." No other number changed.
7. Shortfall at the default cushion. `api.analyze` attaches `shortfall` on every NO SAFE REPLAY, buffer 0 included (demo month +3: lowest -$30.00, first day 11, 1 day below zero, extra cash $30.00), with every other key and value identical at buffer 0. `_shortfall` now asserts the first day below the cushion instead of defaulting to day 1. `tests/test_buffer.py` and the buffer-0 snapshot were updated (old keys unchanged, only `shortfall` added on the two NO SAFE REPLAY fixtures), the +3 numbers checked with an independent balance walk, and the smoke test shows the +3 list at $0.

What failed first. The 200% zoom page (683x384) timed out clicking PRESS START because the button sat below a 384 px viewport; switched that path to pressing Enter on the already-focused START, after which the zoom width passed. The buffer-0 snapshot first regenerated with the wrong indentation (indent 2 instead of the original indent 1), rewriting the whole file; regenerated from the committed version adding only the `shortfall` key, leaving a 16-line diff.

Final counts: `python3 -m pytest -q` is 290 passed (285 before, plus 4 in `test_build_version.py` and 1 new buffer test for the +3 shortfall at $0); `scripts/check_sample.py` passes; `scripts/smoke_test.py` passes with axe reporting 0 violations in all seven states. Full smoke output in `evidence/smoke-build14.txt`.

**Session 9: deep links, cushion line, invalid-field marking and the RETRY warning position, spec first.** Added Requirement 10 (deep links) and acceptance criteria to Requirement 6 (new 6.25 invalid fields, 6.26 RETRY position) and Requirement 9 (new 9.7 cushion line, 9.8 warning-coloured replay low) in `requirements.md`, matching design notes in `design.md`, and tasks 74 to 82 in `tasks.md`, each with a `_Requirements:_` line. Kept the Session 7 stress test and safety cushion and the Session 8 build number, RETRY and axe states working. Build stays at 14 this session.

Tests before code. Added 15 `parseDeepLink` unit tests to `tests/test_rules_js.py` (the existing Node path) and the Session 9 browser checks to `scripts/smoke_test.py`, then ran both and watched them fail; the trimmed first run is in `evidence/session-9-first-run.txt` (15 of the rules_js tests fail because `parseDeepLink` was not yet exported; the smoke test passes every pre-existing check and then times out at the first deep-link page because the boot screen did not yet auto-advance).

Changes:

1. Deep links (Requirement 10). `parseDeepLink(search)` in `docs/rules.js` is pure: query string in, `{sample, delay, buffer, replay, evidence, ignored}` out, parsed with `URLSearchParams` so a repeated parameter keeps its first value. It recognises `sample` (demo or the six scenario ids), `delay` (0..5), `buffer` (0/25/50/100), `replay` (1) and `evidence` (1); unknown keys (including `v`) are ignored silently and a known key with a bad value is dropped and listed in `ignored` as `{param, value, reason}`. `sample` defaults to `demo` when any recognised parameter is present. `app.js` calls it once in `main()`; when a deep link is active `boot()` auto-advances after Python is ready (no PRESS START click) and sound stays locked until the first real key or pointer gesture, which a one-shot listener unlocks. `applyDeepLink` then loads the sample, sets the buffer and delay, presses REPLAY, opens the evidence dialog and prints one short notice per ignored parameter in the result area.
2. Cushion line (Requirement 9.7). `renderChart` draws a dashed line at the cushion labelled "CUSHION $N" in Mist, in addition to the ZERO line, only when the cushion is above $0, and widens the chart's y-range to include it.
3. Warning-coloured replay low (Requirement 9.8). The REPLAY LOW score (`setScore` with a `warnBelow` threshold) and the replay timeline line use Danger instead of Replay when the replay worst balance is below the cushion, even when it is at or above zero (at a $100 cushion with Ghost +2, REPLAY LOW $65.00 shows in the warning colour). Contrast stays at or above WCAG AA.
4. Invalid field marking (Requirement 6.25). `analyze` maps each API error to the input it concerns and sets `aria-invalid="true"` plus `aria-describedby` at a per-field "Check the red box" message; CSS on `[aria-invalid="true"]` draws a 3px red outline, so the cue is an outline plus text, never colour alone. Fixing the value removes both.
5. RETRY warning position (Requirement 6.26). `showSampleWarning` now prepends the warning to `section.play` (the Timeline panel), before the register and chart, within the first 768px at 1024x768, without moving focus. RETRY still re-fetches and loads the sample.

What failed first. The 15 `parseDeepLink` unit tests (function not exported) and the first deep-link smoke page timing out at `body[data-ready='1']` because boot did not auto-advance. One self-inflicted test bug after implementing: I asserted the ignored `?delay=9` left Ghost Mode at +0, but a bare deep link defaults the sample to the demo month whose own delay is +2, so the assertion was corrected to +2.

Final counts: `python3 -m pytest -q` is 305 passed (290 before plus 15 new `parseDeepLink` tests); `scripts/check_sample.py` passes; `scripts/smoke_test.py` passes with axe reporting 0 violations in every state, including the five deep-link states and the invalid-field state. Full smoke output in `evidence/smoke-session9.txt`.

**Session 10: narrow-width layout, two copy fixes, stress tile text and Build 15 stamping, spec first.** Added acceptance criteria 6.27 to 6.32 to Requirement 6 in `requirements.md`, matching design notes in `design.md`, and tasks 83 to 89 in `tasks.md`, each with a `_Requirements:_` line. Kept the Session 9 deep links, cushion line, invalid-field marking and RETRY warning working (the smoke test still exercises all of them). Every reviewer item was reproduced in the browser before any fix; all six reproduced.

Tests before code. Widened `tests/test_build_version.py` (written first) so it fails if any static import or fetch in any `docs/*.js` lacks the stamp, any local `src`/`href` in `index.html` lacks `?v=15`, any `url()` in `style.css` lacks `?v=15`, the meta tag or footer differs from `BUILD`, or `BUILD` differs across files. Added six `rules.js` unit tests for `replayBalanceNote` and `ghostBoredNote`, and new smoke assertions: each `.score b` one line (height <= 1.5x line height) and no overflow at every width; every delay button's right edge inside its panel content box; no two chart axis text boxes overlap; `.st-tag` font size >= 12px and the move count spelled out; the NO SAFE REPLAY caption wording at `?delay=3&replay=1`; and the ghost-bored copy for delay 0 and delay +3. Ran pytest and the smoke test before implementing and saved the trimmed failing run to `evidence/session-10-first-run.txt` (11 pytest failures; the smoke test stopped at the new NO SAFE REPLAY caption assertion).

Changes:

1. Score amounts on one line (6.27). `.score b` gets `white-space: nowrap`; a `@media (max-width: 374px)` rule (placed after the 700px phone block so it wins) drops the Press Start 2P amount to 13px, where `-$130.00` and `-$564.02` fit the two-column tiles at 320 and 360px without wrapping or clipping.
2. Delay buttons and axis labels (6.28). `#delay-btns` wraps (`flex-wrap: wrap`) and below 360px the buttons shrink to 38px, so all six (including "+5") sit inside the Ghost Mode panel content box at 320px. `renderChart` thins the day-axis labels at narrow render widths: when the screen gap between two multiple-of-five ticks is under 56px it draws one label per 10 days and shortens "Start" to "0", so no two axis `<text>` boxes overlap.
3. NO SAFE REPLAY caption (6.29). New pure `replayBalanceNote(result)` in `docs/rules.js`. When not feasible with the on-time column at or above zero it names the short timeline, "Replay balance: the closest option, on time. It goes short in the late-paycheck timeline (lowest -$30.00 on day 11).", with numbers from `replay.timelines`; when the on-time column itself goes short it says that instead. `app.js` uses it in `markBalances`, dropping the old "still short" string.
4. Ghost bored copy (6.30). New pure `ghostBoredNote(delay)` in `docs/rules.js`: delay 0 keeps the invitation to try Ghost Mode, a delay above 0 says "Nothing dips below zero, even with the paycheck N days late. The ghost is bored." `app.js` uses it for the no-shortfall message.
5. Stress tiles (6.31). `.st-tag` (SAFE/SHORT) is 12px at every width (the old 7px rule is gone); the visible move count is "no moves"/"1 move"/"N moves" instead of "N mv". Because "SHORT" at 12px is too wide for a six-across row, the six tiles wrap to two rows of three below 420px so the row never overflows. Each tile's `aria-label` still reads the delay, verdict and move count in words.
6. Build 15 stamping (6.32). `BUILD = "15"` in `app.js`; its `audio.js`, `bills.js` and `rules.js` imports and the chart's `assets/ghost.svg` reference carry `?v=15`; `bills.js` stamps its `rules.js` import and its `sample-statement.csv` and `sample-month.json` fetches; `index.html` has `?v=15` on every local asset, `<meta name="build" content="15">` and the footer "Build 15, Dec 4 2026"; `style.css` stamps both `@font-face` sources. The external `og:image` on alenza.dev cannot carry a local build stamp and is out of the stamping test's scope. `docs/judges.html` was left alone.

What failed first. 11 pytest failures (5 widened build-version checks: BUILD still 14, the meta tag 12, unstamped `style.css` url() and `bills.js` refs; 6 `rules.js` tests because `replayBalanceNote`/`ghostBoredNote` did not exist) and the smoke test stopping at the NO SAFE REPLAY caption assertion. Two self-inflicted issues after implementing: the stress row overflowed at 390px because the 12px SAFE/SHORT word no longer fit six-across (fixed by wrapping to two rows of three under 420px), and the item-4 smoke check first ran against the demo month's own +2 delay rather than 0 (fixed by clicking +0 before the delay-0 assertion).

Final counts: `python3 -m pytest -q` is 316 passed (305 before plus 6 new rules.js tests and 5 widened build-version checks; one old build test was replaced); `scripts/check_sample.py` passes (on-time low -$85.00, ghost -$130.00, replay $65.00, ending $470.00); `scripts/smoke_test.py` passes with axe reporting 0 violations in every state. Full smoke output in `evidence/smoke-build15.txt`.

Per-width lines (from the smoke run):
width 320x800: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 320x844: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 360x800: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 360x844: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 375x800: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 375x844: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 390x800: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 390x844: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 768x800: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 1024x800: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 1366x800: no horizontal scroll, REPLAY and stress row visible, score cards not clipped
width 683x384 @2x (200% zoom at 1366x768): no horizontal scroll, REPLAY and stress row visible, score cards not clipped
