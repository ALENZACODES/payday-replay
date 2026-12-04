# Design Document

## Overview

Payday Replay is a static site in `docs/` served by GitHub Pages. Python modules in `docs/py/` hold all financial logic. The browser loads a pinned Pyodide release, copies the Python modules into the Pyodide file system and calls one JSON function. JavaScript only draws the interface and never does money math.

## Architecture

```mermaid
flowchart LR
  UI[index.html + app.js] -->|scenario JSON| API[api.py run]
  API --> M[model.py validate]
  M --> E[engine.py simulate]
  M --> O[optimizer.py replay]
  O --> E
  API -->|result JSON| UI
  UI --> S[Save file / browser slot]
```

## Components

| Module | Responsibility |
| --- | --- |
| `model.py` | Frozen dataclasses, dollar to cent parsing, validation |
| `engine.py` | Day by day simulation, outflows before inflows, ghost delay, and the running balance after each entry (outside Kiro) |
| `optimizer.py` | Exhaustive search over authorized schedules and ranking |
| `api.py` | JSON in, JSON out, error list on invalid input |
| `app.js` | Register editor, chart, controls, save files |
| `audio.js` | Web Audio sound effects and a quiet loop (built outside Kiro) |
| `bills.js` | IMPORT BILLS dialog: reads CSV, PDF and pictures in the browser (built outside Kiro) |
| `bills.py` | Finds recurring bills in CSV text or statement text lines, with a sign choice, a date format choice and no merging of different bills (built outside Kiro) |

## Data contract

Input scenario:

```json
{
  "name": "Student month",
  "start_balance": "540.00",
  "horizon_days": 30,
  "ghost_delay_days": 2,
  "transactions": [
    {"id": "pay", "label": "Paycheck", "amount": "600.00", "day": 8, "kind": "income", "delayable": true},
    {"id": "phones", "label": "Headphones", "amount": "-95.00", "day": 3, "kind": "flexible", "alt_day": 11}
  ]
}
```

Output: `ok`, `errors`, `baseline` (on time and ghost timelines), `replay` (feasible flag, schedules checked, moves, replayed timelines, ending balances).

## Algorithms

**Simulation.** Bucket transactions by day. For each day d from 1 to the horizon: balance plus outflows of d gives the daily low, then plus inflows of d gives the end of day balance. Worst balance is the minimum of the start balance and all daily lows.

**Ghost.** Copy the register, add the delay to every delayable deposit. Deposits pushed past the horizon are listed in `outside_window` and do not post.

**Replay.** For k flexible expenses, enumerate all 2^k bitmasks with `itertools.product`. For each, apply moves and simulate every selected timeline. Rank key: `(changes, -min_worst, total_shift, moved_ids)`. Exact, deterministic, at most 1,024 schedules times 2 timelines times 60 days.

## Design decisions

1. Integer cents everywhere. Floats never touch money.
2. Outflows before inflows on the same day. This is the conservative choice; a bill can clear before a deposit.
3. One alternative day per flexible expense. It keeps the search exact and the advice easy to follow.
4. Python in the browser. Judges can run it with a link; there is no server to pay for.
5. Deposits never move in the optimizer. The optimizer enumerates schedules over flexible expenses only. Delayable deposits shift in Ghost Mode (the Engine adds the ghost delay to their posting day), but no replay schedule ever changes a deposit's day.
6. Strict dollar parsing. Only plain amounts are accepted (optional sign, optional leading $, correct thousands grouping, up to two decimal places). Scientific notation, misplaced commas and embedded symbols are rejected. Any single amount above $10,000,000.00 is also rejected to stay within JavaScript's safe integer range.
7. The buffer is one number, `min_buffer`, carried as `buffer_cents` on the scenario. "Safe" means worst balance at or above the buffer, so the whole feasibility test is one comparison changed from `>= 0` to `>= buffer_cents`. With the default buffer of 0 the comparison is identical to before, so every existing result is byte for byte unchanged. The buffer is saved only when it is not 0, so old save files stay byte-identical.
8. The stress test is a read-only loop over delays 0 to 5. It builds a throwaway copy of the scenario with the ghost delay set to each value and calls the same `replay`, so there is one code path for money math and the user's scenario is never mutated.

## Payday stress test

`api.stress_test(data)` validates the scenario once, then for each delay in 0..5 it makes a copy of the scenario with `ghost_delay` set to that delay (delay 0 means the on time timeline only) and runs `optimizer.replay` on the copy. Each row carries `delay`, `safe` (the replay is feasible against the buffer), `changes`, `worst`, `moves` (labels only) and `outside_window_labels` (deposits the delay pushed past the horizon, named). `max_survivable_delay` is the largest `d` such that rows 0..d are all safe, or `null` when delay 0 is not safe. The loop never touches the input scenario; it reads values and constructs new `Scenario` copies. Income marked not delayable never shifts, because the engine already honors the `delayable` flag when it applies a delay.

`api.run_stress(text)` is the browser wrapper: JSON in, JSON text out, never raises, same shape as `api.run`.

Validates: Requirements 8.1 to 8.7.

## Minimum cash buffer

`model.parse_scenario` reads `min_buffer` (dollars) with the same `to_cents` grammar as `start_balance`, requires 0 to 1000.00, defaults to 0, and stores it as `buffer_cents` on the `Scenario`. `optimizer.replay` compares each schedule's worst balance against `sc.buffer_cents` instead of 0 when deciding feasibility and when counting days below the line; with a buffer of 0 the comparison and the day counts are identical to before.

When no schedule is feasible, `api.analyze` adds a `shortfall` dict for the closest option: `lowest` (the closest option's worst balance across the timelines on screen), `first_day` (the first day its balance drops below the buffer on any on-screen timeline), `days` (days below the buffer on its worst timeline), `cash_needed` (`buffer_cents - lowest`, never negative) and `buffer` (the buffer in cents). The message names the buffer. The shortfall text is informational and names no borrowing product.

The save file round-trips `min_buffer`, written only when it is not 0 so files saved before this change stay byte-identical.

Validates: Requirements 9.1 to 9.5.


## Deep links (Requirement 10)

`parseDeepLink(search)` in `docs/rules.js` is a pure function: query string in, `{sample, delay, buffer, replay, evidence, ignored}` out. It reads parameters with `URLSearchParams`, so a repeated parameter resolves to its first value. Only `sample`, `delay`, `buffer`, `replay` and `evidence` are recognised; every other key (including `v`) is ignored silently. A recognised key with a value outside its set is dropped from the result and appended to `ignored` as a `{param, value, reason}` record so the interface can name it.

- `sample`: `demo` or one of the six scenario ids. Any other value is ignored. `demo` is the default when at least one recognised parameter is present and `sample` is absent, and `null` when no deep-link parameter is present at all (so a bare URL keeps today's behaviour).
- `delay`: integer 0 to 5. `buffer`: one of 0, 25, 50, 100. `replay`: exactly `1` to `true`. `evidence`: exactly `1` to `true`.

`app.js` calls `parseDeepLink(location.search)` once in `main()`. When any recognised parameter is present (`sample` resolved, or any of delay/buffer/replay/evidence set, or any ignored entry) the boot screen auto-advances after Python is ready instead of waiting for PRESS START: `boot()` resolves its promise without a click, sound stays locked (no `audio.unlock`/`sfx.start`) until the first real key or pointer gesture, which a one-shot listener then unlocks. The chosen sample loads, the delay and buffer are applied, REPLAY is pressed if asked, the evidence dialog opens if asked, and any ignored parameters print one notice each in the result area ("Link setting delay=9 was ignored. Delay must be 0 to 5.").

Validates: Requirements 10.1 to 10.10.

## Cushion line and warning-coloured replay low (Requirement 9.7, 9.8)

`renderChart` draws the ZERO line as today. When `state.result.shortfall` carries a `buffer` above 0 (or the scenario's `min_buffer` is above 0), it also draws a dashed horizontal line at the cushion in the Mist colour with a "CUSHION $N" label; at buffer 0 no cushion line is drawn. The replay low score (`s-replay`) and the replay timeline line use the warning colour (Danger) instead of the success colour (Replay) when the replay worst balance is below the cushion, even when it is at or above zero. This is one comparison, `rep.worst < bufferCents`, with `bufferCents` read from the result. Contrast stays at or above WCAG AA because Danger `#FF8994` on the panel background already meets AA.

Validates: Requirements 9.7, 9.8.

## Invalid field marking (Requirement 6.25)

`api.run` returns an `errors` list of readable strings. `app.js` maps each error to the field it concerns (amount, day, alt_day, label of a row, or the starting balance / horizon / buffer) and sets `aria-invalid="true"` plus `aria-describedby` on that input, pointing at a per-field message node that reads the real error for that field (Session 11, Requirement 6.38). CSS on `[aria-invalid="true"]` draws a red outline of at least 2px, so the cue is not colour alone (an outline, plus the describing text). When a later analyze pass returns without that field's error, `aria-invalid` and `aria-describedby` are removed. The four cases exercised are a register amount `abc`, a day of 45 (out of 1..horizon), an empty description and a non-numeric starting balance.

Validates: Requirement 6.25.

## RETRY warning position (Requirement 6.26)

`showSampleWarning` prepends the warning box to the Timeline panel (`section.play`), before the register and chart in reading order and inside the first screen at 1024x768, rather than deep inside the result area. Focus is not moved to it, so a keyboard user is not pulled away from where they were. The RETRY button still re-fetches `sample.json` and loads the sample on success.

Validates: Requirement 6.26.


## Narrow-width layout and build stamping (Session 10, Requirement 6.27–6.32)

**Score amounts on one line (6.27).** `.score b` gets `white-space: nowrap`. The longest amounts a tile ever holds are the demo month's `-$130.00` and the sample statement month's `-$564.02`, both Press Start 2P. Below 375 px the amount font size drops (22 px → 16 px at ≤768 px already; a further step at ≤374 px) so `-$564.02` fits the two-column tile at 320 and 360 px. The smoke test, at every width in the list, checks each `.score b` is one line (`offsetHeight ≤ 1.5 × line-height`) and does not overflow its `.score` tile.

**Delay buttons inside the panel, axis labels not overlapping (6.28).** `#delay-btns` wraps (`flex-wrap: wrap`) and, below 360 px, the buttons shrink (narrower fixed width) so the "+5" button's right edge stays inside the Ghost Mode panel's content box at 320 px. The chart's day axis labels (`Start`, `D05`, `D10`, …) are thinned at narrow render widths: at small chart widths only every second multiple-of-five label is drawn and `Start` is shortened, so no two axis `<text>` boxes overlap. The smoke test checks each delay button's right edge is within its panel's content box at every width, and that no two chart axis text bounding boxes overlap at every width.

**NO SAFE REPLAY caption names the shortfall (6.29).** `replayBalanceNote(result)` in `docs/rules.js` is pure (result in, string out). When the replay is feasible it returns the existing feasible caption. When it is not feasible it looks at the on-time replay timeline (`replay.timelines[0]`, the column shown): if that timeline's worst is below zero it says the on-time balance itself goes short (lowest and day from that timeline); otherwise it names the first other timeline on screen that goes short (the ghost, `replay.timelines[1]`) with its lowest and day, e.g. "Replay balance: the closest option, on time. It goes short in the late-paycheck timeline (lowest -$30.00 on day 11)." `app.js` calls this function instead of its inline string. Unit tested in `tests/test_rules_js.py`; the smoke test checks the wording at `?delay=3&replay=1`.

**Ghost bored copy respects the delay (6.30).** `ghostBoredNote(delay)` in `docs/rules.js` returns the old sentence for delay 0 and "Nothing dips below zero, even with the paycheck N days late. The ghost is bored." for a delay above 0. `app.js` uses it for the no-shortfall message. Unit tested, and a smoke check with an edit that makes a delay above 0 safe.

**Stress tiles legible and spelled out (6.31).** `.stress-btn .st-tag` (SAFE/SHORT) is at least 12 px at every width (the ≤420 px rule that dropped it to 7 px is removed; it stays ≥12 px). The visible move count reads "no moves", "1 move" or "N moves" instead of "N mv". Each tile's `aria-label` already reads the delay, verdict and move count in words and stays that way. The smoke test reads the computed `font-size` of `.st-tag` at 320 and 1366 px and asserts ≥12 px.

**One build number everywhere (6.32).** `BUILD` in `docs/app.js` becomes `"15"`. Every static `import` and `fetch` in every `docs/*.js` file carries `?v=15` (literal or `?v=${BUILD}`), including `bills.js`'s import of `rules.js` and its fetches of `sample-statement.csv` and `sample-month.json`, and `app.js`'s `assets/ghost.svg` reference on the chart. Every local `src`/`href` in `docs/index.html` carries `?v=15`, the `<meta name="build">` is `15`, the footer reads "Build 15, Dec 4 2026", and any `og:image` or icon link is stamped. Every `url()` in `docs/style.css` (the two `@font-face` sources) carries `?v=15`. `tests/test_build_version.py` is widened to fail if any static import or fetch in any `docs/*.js` lacks the stamp, any local `src`/`href` in `index.html` lacks `?v=15`, any `url()` in `style.css` lacks `?v=15`, the meta tag or footer differs from `BUILD`, or `BUILD` differs across files. `docs/judges.html` is left alone (generated by `scripts/make_judges_page.py`).

Validates: Requirements 6.27, 6.28, 6.29, 6.30, 6.31, 6.32.


## Session 11 reviewer fixes (Build 16, Requirements 6.33–6.41, 9.9, 9.10, 10.11, 10.12)

**Skip link on deep links (6.33, 10.11).** `boot(auto)` set `state.startedByKeyboard = true` on the auto branch, so `main()` moved focus to the skip link and the gold skip box appeared over the title on every deep link. On the auto branch `state.startedByKeyboard` becomes false and focus goes to the `h1` title (the same path a pointer start takes), so the skip link stays off-screen.

**Verdict scrolled into view at every width (6.34).** `scrollIntoView` ran only under 700 px. The REPLAY handler, the stress-tile handler and the deep-link `replay=1` path now scroll `#result` into view at every width with `{block: "center"}`, dropping the `behavior: "smooth"` when `prefers-reduced-motion` is set, so the verdict, moves and REPLAY LOW tile are inside the viewport at 1024x768, 1280x720, 1366x768, 1440x900 and 1536x864.

**Deep link keeps the save slot (6.35, 10.12).** A deep link loads the demo over a kept slot and `refresh()` called `saveSlot()`, overwriting the saved month. A `state.deepActive` flag, set while a deep link drives the interface and cleared on the first real user gesture, makes `saveSlot()` a no-op until a genuine edit or action. When a save slot exists and a deep link loads, a one-line notice "Opened a shared link. Your saved month is still kept." shows near the top of the result area. Reloading with no query restores the untouched slot.

**Four-digit amounts fit the tile (6.36, 6.27).** The fixed-bills sample shows -$1,020.00, nine glyphs, which ran past the tile at 320–390 px. `markBalances`/`renderResult` set a `data-long` attribute on `.score b` keyed on the rendered string length, and CSS shrinks the Press Start 2P amount by length (a `clamp`/length rule) so every amount in all seven SAMPLE entries fits inside its tile at 320, 360, 375, 390, 768, 1024 and 1366 px. Requirement 6.27's longest-amount text is corrected to -$1,020.00.

**D30 not clipped (6.37).** The last chart day label used `text-anchor="middle"`, so at 320 and 360 px its right half ran past the SVG. `renderChart` draws the final day label with `text-anchor="end"`, keeping its box inside the viewBox.

**Cushion before REPLAY in Ghost Mode (9.9).** Before REPLAY the verdict was "LOOKING SAFE" and green whenever nothing dipped below zero, ignoring the cushion. `cushionVerdictNote(worstBeforeCents, bufferCents)` in `docs/rules.js` is pure: at a cushion above the lowest on-screen balance it returns the under-cushion wording and a `warn` flag, so the pre-REPLAY verdict and colour follow the cushion, not just zero. `app.js` uses it in `renderResult`'s pre-replay branch. Unit tested in `tests/test_rules_js.py`.

**Cushion caption names the timeline (9.10, 6.29).** `replayBalanceNote`'s under-cushion branch (no timeline below zero but still not feasible) picked the minimum-worst timeline yet always said "on time". It now names the timeline that holds the low: "on time" for `timelines[0]`, or "the late-paycheck timeline, N days late" for a later timeline, with the lowest and day from that timeline, reading the ghost delay from the result. Unit tested.

**Invalid-field focus and real errors (6.38).** A new `[aria-invalid="true"]:focus-visible` rule keeps the gold focus ring (gold outline) and adds a red box-shadow as a second cue. The per-field message node and the summary line carry the real error for that field (for example "Amount needs at most 2 decimals, like 12.34") instead of "Check the red box", announced through `aria-describedby`.

**Evidence dialog opens at its top (6.39).** On open the evidence dialog's `scrollTop` is set to 0 and focus moves to its heading, so it never opens scrolled 609 px down.

**Tab order follows reading order (6.40).** The Timeline section (`section.play`) is placed before the register (`section.register`) in the DOM. The desktop two-column layout is kept with `grid-template-areas` (register on the left, play on the right), so visual layout is unchanged while tab order runs header, Timeline, then register. The phone `order: -1` hack is no longer needed.

**Small items (6.41).** The ignored-link notice is prepended to the top of the result area on the first screen. The RETRY warning box carries `role="alert"`. The footer `judges.html` link is stamped `?v=<BUILD>` (the build-version test now fails on any unstamped local href). Field borders use a lighter steel that reaches at least 3:1 against the panel.

**Build 16 stamping (item 12, 6.32).** `BUILD` becomes `"16"`, every `?v=` stamp becomes `?v=16`, the meta tag is `16`, the footer reads "Build 16, Dec 4 2026", and the footer `judges.html` link is stamped. `tests/test_build_version.py` expects 16 and fails on any unstamped local href (including `judges.html`) and any stamp other than `?v=16`. `docs/judges.html` is left alone.

Validates: Requirements 6.33–6.41, 9.9, 9.10, 10.11, 10.12, 6.32.


## Session 12: share link, calendar dates, QIF import (Requirements 10.13, 10.14, 6.42, 7.23)

Three features added spec-first with failing tests saved under `evidence/session-12-first-run.txt`. Build stays at 16; no stamp changes.

### Share link (Requirement 10.13)

`buildDeepLink(state)` in `docs/rules.js` is pure: it takes a small state object (`{sample, delay, buffer, replay, start}`) and returns an absolute URL on `https://alenza.dev/payday-replay/` carrying only the parameters `parseDeepLink` accepts, with the same value sets (delay 0–5, buffer 0/25/50/100, replay only when true, start only when a real ISO date). It is the inverse of `parseDeepLink`: `parseDeepLink(new URL(buildDeepLink(s)).search)` returns the same settings. Default-equal values are left off the URL to keep links short (replay omitted when false, buffer omitted at 0, delay omitted at 0), which still round-trips because the parser treats those as their defaults once another recognised parameter is present. The built link always includes `sample` so the parser recognises the link and defaults everything else correctly.

`app.js` adds a "COPY SHARE LINK" button next to REPLAY. It reads the current sample id (the loaded sample, or none for a hand-edited month), the Ghost delay, the buffer, whether REPLAY is showing, and the start date, builds the URL with `buildDeepLink`, and copies it with `navigator.clipboard.writeText`. When the clipboard API is missing or rejects, it reveals a read-only selectable text field with the link pre-selected. Either way it announces "Link copied" in a polite `aria-live` region. A hand-edited month (no sample id) cannot carry its rows in a deep link, so the button still copies the sample/settings link but the live region says "Share links cover the sample months and settings, not your own rows." No money or math is involved; this is URL text only.

### Calendar dates (Requirement 6.42, 10.14)

`dayLabel(day, startIso)` in `docs/rules.js` is pure: day number (1-based) and an ISO start date in, a string like "day 9 (Dec 12)" out; with an empty/invalid `startIso` it returns "day N" unchanged. The date is built in local time by `new Date(y, m-1, d)` from the parsed ISO parts (never `new Date(iso)`, which parses as UTC and can drift a day), then `day-1` days are added by constructing a fresh local `Date`. Month ends (Jan 31 → Feb 1) and the leap day Feb 29 2028 are covered by the JS `Date` arithmetic and asserted in unit tests. No amount or balance depends on the calendar date; it only decorates day numbers in the daily table, the worst-point/shortfall message and the REPLAY LOW caption.

`app.js` keeps the start date in a new optional "Month starts on" `<input type="date">`. Empty by default, so every existing caption and number is byte-identical. When set, the daily-table row headers, the pre-REPLAY worst-point message and the REPLAY LOW text wrap each "day N" through `dayLabel`. The value is not part of the saved scenario (money is unaffected) but is carried in share links as `start=YYYY-MM-DD`.

`parseDeepLink` gains a `start` key: a value is accepted only when it matches `YYYY-MM-DD` and is a real calendar date (validated by reconstructing it and comparing parts, so `2026-13-40` and `2026-02-30` are rejected). An invalid `start` is dropped and named in `ignored` exactly like `delay=9`.

Validates: Requirements 10.13, 10.14, 6.42.

### QIF import (Requirement 7.23)

`qifToRows(text)` in `docs/bills.js` parses a Quicken `.qif` export. It reads `!Type:Bank` records split on the `^` terminator, taking `D` (date), `T` (amount as written), and `P`/`M` (payee/memo for the description). Dates come in `M/D'YY` (Quicken's two-digit apostrophe form, where `'YY` < 70 is 2000s) and `M/D/YYYY`; both are normalised to an ISO `YYYY-MM-DD` string. Amounts keep their thousands commas and sign as written — **no cents conversion happens in JavaScript**. Each record becomes a row `{date, desc, amount}` in exactly the shape the CSV path feeds Python: `bills.js` turns the rows into a small CSV (`Date,Description,Amount`) and runs it through the existing `api.run_bills(text, "csv", ...)` so `bills.extract` parses amounts to cents with `decimal.Decimal`, applies the same recurring detection, confidence and review table, and merges through the same validation. A positive `T` is money in (income) and a negative `T` is money out, matching the CSV convention after `orient`.

`.qif` is added to the `#bills-file` accept list and to `TEXT_EXT`-adjacent handling (`fileKind` returns `"qif"`, routed to `qifToRows` → CSV). The import dialog gains one line: QIF files from old money programs work too and are read in your browser. OFX is not parsed and is not claimed.

Tests: `qifToRows` is unit tested in Node (`tests/test_rules_js.py`) for record splitting, both date forms, comma amounts and income sign. `tests/test_bills.py` adds a CSV-harness test that runs `tests/fixtures/sample.qif` through `qifToRows` (Node) then `bills.extract`, and a property-style test that generates valid QIF records, converts them with `qifToRows`, and asserts the cents parsed by the Python amount parser match the planted cents (round trip to the same cents, money math in Python only).

Validates: Requirement 7.23.

## Session 13: judges page accessibility and hero screenshots (Requirements 6.43–6.47)

Spec-first with the new tests failing first (saved in `evidence/session-13-first-run.txt`). No financial logic changes; the sample numbers and every Build 16 stamp are unchanged. The b16 submission tag does not exist yet (a human tags releases), so pinning the judges page to it is a documentation/stamp change only.

### Judges page accessibility (Requirements 6.43, 6.44, 6.46)

`docs/judges.html` is generated from `JUDGES.md` by `scripts/make_judges_page.py`; the markdown words are never edited by hand. On a phone, axe-core flagged each horizontally scrollable table wrapper (`div.tw`) as a serious "scrollable region must have keyboard access" violation, and four header cells that `markdown`'s table extension emitted empty (the top-left label cell of each comparison table, and the whole two-cell header row of the storyboard table) as minor "empty table header" violations.

The generator now post-processes its own HTML, so the fix lives in one place and cannot drift from `JUDGES.md`:

1. **Focusable regions.** After wrapping each `<table>` in `div.tw`, every wrapper gets `tabindex="0"`, `role="region"` and an `aria-label`. The label is the text of the nearest preceding `<h2>`/`<h1>` heading in document order; when no heading precedes it, the wrapper is labelled "Table N" (1-based, in document order). A `:focus-visible` rule on `.tw` draws a gold outline (palette Gold `#F9DC89`, the same focus cue links already use), so the region shows a visible focus ring, never colour alone.
2. **No empty `<th>`.** A header row (`<tr>` inside `<thead>`) whose cells are all empty `<th>` is turned into a plain body row: the `<thead>` is dropped (the storyboard table, whose header was two empty cells, becomes a headerless grid of image cells). A header row with a mix of empty and filled `<th>` keeps the row but each empty `<th>` is filled with a visually-hidden but real text label (a `<span class="vh">` naming the row axis, e.g. "Feature") so screen readers read a header and sighted users see the same empty-looking corner. A `.vh` class (off-screen, 1px clip) carries the text without changing the visible layout. The result has no empty `<th>` anywhere.

`evidence/judges-axe-build16.txt` holds the axe result lines for 390x844 and 1366x768; both show 0 violations.

### Stamping and tag pinning (Requirement 6.45)

The `TAG` constant in `scripts/make_judges_page.py` moves to `kiroween-submission-2026-12-04-b16`, and the build stamp moves to `?v=16` for every local reference the page loads: the favicon, the two `@font-face` `url()`s, the top ghost sprite, the PLAY link, and every storyboard image. The existing regex only stamped `assets/` `src`s; it now also stamps the font `url()`s and the favicon/`href` references, and the hard-coded `v=15` strings in the footer and PLAY link are moved to `v=16`. Every `github.com/.../payday-replay/(blob|tree)/<ref>/` link already flows through the `REPO`/`TREE` constants built from `TAG`, so changing `TAG` pins them all to b16. The footer "Build 15" text becomes "Build 16".

This page is out of scope for the `docs/app.js` `BUILD`-stamp test (6.32) because it is generated by a different script; Requirement 6.45 and `tests/test_judges_page.py` cover its stamps instead.

### Hero screenshots (Requirement 6.47)

`scripts/make_screenshots.py` captured `3-replay.png` and `4-no-safe-replay.png` at the default scroll position, which on the 1440x900 capture left the verdict and the REPLAY LOW tile below the fold. Before each of those two captures the script now scrolls `#result` into view (`scroll_into_view_if_needed`) and waits for layout. A new `assert_in_frame(pg, path)` helper reads the bounding boxes of `#verdict` and `#s-replay` and the current viewport, asserts both boxes lie fully inside the viewport rectangle, and raises (so the script exits non-zero) when either is outside. The PNGs replace the existing files in `media/screens`; no new large files are added. The screenshot check is exercised in `tests/test_judges_page.py` by importing the helper and running it against a stubbed page object, so it is tested without launching a browser.

Validates: Requirements 6.43, 6.44, 6.45, 6.46, 6.47.


## Session 14: review fixes (Requirements 6.48 to 6.51, 7.24, 7.25, 10.15 to 10.17)

Root causes, one line each. Controls row: `#btn-share` asks for the whole row (`flex: 1 1 100%`) in a row that never wraps, so the two big buttons shrink below their label width; the row must wrap, and the big buttons must refuse to break their label (`white-space: nowrap`) and share the first row (`flex: 1 1 0`). Verdict: centring a box taller than the viewport hides its top; a pure helper `resultScrollTarget(resultHeight, viewportHeight)` in `docs/rules.js` returns `"verdict"` when `resultHeight > viewportHeight - 24` and `"result"` otherwise, and `.verdict` gets `scroll-margin-top: 12px`. Save slot: `saveSlot()` stops only while `state.deepActive`, which the first gesture clears; a separate `state.slotHeld` flag, set when a deep link opens over a valid saved month, is cleared only by the confirmed tick. Share link: sample identity must depend on the rows, not on `isDirty()`; `state.sampleRows = rowsKey(scenario)` is stored when a sample loads. QIF: strip whitespace from the date before matching and allow one digit after an apostrophe. Judges page: `_wrap_tables` labels each region from the heading before it, so two tables under one heading collide.

No money math changes. No Python engine file changes. All new decisions are pure functions in `docs/rules.js` or `docs/bills.js` so they are unit tested in Node from pytest.


## Session 19: review fixes (Requirements 9.11, 10.18, 6.53, 6.54)

Four small additions from an outside review of Build 16. No Python engine file (`model.py`, `engine.py`, `optimizer.py`, `api.py`) is touched; every new decision is a pure function in `docs/rules.js` so it is unit tested in Node from pytest, and the browser work is interface glue. Money stays integer cents from the engine; JavaScript formats, never computes.

### Part A — custom safety cushion (Requirements 9.11, 10.18)
The `#buffer` select gets a fifth option `value="custom"`. Choosing it reveals a whole-dollar number input (`#buffer-custom`, 0 to 1000). A pure helper `customBufferProblem(value)` in `docs/rules.js` returns the field's error string (or `null`) for a value that is empty, not a whole number, or out of range; the interface sets `aria-invalid` and the real error text the same way `markInvalidFields` does for other fields, and leaves the last good `min_buffer` in force on an invalid value. The engine already accepts any cushion 0 to `MAX_BUFFER_CENTS` (100000), so the scenario's `min_buffer` is just set to the whole-dollar string. Deep links: `parseDeepLink` now accepts any whole dollar 0 to 1000 for `buffer` (not only the four presets); a value out of range or non-integer is dropped into `ignored` with the reason "Cushion must be a whole dollar amount from 0 to 1000." `buildDeepLink` emits the whole-dollar `buffer` when it is non-zero. `applyDeepLink` and the save-slot reload select the preset option when the value is a preset, otherwise select "Custom..." and fill the input. No money arithmetic in JavaScript: `min_buffer` is a dollar string the engine parses with `decimal.Decimal`.

### Part B — downloadable action plan (Requirement 6.53)
A pure function `buildPlanText(ctx)` in `docs/rules.js` takes a context object assembled only from strings the engine returned or the page already shows (month name, delay, cushion label, the four tile strings, the verdict text, and the moves as `{label, fromDay, toDay, fromLabel, toLabel}`) and returns the plain-text plan. It does no money math; the four tile amounts are passed in as already-formatted strings read from the DOM. `app.js` adds a `SAVE PLAN` button (`#btn-plan`, existing `.btn` classes, min-height 44 px) next to the result, shown only when `state.mode === "replay"` and `state.result.replay.moves.length > 0`, and hidden for a no-move REPLAY CLEAR or a NO SAFE REPLAY. Pressing it builds the text with `buildPlanText`, wraps it in a `text/plain` Blob and downloads `payday-replay-plan.txt`. Calendar dates come from `dayLabel` when "Month starts on" is set. For the demo month at +2 the file carries "Headphones", "day 3 to day 11", "Equipment", "day 5 to day 12", "-$130.00" and "$65.00".

### Part C — one-click Resurrection (Requirement 6.54)
A `1986 DEMO` button (`#btn-1986-demo`) sits next to `1986 VIEW`. Its handler reuses the real IMPORT BILLS pipeline, not a shortcut: it `fetch`es `docs/sample-1986.qif?v=16`, converts it to CSV through the same `qifToRows`/qif-to-CSV step `bills.js` uses, runs `api.run_bills` to get the review bills, then `api.run_add_bills` against the paired base month `docs/sample-1986.json?v=16` (the same `pairedBase` idea TRY A SAMPLE STATEMENT uses, so the imported bills join a month that carries the two paychecks and the flexible purchase). It asks `confirmReplace` first, loads the resulting month, turns 1986 VIEW on, sets the delay to 2 and runs REPLAY. A status line under the button reports N QIF records, B bills (the review-table count) and P recurring paycheck day-streams, all counted from `qifScan` rows in JavaScript (no money math: paychecks are grouped by calendar day, not by amount). `docs/sample-1986.qif` is an original `!Type:Bank` QIF with Quicken padded dates over five months; its resulting month's lows and ending are pinned in a pytest that runs the file through `qifToRows` (Node) and the Python engine, never hand-typed in the page. The save slot is only touched through the normal `slotWriteAllowed` path.

### Part D — sticky controls never cover focus (no new requirement number; part of 6.48/6.50 family)
`.play .controls` is `position: sticky; bottom: 0`. To keep a focused element and the score tiles from hiding under it, the scroll container gets `scroll-padding-bottom` equal to the bar height (the bar is capped at 140 px by 6.48, so a fixed value that matches the real bar height is used, measured as about 128 px on desktop and 118 px on a phone). The bar is not redesigned; only scroll padding is added so `scrollIntoView` lands a focused control above the bar at 320x640, 390x844 and 1366x768.

No money math changes. No Python engine file changes.

## Session 20: screenshot polish (Requirements 6.55, 6.56)

Build 17 screenshots showed two interface bugs. Spec-first, with the new tests failing first (saved in `evidence/session-20-first-run.txt`). No financial logic changes; no edit to `docs/py/model.py`, `engine.py`, `optimizer.py` or `api.py`; no result, verdict, proof sentence or sample number changes. No money arithmetic in JavaScript.

### Part A: missing button glyphs (Requirement 6.55)

`docs/extra-life.js` prefixed its two gold buttons with HTML entities that Press Start 2P does not contain: `&#10022;` (✦ U+271F) on EXTRA LIFE and `&#9760;` (☠ U+2620) on HAUNT ALL. The browser fell back to a system font for just that character, which rendered as a stray box/dot before the label in the screenshots. (The REPLAY button's `&#9654;` ▶ U+25B6 is in the font's cmap, so it is fine and unchanged.)

Fix: replace both entities with an original inline pixel-grid SVG icon, `aria-hidden="true"`, sized to the button text (`width`/`height` of `1em`), filled with the Shadow colour `#070A14` from the steering palette (a hard pixel mark on the gold button face). EXTRA LIFE gets a small pixel heart (an extra life); HAUNT ALL gets a small pixel ghost echoing the Ghost Mode sprite. The SVGs are drawn on a coarse integer grid (hard edges, no anti-aliasing paths), consistent with the 16-bit look. The buttons' accessible names are unchanged (the icon is `aria-hidden`, the text label stays).

The guard against regressions is `tests/test_glyphs.py`. It reads the bundled `docs/fonts/PressStart2P-Regular.ttf` cmap with the Python standard library only (a small TrueType `cmap` format-4 parser in the test, no third-party font library), collects every character used in a button label — every `<button>`'s text in `docs/index.html` and every button label string built in `docs/*.js` (the EXTRA LIFE and HAUNT ALL labels, found by a narrow regex on the `<button ...>LABEL</button>` template literals) — resolves HTML entities to their code points, and asserts each code point is mapped by the cmap. An unmapped character (such as the old ✦ or ☠) fails the test. The register hint's `&#9888;` ⚠ is in a `<p>`, not a button, and is out of scope.

Validates: Requirement 6.55.

### Part B: GOT IT under the sticky bar (Requirement 6.56)

The three-steps card (`#steps`) sits inside the Timeline panel above the chart, and `.play .controls` is `position: sticky; bottom: 0`. On a short phone the sticky bar overlaps the bottom of the panel's scrolled content, so the GOT IT button (`#steps-x`) can be covered by the bar, and tabbing to it does not lift it clear because `scrollIntoView` stops when the element is in the layout viewport even if the sticky bar paints over it.

Fix, without redesigning the bar or the card: add `scroll-margin-bottom` to `#steps-x` equal to the sticky bar's height plus a small gap, so any `scrollIntoView` (including the browser's focus-driven scroll on Tab) leaves room for the bar and never parks the button under it. The sticky bar keeps its own `z-index`, so this is purely a scroll-anchoring change. The smoke script checks, at 320x640, 360x740, 390x844 and 1366x768, that after the app is ready the GOT IT button is either fully above the sticky bar already or, once scrolled/focused into view, has its bottom edge above the bar's top edge, and that tabbing focus to it leaves it fully clear of the bar.

Validates: Requirement 6.56.


## Correctness properties

1. **Conservation.** Ending balance equals start plus the sum of all posted amounts.
   Validates: Requirements 1.1, 1.3, 1.5. Test: `tests/test_properties.py::test_conservation_and_ordering` (assert marked `# property 1`).
2. **Ordering.** Every daily low is at most the end of day balance of that day.
   Validates: Requirements 1.3, 1.4. Test: `tests/test_properties.py::test_conservation_and_ordering` (assert marked `# property 2`).
3. **Fixed stays fixed.** No replay moves a fixed expense or any deposit.
   Validates: Requirements 3.1, 3.6, 3.8. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 3`).
4. **Authorized only.** Every move goes to the user's alternative day and nowhere else.
   Validates: Requirements 3.1. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 4`).
5. **Feasible means safe.** A feasible replay has worst balance at or above zero in every timeline.
   Validates: Requirements 3.2, 3.3. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 5`).
6. **Minimality.** No feasible schedule exists with fewer changes than the one returned (checked against an independent brute force oracle).
   Validates: Requirements 3.4, 3.5. Test: `tests/test_properties.py::test_replay_properties and test_optimizer_exact_winning_move_set` (assert marked `# property 6`).
7. **Same money.** Within the horizon, the replay ending balance equals the original ending balance for any timeline where no transactions fall outside the window.
   Validates: Requirements 3.6. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 7`).
8. **A planted bill comes back.** A monthly bill planted in a generated export, in any of several real world shapes (header names, sign conventions, date styles), is returned with the amount that was charged and the right day, and a card payment credit is never returned as a bill. Built outside Kiro.
   Validates: Requirements 7.3, 7.4, 7.5, 7.6. Test: `tests/test_bills_properties.py::test_planted_monthly_bill_is_found` (assert marked `# property 8`).
9. **Dates are never silently misread.** With day numbers up to 12 a slash date can be read two ways. The importer either asks which, or returns the planted due day; with the right format chosen it finds the bill.
   Validates: Requirement 7.12. Test: `tests/test_bills_properties.py::test_slash_dates_are_never_silently_misread`.
10. **Money in never hides a bill.** However many credits a statement has, a planted monthly bill is still found with its amount and day, and a credit never becomes a high confidence bill.
   Validates: Requirements 7.4, 7.14. Test: `tests/test_bills_properties.py::test_credits_never_hide_a_real_bill`.
11. **Two bills stay two bills.** Two units under one landlord name come back as two rows with their own amounts.
   Validates: Requirement 7.13. Test: `tests/test_bills_properties.py::test_two_bills_to_one_landlord_stay_two_bills`.
12. **The running balance agrees with the simulation.** For any generated month, the smallest of the starting balance and the per row balances equals the reported on time low, the last row equals the on time ending balance, and each row moves the balance by exactly its own amount in posting order.
13. **The replay balance agrees with the replay schedule.** For any generated month, the replay row balances (computed by `row_balances` with the replay moves applied, in posting order of the moved days) have a minimum, with the starting balance, equal to the proposed schedule's on time low, and the last row equals its on time ending balance.
   Validates: Requirement 6.13. Test: `tests/test_properties.py::test_row_balances_match_the_reported_low_and_ending`.
   (Properties 8 to 13 were added outside Kiro.)
14. **QIF records round trip to the same cents.** A valid QIF `!Type:Bank` record built with a known amount, when parsed by `qifToRows` in `docs/bills.js` and its amount string fed through the Python amount parser, yields exactly the planted cents, with the sign following T (positive is income, negative is money out). No cents are computed in JavaScript.
   Validates: Requirement 7.23. Test: `tests/test_bills.py::test_qif_records_round_trip_to_the_same_cents`.

## Error handling

Validation returns all errors at once. The API never raises to JavaScript; it returns `{"ok": false, "errors": [...]}`. On invalid input the interface clears results and disables Replay and Save until the register is valid.

## Testing strategy

Pytest unit tests for each module, Hypothesis property tests for the thirteen properties above (1 to 7 with Kiro, 8 to 13 outside Kiro), a sample scenario test that pins the demo numbers, and a headless browser smoke test against the built site.
