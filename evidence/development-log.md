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

## Session 11 (Build 16): reviewer fixes, spec first with tests failing first

Ran under the new custom agent config `.kiro/agents/payday-reviewer.json` (validated with `kiro-cli agent validate`): a release reviewer that follows the steering files, writes spec criteria and failing tests before code, keeps money in integer cents and never commits. Spec first: added acceptance criteria 6.33–6.41, 9.9, 9.10, 10.11, 10.12 to requirements.md (and corrected 6.27's longest-amount text to -$1,020.00, softened 6.25's "Check the red box" to defer to 6.38), a Session 11 section in design.md, and tasks 90–102 in tasks.md. Each reviewer item was confirmed in the browser or engine before fixing.

What changed (one per reviewer item):
1. Skip link over the title on deep links (6.33, 10.11). `boot(auto)` set `state.startedByKeyboard = true`, so a deep link focused the skip link and the gold box showed over the title. The auto branch now sets it false and `main()` focuses the `h1`, the same path a pointer start takes, so the skip link stays off-screen.
2. Verdict below the fold after REPLAY (6.34). `scrollIntoView` ran only under 700px. A new `scrollResultIntoView()` scrolls `#result` with `{block: "center"}` (`"nearest"` under `prefers-reduced-motion`) at every width, used by the REPLAY handler, the stress-tile handler and the `replay=1` deep-link path.
3. Deep link wiped the save slot (6.35, 10.12). A `state.deepActive` flag, set while a deep link drives the interface and cleared on the first real edit or control action, makes `saveSlot()` a no-op so a shared link never overwrites a kept month; a one-line notice "Opened a shared link. Your saved month is still kept." shows when a slot exists.
4. Four-digit amounts left the tile (6.36, 6.27). `.score b` keeps `white-space: nowrap`; `setAmountLength` sets `data-long` (l/xl) by glyph length and CSS steps the Press Start 2P size down (xl: 16/12/10px by width), so -$1,020.00 and every amount in all seven samples fit at 320–1366px.
5. D30 clipped (6.37). `renderChart` draws the last day label with `text-anchor="end"`, keeping its box inside the SVG at 320 and 360px.
6. Cushion ignored before REPLAY in Ghost Mode (9.9). New pure `cushionVerdictNote(worstBefore, buffer)` in `docs/rules.js`; `renderResult`'s pre-REPLAY branch shows "UNDER CUSHION" and the warning colour (and the on/ghost lows are warning-coloured) when the lowest on-screen balance is above zero but under the cushion.
7. Cushion caption named the wrong timeline (9.10, 6.29). `replayBalanceNote`'s under-cushion branch now names the timeline that holds the lowest achievable balance ("on time" or "the late-paycheck timeline, N days late") with that timeline's own number, reading the delay from the result.
8. Invalid-field focus and real errors (6.38). A `[aria-invalid="true"]:focus-visible` rule keeps the gold ring and adds a red box-shadow as a second cue; the per-field message and the summary line now carry the real error ("Amount needs a plain dollar amount, at most 2 decimals, like 12.34 ...") instead of "Check the red box".
9. Evidence dialog opened scrolled down (6.39). On open `scrollTop` is set to 0 and focus moves to the heading.
10. Tab order (6.40). The Timeline section is placed before the register in the DOM; `grid-template-areas` keeps the register visually on the left on desktop, so tab order runs header, Timeline, register at every width.
11. Small items (6.41). The ignored-link notice moved to the top of the Timeline panel (first screen); the RETRY warning got `role="alert"`; the footer `judges.html` link is stamped `?v=16`; field borders use Steel Light (#6378A0) at 3.52:1 against the panel (was 2.05:1).
12. Build 16 everywhere (6.32). `BUILD = "16"`, every `?v=` stamp is `?v=16` (imports, fetches, `url()`, local `src`/`href` including the footer judges.html link), meta tag 16, footer "Build 16, Dec 4 2026". `tests/test_build_version.py` expects 16, fails on any unstamped local href and any stamp other than `?v=16`.

Reproduction: all eleven reviewer items reproduced before the fix. Item 1 showed the skip link at top=8 overlapping the h1 on a deep link; item 4 confirmed the fixed-bills sample ON-TIME LOW is -$1,020.00 (the 6.27 text wrongly said -$564.02); item 7 confirmed the $65.00 low belongs to the late-paycheck timeline while the on-time low is $110.00, yet the caption said "on time".

What failed first. 7 pytest failures (build number still 15, unstamped footer judges.html link, missing `cushionVerdictNote`, the under-cushion `replayBalanceNote` branch naming the wrong timeline) and the smoke test stopping at item 1 (skip link visible on a deep link: top=8, overlaps=True). Saved to `evidence/session-11-first-run.txt`. Two self-inflicted issues after implementing: separate Playwright `browser.new_page()` calls do not share localStorage (fixed the save-slot test by using one `new_context`), and two existing phone/notice assertions assumed the old DOM order (fixed to read sections by class and read the moved notice by id).

Final counts: `python3 -m pytest -q` 325 passed (317 before plus 8 new/changed: `cushionVerdictNote` and under-cushion `replayBalanceNote` unit tests, `test_build_number_is_16`, the stricter local-href and single-stamp build-version tests); `scripts/check_sample.py` passes (on-time low -$85.00, ghost -$130.00, replay $65.00, ending $470.00); `scripts/smoke_test.py` passes with axe reporting 0 violations in every state. Full smoke output in `evidence/smoke-build16.txt`.

Per-width lines (from the smoke run):
verdict in view after REPLAY and after ?delay=2&replay=1 at 1024x768
verdict in view after REPLAY and after ?delay=2&replay=1 at 1280x720
verdict in view after REPLAY and after ?delay=2&replay=1 at 1366x768
verdict in view after REPLAY and after ?delay=2&replay=1 at 1440x900
verdict in view after REPLAY and after ?delay=2&replay=1 at 1536x864
score amounts fit all seven samples at 320px
score amounts fit all seven samples at 360px
score amounts fit all seven samples at 375px
score amounts fit all seven samples at 390px
score amounts fit all seven samples at 768px
score amounts fit all seven samples at 1024px
score amounts fit all seven samples at 1366px
chart labels inside the SVG box at 320px
chart labels inside the SVG box at 360px
chart labels inside the SVG box at 375px
chart labels inside the SVG box at 390px
chart labels inside the SVG box at 768px
chart labels inside the SVG box at 1024px
chart labels inside the SVG box at 1366px
tab order: Timeline control before the first register input at 1024x768
tab order: Timeline control before the first register input at 390x844
evidence dialog opens at scrollTop 0 and focuses its heading at 1024x768
evidence dialog opens at scrollTop 0 and focuses its heading at 390x844

## Session 12 (Build 16): share link, calendar dates, QIF import, spec first with tests failing first

Spec first, tests failing first. Added acceptance criteria 10.13 (share link), 10.14 (the `start` deep-link parameter), 6.42 (calendar dates) and 7.23 (QIF import) to requirements.md; a Session 12 section and correctness property 14 in design.md; and tasks 103–107 in tasks.md. Build stays at 16: no stamp changed, and the sample numbers (on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00) are unchanged. All Session 11 fixes stay in place.

Tests before code: wrote the new pytest assertions (`buildDeepLink` round trips, `dayLabel` cases including month ends and Feb 29 2028, the `start` parameter, and `qifToRows` units in `tests/test_rules_js.py`; the QIF harness test and the round-trip-to-cents property in `tests/test_bills.py`), added `tests/fixtures/sample.qif` (8 made-up records), and the three new smoke blocks, then ran `python3 -m pytest -q` and `python3 scripts/smoke_test.py`. The first run failed 24 pytest tests (the helpers did not exist) and the smoke test stopped at the QIF dialog check; the trimmed output is in `evidence/session-12-first-run.txt`.

What changed:
1. Share link (10.13). New pure `buildDeepLink(state)` in `docs/rules.js` builds a `https://alenza.dev/payday-replay/` URL carrying only `parseDeepLink`-accepted parameters (`sample`, `delay`, `buffer`, `replay`, `start`), the inverse of `parseDeepLink`. A "COPY SHARE LINK" button in the controls row (next to REPLAY) builds the link for the current state and copies it with `navigator.clipboard.writeText`, falling back to a read-only selectable field, then announces "Link copied." in a polite `#share-live` region. A hand-edited month (no sample id, tracked by `state.sampleId` and cleared by `isDirty()`) still copies the sample/settings link but says "Share links cover the sample months and settings, not your own rows."
2. Calendar dates (6.42, 10.14). New pure `dayLabel(day, startIso)` in `docs/rules.js` returns "day N (Mon D)" for a real ISO start date and "day N" when empty or invalid, built in local time (no UTC drift), covering month ends and the leap day Feb 29 2028. An optional "Month starts on" `<input type="date">` (empty by default, so every existing caption is byte-identical) decorates the daily-table row headers, the pre-REPLAY worst-point message and a new REPLAY LOW caption with the calendar date. The value never touches money and is not saved; it is carried in share links as `start=YYYY-MM-DD`. `parseDeepLink` validates `start` (a real YYYY-MM-DD) and names an invalid value in `ignored` like `delay=9`.
3. QIF import (7.23). New pure `qifToRows(text)` in `docs/bills.js` parses `!Type:Bank` records (D date, T amount, P payee/M memo, `^` terminator), reading both `M/D'YY` and `M/D/YYYY` dates and comma-thousands amounts, returning rows `{date, desc, amount}` in the CSV path's shape with the amount kept exactly as written. The browser turns the rows into a small CSV and runs them through the existing Python importer (`run_bills`/`bills.extract`), so every amount is converted to cents in Python with `decimal.Decimal` — no money math in JavaScript. `.qif` was added to the `#bills-file` accept list, and the import dialog now says QIF files from old money programs work too and are read in the browser; OFX is not claimed because it is not parsed. A regression I introduced and fixed: while adding the QIF branch I briefly forced every read to CSV mode, which broke the PDF and picture readers (they need `"text"` mode); the smoke test caught it and the branch now keeps each reader's own mode.

Property 14 (QIF round trip to the same cents): generated valid QIF records, parsed by `qifToRows` in Node, have their amount strings parsed to cents by the Python amount parser and match the planted cents, with the sign following T. 200 random cases pass.

Final counts: `python3 -m pytest -q` 349 passed (was 325; 24 Session 12 tests added), `python3 scripts/check_sample.py` prints the pinned numbers, `python3 scripts/smoke_test.py` passes with the new QIF import, COPY SHARE LINK and calendar-date blocks. Full smoke output in `evidence/smoke-build16.txt`.


## Session 13 (Build 16): judges page accessibility and hero screenshots, spec first with tests failing first

Spec first, tests failing first. Added acceptance criteria 6.43 (focusable table regions on the judges page), 6.44 (no empty table headers), 6.45 (`?v=16` local stamps and the b16 tag pin), 6.46 (axe 0 violations at phone and laptop widths) and 6.47 (hero screenshots show the verdict and REPLAY LOW) to requirements.md; a Session 13 section in design.md; and tasks 108–113 in tasks.md, each with `_Requirements:_` lines. No financial logic changed. The sample numbers (on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00) and every Build 16 `?v=16` stamp in `docs/` are unchanged, and everything from Sessions 11 and 12 still works.

Tests before code: wrote `tests/test_judges_page.py` (10 tests) that builds the page with `make_judges_page.build_html()` and fails on a `div.tw` without `tabindex`/accessible name, any empty `<th>`, any local `src`/`href`/`url()` without `?v=16`, and any `github.com/.../payday-replay/(blob|tree)/<ref>/` link not pinned to the b16 tag, plus three cases for the new `make_screenshots.assert_in_frame` guard (both boxes inside the frame passes; a box below the fold or off the right edge raises). Ran `python3 -m pytest -q tests/test_judges_page.py` before any implementation: 4 failed, 6 errored (no `build_html`, no `assert_in_frame`, `TAG` still b15). The trimmed failing run is in `evidence/session-13-first-run.txt`.

What changed:
1. Judges page accessibility (6.43, 6.44). `scripts/make_judges_page.py` now exposes a pure `build_html()` and post-processes its own HTML. Each `div.tw` table wrapper gets `tabindex="0"`, `role="region"` and an `aria-label` (the nearest preceding heading, else "Table N"), with a `.tw:focus-visible` gold ring. A header row whose cells are all empty is dropped (the storyboard grid becomes headerless); a mixed header row keeps the row but each empty `<th>` is filled with a visually-hidden `<span class="vh">` label. The result has no empty `<th>`. axe-core serious "scrollable region" and minor "empty table header" violations are gone.
2. Stamps and tag pin (6.45). `TAG` is now `kiroween-submission-2026-12-04-b16`; every local reference the page loads is stamped `?v=16` (favicon, both `@font-face` `url()`s, ghost sprite, PLAY link `./?v=16`, storyboard images); the footer reads Build 16. The remaining `?v=15` and `-b15` strings in the generated HTML are the page's own words sourced from JUDGES.md: live-app links to `alenza.dev/payday-replay/?v=15` (external, not assets the page loads) and links to the separate `payday-replay-crew` repo's own b15 tag; JUDGES.md is not edited in this session. Every `payday-replay` (this repo) blob/tree link is pinned to b16.
3. Hero screenshots (6.47). `scripts/make_screenshots.py` scrolls `#result` into view before capturing `3-replay.png` and `4-no-safe-replay.png`, and a new `assert_in_frame(pg, path)` helper asserts `#verdict` and `#s-replay` lie inside the captured viewport, exiting non-zero otherwise. Re-run against local `docs/`: the two PNGs now differ (they were byte-identical before, a sign neither captured the verdict area) and media/screens shrank to 789 KB total, no new large files.

Axe (6.46): a small `/tmp` script ran axe-core 4.9.1 (WCAG 2 A/AA) on `docs/judges.html` at 390x844 and 1366x768; both report 0 violations. The result lines are in `evidence/judges-axe-build16.txt`. The scratch script was deleted.

Final counts: `python3 -m pytest -q` 359 passed (was 349; 10 Session 13 tests added), `python3 scripts/check_sample.py` prints the pinned numbers, `python3 scripts/smoke_test.py` passes unchanged (footer `judges.html` link still `?v=16`). `docs/judges.html` regenerated after its test passed.

## Session 14 (lane 1): Build 16 review fixes

An outside review of Build 16 (tag kiroween-submission-2026-12-04-b16, commit 2f13fdf) found one regression from Session 12 and several Session 11/12 fixes that did not fully hold. Fixed the six items (A–F) and nothing else. Every sample number, result, verdict, proof sentence, `?v=16` stamp and b16 tag link is unchanged; no Python engine file (model.py, engine.py, optimizer.py, api.py) was touched; README.md, JUDGES.md and docs/kiro-share.json were not edited.

Spec first, tests failing first. Appended acceptance criteria 6.48–6.52, 7.24–7.25 and 10.15–10.17 to requirements.md word for word, edited the last sentence of 10.12, added a Session 14 section to design.md, and added tasks 114–122 to tasks.md. Then wrote every test before any implementation: new `resultScrollTarget`, `slotWriteAllowed`, `rowsKey` cases in `tests/test_rules_js.py`; padded-date, `qifScan` skip-count and padded-fixture cases in `tests/test_bills.py` (new fixture `tests/fixtures/quicken-padded.qif`, 15 records); new `tests/test_layout_css.py`, `tests/test_kiro_docs.py`; a unique-region test in `tests/test_judges_page.py`; new `scripts/layout_check.py`; and new smoke assertions. The first run (pytest 11 new failures, layout_check FAIL at every width, smoke failing at the controls assertion) is saved in `evidence/session-14-first-run.txt`.

What changed:
A. Controls row (6.48, 6.49). `docs/style.css`: `.play .controls` now wraps (`flex-wrap: wrap` at the base and inside the max-width 700px block, replacing `nowrap`); `.play .controls .btn-big` gets `flex: 1 1 0; white-space: nowrap; justify-content: center` at every width, with a 12px/6px font-size step under 360px; `#btn-share` keeps `flex: 1 1 100%` and gains `min-height: 40px; padding: 8px 12px` to keep the bar short. `scripts/layout_check.py` serves docs/ headless and measures 6.48 at 12 widths plus a 200% (683px, dsf 2) page without starting Python. Measured bar heights 118–128px (≤140). `.kiro/hooks/layout-regression.json` + `scripts/layout-check.sh` run the check on any `docs/*.{css,html,js}` save; a "Controls row" rule was added to `.kiro/steering/visual-design.md`.
B. Verdict cut off (6.50). `resultScrollTarget(resultHeight, viewportHeight)` in `docs/rules.js` returns "verdict" when the box is taller than the viewport minus 24px, else "result"; `scrollResultIntoView()` in `docs/app.js` uses it, scrolling `#verdict` to the top (with `scroll-margin-top: 12px` on `.verdict`) for tall boxes and centring otherwise.
C. Save slot held (10.15, 10.16). A separate `state.slotHeld` flag is set when a deep link opens over a valid saved slot; the box shows unticked and the notice reads "Opened a shared link. Your saved month is still kept. Tick the box to replace it with this month." `saveSlot()` now writes only when `slotWriteAllowed({checked, deepActive, held})` is true, so the first gesture clearing `deepActive` no longer replaces the saved month. Ticking the box while held asks "Replace your saved month with the month on screen?" (always, even unedited); KEEP MY MONTH unticks and leaves the slot unchanged; REPLACE IT writes the on-screen month, ends the hold, and changes the notice to "Saved. This month replaced your saved month."
D. Share link (10.17). `rowsKey(scenario)` in `docs/rules.js` ignores `ghost_delay_days`, `min_buffer` and `name`; `load()` stores `state.sampleRows` when a sample loads; `shareLink()` names the sample when `rowsKey(scenario) === state.sampleRows`, so a delay/cushion/REPLAY change no longer falls back to `demo` or the "not your own rows" sentence.
E. QIF dates (7.24, 7.25). `qifDateToIso` strips all whitespace before matching and reads a one-digit apostrophe year as 2000+digit (three-digit years rejected; two- and four-digit unchanged). New pure `qifScan(text)` returns `{rows, skipped}`; `qifToRows` delegates to it. The status line appends "Read N QIF records, skipped M that had no readable date, amount or payee." only when M > 0.
F. Judges page (6.51). `_wrap_tables` counts regions per heading; the first keeps the heading text, later ones get ", table N", so the two "Resurrection" tables no longer collide. Regenerated `docs/judges.html` with the script (JUDGES.md untouched). axe-core 4.9.1 with every rule enabled reports 0 violations at 390x844 and 1366x768 (`evidence/judges-axe-session-14.txt`).

KIRO.md: the three exact replacements from the session prompt (Custom agents paragraph; the hooks-table and label-table counts to 54 through session 13; "current build's result"). Recount confirmed: 54 `hook=financial-agent-save` entries in `evidence/hook-runs.log` dated up to 2026-12-04 08:30, split 3/11/4/17/5/1/2/3/7/1 by session, matching the prompt.

The layout-regression hook fired by itself during this session (21 `hook=layout-agent-save` entries in `evidence/hook-runs.log` on 2026-12-04 from my `docs/` saves), so no manual log entry was written by hand.

Final counts: `python3 -m pytest -q` 370 passed (was 359; 11 Session 14 tests added); `python3 scripts/check_sample.py` prints on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00; `python3 scripts/layout_check.py` PASS at all 13 widths; `python3 scripts/smoke_test.py` passes with the new Session 14 blocks (`evidence/smoke-session-14.txt`, `evidence/layout-check-session-14.txt`). `docs/` still carries no stamp other than `?v=16` and no tag other than b16. Sessions 11–13 checks still pass.

## Session 19 — four review additions (spec first, tests failing first)

Four small additions from an outside review of Build 16, done spec-first with the tests written and
failing before any implementation (`evidence/session-19-first-run.txt`): 12 unit tests in
`tests/test_rules_js.py` failed on missing `customBufferProblem`/`buildPlanText` and the new
deep-link buffer rule, and `scripts/smoke_session19.py` stopped at Part A because the cushion select
had no "Custom..." option. No Python engine file was touched: `model.py`, `engine.py`, `optimizer.py`
and `api.py` are byte-identical to commit 019ef32 by sha256sum. All new money decisions are pure
functions in `docs/rules.js`; JavaScript never does money arithmetic.

- **Part A, custom safety cushion (Requirements 9.11, 10.18).** Added `customBufferProblem(value)` to
  `docs/rules.js` (whole dollar 0–1000, else a readable error), a fifth `Custom…` option plus a
  hidden whole-dollar input `#buffer-custom` in `docs/index.html`, and the wiring in `docs/app.js`
  (`paintBuffer`, `applyCustomBuffer`). `parseDeepLink`/`buildDeepLink` now accept any whole dollar
  0–1000 for `buffer` (an out-of-range or non-integer value is named in `ignored`). The existing
  deep-link buffer tests were updated to the new rule.
- **Part B, downloadable action plan (Requirement 6.53).** `buildPlanText(ctx)` in `docs/rules.js`
  builds the plan only from strings the engine returned or the page shows; `app.js` adds a `SAVE PLAN`
  button (`#btn-plan`, ≥44 px) shown only on a feasible replay with at least one move, and downloads
  `payday-replay-plan.txt`.
- **Part C, one-click Resurrection (Requirement 6.54).** New `docs/sample-1986.qif` (an original
  `!Type:Bank` Quicken file with padded `D10/ 1'85` dates, five months, recurring rent/hydro/phone and
  two monthly paychecks) and the paired base month `docs/sample-1986.json`. A `1986 DEMO` button reads
  the QIF through the real path (`qifToRows` → CSV → `api.run_bills` → `api.run_add_bills`), loads the
  month, turns 1986 VIEW on, sets delay 2 and runs REPLAY, with a status line "Read 20 QIF records
  from a 1986-style file, found 3 bills and 2 paychecks." The resulting lows and ending are pinned by
  the Python engine in `tests/test_sample_1986.py` (on-time $20.00, ghost -$5.00, replay $215.00,
  ending $1,095.00), never hand-typed in the page.
- **Part D, sticky controls never cover focus.** `docs/style.css` gives the scroll container
  `scroll-padding-bottom` equal to the sticky bar height (128 px desktop, 118 px phone). To keep the
  REPLAY verdict in view at every height, `scrollResultIntoView` now measures the usable height as the
  viewport minus the bar before choosing the centre-vs-top scroll (so the added bottom padding never
  pushes the verdict off the top).

Final counts: `python3 -m pytest -q` 448 passed, 1 skipped (was 433; 15 tests added across
`tests/test_rules_js.py` and `tests/test_sample_1986.py`); `python3 scripts/check_sample.py` still
prints on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00; `python3
scripts/layout_check.py` PASS at all 13 widths; `scripts/smoke_test.py`, `scripts/smoke_extra_life.py`,
`scripts/smoke_transport.py`, `scripts/smoke_files.py` and the new `scripts/smoke_session19.py` all
pass (the last saved to `evidence/smoke-session-19.txt`, axe 0 violations in every new state). `docs/`
carries no stamp other than `?v=16`; the new `sample-1986.qif` and `sample-1986.json` are fetched as
`?v=16`. No commit, push or tag was made; committing is left to a human.
## Session 20 (review): two Build 17 screenshot polish items (Parts A and B)

Reviewed Build 17 (tag kiroween-submission-2026-12-04-b17, commit 27aeb0c, every asset stamped `?v=17`) and fixed the two interface bugs the screenshots showed, each spec-first with its tests failing first. No financial logic changed: `docs/py/model.py`, `engine.py`, `optimizer.py` and `api.py` are byte-for-byte unchanged (sha256 recorded before and after); no result, verdict, proof sentence or sample number moved; `check_sample.py` still prints on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00. No money arithmetic in JavaScript. README.md, JUDGES.md, KIRO.md, docs/judges.html and docs/kiro-share.json were not touched. Every `?v=17` stamp (51 in docs/) and b17 link is unchanged; the inline SVG icons are not files, so they carry no stamp.

Spec first. Appended acceptance criteria 6.55 (missing button glyphs) and 6.56 (GOT IT under the sticky bar) to requirements.md, a design note for each part to design.md, and tasks 123–126 to tasks.md.

Tests first. Added `tests/test_glyphs.py` (a standard-library TrueType cmap format-4 reader; collects every button-label character from `docs/index.html` and `docs/*.js`, decodes entities, and fails on any code point Press Start 2P does not map) and `scripts/smoke_session20.py` (imports `serve`, `pick_sample`, `accept_if_asked`, `ensure_axe`, `axe_state` from `scripts/smoke_test.py`, copies its style and `CHROME` handling). The first run, with both tests failing before any implementation, is saved in `evidence/session-20-first-run.txt`: the glyph test flagged `extra-life.js` EXTRA LIFE `&#10022;` (✦ U+2726) and HAUNT ALL `&#9760;` (☠ U+2620) as outside the font cmap, and the smoke test asserted the two buttons carried no inline SVG icon.

Part A (6.55). `docs/extra-life.js`: the EXTRA LIFE and HAUNT ALL buttons dropped the two non-font entities and now render an original inline pixel-grid SVG icon (a pixel heart and a pixel ghost), `aria-hidden="true"`, `width/height: 1em`, filled with the Shadow colour `#070A14` from `.kiro/steering/visual-design.md`, `shape-rendering="crispEdges"` for hard pixel edges; the ghost's eyes are empty grid cells so the gold button face shows through (no second colour). The buttons' visible text and `aria-label` are unchanged, so their accessible names are unchanged. `docs/extra-life.css` gained a `.btn-ico` rule (inline-block, small right gap, baseline nudge). The REPLAY button keeps its `&#9654;` ▶ because U+25B6 is in the font cmap.

Part B (6.56). At rest on a short phone the three-steps card's GOT IT button (`#steps-x`) sits low in the Timeline panel (y≈700 at 390x844) while `.play .controls` is `position: sticky; bottom: 0` with its top at y≈726, so the bar painted over the button, exactly the screenshot. Without redesigning the bar or the card, `#steps-x` in `docs/style.css` gets `scroll-margin-bottom: 150px`, so any `scrollIntoView` and the browser's focus-driven scroll on Tab leave room for the bar below the button and never park it under the bar. `scripts/layout_check.py` was re-run after each `docs/*.css` save (PASS at all 13 widths; the layout-regression hook also appended its own runs to `evidence/hook-runs.log`).

Verification, all green: `python3 -m pytest -q` 436 passed, 1 skipped (was 433; +3 from `tests/test_glyphs.py`); `python3 scripts/check_sample.py` prints the pinned numbers; `python3 scripts/layout_check.py` PASS; `python3 scripts/smoke_test.py`, `python3 scripts/smoke_extra_life.py`, `python3 scripts/smoke_transport.py`, `python3 scripts/smoke_files.py` all pass unchanged; `python3 scripts/smoke_session20.py` passes (saved to `evidence/smoke-session-20.txt`). Both parts finished; neither was left partly built. Scratch probe scripts in `/tmp` were deleted.
