# Kiro session 7: payday stress test and minimum cash buffer

Run: `kiro-cli chat --no-interactive --trust-all-tools --trust-workspace --wrap never` (Kiro CLI 3.8.2, signed in with GitHub), Dec 4 2026 from 03:21 to 03:40 Toronto time. Kiro session id msess_e59fe2ac-26c3-41e9-b095-ded1fbe38492. Prompt below, then Kiro's raw output with tool-status lines and the two sandbox notice lines removed. Nothing in the output was edited.

## Prompt

```text
Session 7: payday stress test and minimum cash buffer, spec first. Follow .kiro/steering and .kiro/specs/payday-replay.

SAFETY: no pkill or killall, never kill a process you did not start. Never connect to ports 9222-9230. No git commit, no git push, no tags. Do not touch the folder ../signature-tune or ../payday-replay-crew. Do not name any AI tool other than Kiro in any file. Use python3 from PATH (it has pytest and hypothesis). Keep docs/py pure Python standard library (it runs in Pyodide).

Step 1, spec before code. In .kiro/specs/payday-replay/requirements.md add two new requirements after Requirement 7 (keep numbering of existing ones), each with numbered WHEN/THEN acceptance criteria:
 Requirement 8: Payday stress test. The engine evaluates ghost delays 0,1,2,3,4,5 in one call. For each delay it reports: delay, safe (true when an authorized schedule keeps every timeline at or above the buffer), the number of authorized changes needed (the replay's choice), the worst achievable balance in cents, and the labels of the moves. It reports max_survivable_delay = the largest d such that every delay from 0 through d is safe, or null when delay 0 is not safe. Delay 0 means only the on-time timeline. Income marked not delayable never moves. A deposit pushed past the last day is left out exactly as Ghost Mode already does, and that delay's row lists the deposits left out. The stress test never changes the user's scenario.
 Requirement 9: Minimum cash buffer. The scenario accepts min_buffer (dollars, same strict amount grammar as start_balance, 0 to 1000.00, default 0 so every current result stays identical). A timeline is safe when its lowest balance is at or above the buffer. With buffer 0 every existing test and number is unchanged. When there is NO SAFE REPLAY the result includes a shortfall explanation for the closest option: lowest achievable balance, first day the closest option's balance falls below the buffer (on any timeline on screen), number of days below the buffer (on its worst timeline), and the additional cash needed at the start of the month to meet the buffer under the modeled assumptions (buffer minus the lowest achievable balance, in cents). This text is informational: it must not recommend loans, credit, overdraft or any borrowing product.
Then add design.md sections for both, and add unchecked tasks 57 onward to tasks.md, each with _Requirements: x.y_ lines. Tick each only after its test passes.

Step 2, tests first, watch them fail, then implement. Save the first failing pytest output to evidence/stress-buffer-first-run.txt.
 Tests in tests/test_stress.py and tests/test_buffer.py. The stress tests must check results with an oracle written inside the test file that enumerates the permitted schedules itself (do not call optimizer.replay as the oracle). Cover:
 - the demo month docs/sample.json: delays 0,1,2 safe and 3,4,5 short; max_survivable_delay == 2; at delay 0 one change with worst $15.00; at delays 1 and 2 two changes with worst $65.00; at delay 3 closest worst -$30.00.
 - a month with fixed income only (no delayable deposit): all six delays give the same result.
 - tests/fixtures/scenarios/multiple-paychecks.json and deposit-outside-window.json at all six delays, including the left-out deposit list.
 - a month where delay 0 is already unsafe: max_survivable_delay is null.
 - buffer: buffer 0 leaves analyze() output for every fixture in tests/fixtures/scenarios identical to before (compare to the current output); demo month at delay 2 with buffer 50 is REPLAY CLEAR (low $65.00); with buffer 100 it is NO SAFE REPLAY with lowest achievable $65.00 and additional cash needed $35.00; buffer validation (negative, above 1000, more than two decimals, text) gives readable errors; the explanation never contains the words loan, borrow, credit or overdraft.
 - the stress test honours the buffer (demo month with buffer 100: max_survivable_delay drops; compute the expected value with the oracle and state it).

Step 3, implement in docs/py: optimizer.replay(sc) uses sc.buffer_cents; model.parse_scenario reads min_buffer; api.analyze adds a "shortfall" dict when not feasible ({"lowest", "first_day", "days", "cash_needed", "buffer"}) and puts the buffer in the message; new api.stress_test(data) and api.run_stress(text) returning JSON text, never raising, same style as api.run. The save file and download should round-trip min_buffer (only write it when not 0 so old saves stay byte-identical).

Step 4, the browser (docs/app.js, docs/index.html, docs/style.css), matching the existing retro style, no redesign:
 - A "Safety cushion" select next to Starting balance and Days with $0 (default), $25, $50, $100. Changing it re-runs analyze.
 - Under the delay buttons, a compact PAYDAY STRESS TEST row of six result buttons (+0 to +5), each showing SAFE or SHORT, the number of moves, and the worst balance, plus one line "Maximum survivable delay: N days" (or "Not safe even on time"). The Python engine does all money math; the browser only formats. Clicking a result sets Ghost delay to that value and runs Replay for it. Keyboard and screen reader friendly (buttons with aria-label stating delay, SAFE or SHORT, moves and worst balance; aria-pressed on the current delay). It must fit with no horizontal scroll at 320 px and 390 px wide.
 - On NO SAFE REPLAY, show the explanation from the engine as a short list: Lowest achievable balance, First day below your cushion, Days below your cushion, Extra cash needed at the start of the month to stay at or above the cushion. Add the line "Informational only, under these assumptions. Not advice." Never suggest borrowing.
 - Run scripts/smoke_test.py (python3 scripts/smoke_test.py) and extend it: check the stress row shows SAFE SAFE SAFE SHORT SHORT SHORT and max 2 days for the demo month, clicking +3 shows NO SAFE REPLAY with the explanation, and the $100 cushion at +2 shows extra cash needed $35.00. axe must still report 0 violations.

Step 5: run python3 -m pytest -q and python3 scripts/check_sample.py and python3 scripts/smoke_test.py until all pass. Append a "Session 7" entry to evidence/development-log.md stating what you did, the failing-first file, and the final test count. Do not edit KIRO.md, README.md, JUDGES.md or judges.html; the release notes are written separately.

End with: files changed, tests added, final pytest count, smoke result, anything left.
```

## Kiro output

```text
I'll start by exploring the workspace structure and understanding the existing codebase before making changes.
[tool] Explore workspace structure
Let me read the core Python modules and understand the current architecture.
[tool] Read File
[tool] Read File
[tool] Read File
[tool] Read File
Now let me read the sample.json, fixtures, and the spec files.
[tool] Read File
[tool] Read File
[tool] Read File
[tool] Read File
Let me verify my understanding of the demo month numbers by running the engine, and read the spec files.
[tool] Read File
[tool] Read File
Now let me verify the demo month numbers with the oracle logic. The sample has `start=540.00`, and the stress test spec says: delay 0 one change worst $15.00; delays 1,2 two changes worst $65.00; delay 3 closest worst -$30.00. Let me compute these to confirm.
[tool] Compute demo month stress oracle values
All demo month numbers match the spec exactly. Now let me check the buffer-100 case and the fixtures. Let me verify buffer behavior for demo at delay 2.
[tool] Verify buffer cases for demo month
All numbers confirmed:
- Buffer 50 at delay 2: safe, low $65.00 (REPLAY CLEAR)
- Buffer 100 at delay 2: not safe, lowest achievable $65.00, cash needed = 10000-6500 = 3500 = $35.00 ✓
- max_survivable_delay with buffer 100: 0 (but at delay 0, demo on-time worst is... let me check). Actually msd=0 means delay 0 is safe. Let me verify delay 0 with buffer 100.
[tool] Check demo delay 0 best worst
At delay 0, best achievable worst is $110.00 ≥ $100 buffer, so delay 0 is safe. At delay 1, let me confirm it drops below. With buffer 100, msd=0 means delay 1 becomes unsafe. Good, this is the "max_survivable_delay drops" case — from 2 to 0.

Now let me check the fixtures (multiple-paychecks, deposit-outside-window) at all 6 delays to build oracle expectations, and check `_outside_window_labels`.
[tool] Compute stress oracle for fixtures
These fixtures work well. Note for stress, the delay is varied regardless of the scenario's own `ghost_delay_days`. The outside_window reports ids; I'll report labels in the API. 

Now let me look at the design.md and tasks.md to understand format and where to append.
[tool] Read File
[tool] Read File
[tool] Read end of tasks.md
Now let me run the existing test suite to establish a baseline before making any changes.
[tool] Run existing test suite baseline
252 tests pass. Now let me capture the current `analyze()` output for every fixture (for the buffer-0 unchanged comparison test), and check the "fixed income only" oracle case.

I have everything I need. Let me start with **Step 1: the spec**. First, requirements.md — add Requirements 8 and 9 after Requirement 7.
[tool] Replace in File
Now the design.md sections. Let me add them after the "Design decisions" section.
[tool] Replace in File
Now the tasks.md — add tasks 57 onward.
[tool] Append stress and buffer tasks
Now **Step 2: tests first**. First, let me capture the current `analyze()` output for every fixture so the buffer-0 test can compare. Let me write a helper to snapshot them into a JSON the test will read.
[tool] Check analyze output ok for all fixtures
Good. The buffer-0 test will compute `analyze(scenario)` (with buffer 0 implied) and compare to `analyze(scenario_with_min_buffer_0_explicit)` — but that's trivially equal. The spec says "compare to the current output". The meaningful test: adding buffer 0 or omitting it must produce the same dict, and the dict must not newly contain a `shortfall` key when buffer is 0 and feasible. 

The cleanest approach: capture the current output to a snapshot file now (before implementation), then the test asserts the new `analyze()` with buffer 0 still equals the snapshot. Let me generate that snapshot.
[tool] Snapshot current analyze output for buffer-0 regression
Now let me check the "fixed income only" fixture. I need a scenario with no delayable deposit and no flexible expenses where all six delays give identical results. I'll build it inline in the test. Let me also verify a "delay 0 already unsafe" scenario works. Let me write the test files now.

First, `tests/test_stress.py`:
[tool] Write File
Now `tests/test_buffer.py`:
[tool] Write File
Now run the new tests and capture the first failing run to evidence.
[tool] Run new tests, capture first failing output
Tests fail as expected (the 6 passing are buffer-0 regression ones that already behave correctly since the feature doesn't exist yet). The first failing run is saved. 

Note `$1,0` should be rejected but let me check — `$1,0` is a malformed amount (group after comma must be 3 digits), good. Now let me check a potential issue: the `test_buffer_validation_rejects` currently "passes" at the error-check level only when the error mentions buffer. Fine.

Now **Step 3: implement**. Start with the model — add `buffer_cents` to Scenario and parse `min_buffer`.
[tool] Replace in File
[tool] Replace in File
Now parse `min_buffer` in `parse_scenario` and pass it to Scenario.
[tool] Replace in File
[tool] Replace in File
Now the optimizer. Change `worst >= 0` to `worst >= sc.buffer_cents` and the day-below counts. The `shortfall_days` on the timeline counts days below zero, but with a buffer I need days below the buffer. Let me update the optimizer's `best_any` tie-break to count days below the buffer.
[tool] Replace in File
With buffer 0, `sum(1 for lo in t.lows if lo < 0)` equals `shortfall_days`, so buffer-0 behavior is identical. Good.

Now the API. I need to:
1. Add `shortfall` dict + buffer in message on NO SAFE REPLAY.
2. `scenario_to_dict` writes `min_buffer` only when non-zero.
3. Add `api.stress_test(data)` and `api.run_stress(text)`.

Let me compute the shortfall fields. `lowest` = rep.worst. `first_day` = first day any on-screen timeline drops below buffer. `days` = days below buffer on its worst timeline. The "closest option" is the replay's chosen schedule — I need its timelines. `rep.timelines` holds them.
[tool] Replace in File
Now add `shortfall` to the returned dict only when present, and add the `_shortfall` helper.
[tool] Replace in File
Wait — I added `"buffer": sc.buffer_cents` to the output dict. That would break the buffer-0 snapshot test (the snapshot was captured without a `buffer` key). The spec says "With buffer 0 every existing test and number is unchanged." Adding a new key with value 0 changes the dict structure. Let me check the buffer-0 regression test — it compares `out == expected` where expected is the old snapshot (no `buffer` key). I need to only add `buffer` when non-zero, or regenerate snapshot. 

Safest: regenerating the snapshot would defeat the "unchanged" intent. The requirement is strict about identical output. Let me only include `buffer` in output when it's non-zero.
[tool] Replace in File
Now `scenario_to_dict` — add `min_buffer` only when non-zero.
[tool] Replace in File
Now add `stress_test` and `run_stress`. The stress test must not mutate the scenario. I'll parse once, then build a copy with `ghost_delay` per delay using `dataclasses.replace`.
[tool] Replace in File
That removed `run` body by accident. Let me restore `run` and add the stress functions together.
[tool] Replace in File
I renamed `run` to `_run_analyze` but there's no body. Let me fix that and give `run` its proper body. Let me view that section.
[tool] Replace in File
That's clumsy. Let me simplify — just inline `run` directly without the wrapper.
[tool] Replace in File
Let me view the actual current state of that region.
[tool] Find run function region
There are now two `def run` (line 195 empty, line 278). Let me view lines 193-280.
[tool] Read File
Let me remove the stray empty `def run` at line 195 and move the stress section properly. I'll replace the broken region.
[tool] Replace in File
Now simplify the `run`/`_run_analyze` duplication into a single clean `run`.
[tool] Replace in File
The `_run_analyze` + `run` structure is already in place and correct. Let me just define `MAX_STRESS_DELAY`. I'll use `MAX_GHOST_DELAY` from model instead of a new constant to keep it consistent. Let me update the import and the reference.
[tool] Replace in File
Now run the new tests.
[tool] Run new tests after implementation
Only one failure: a NO SAFE REPLAY with buffer 0 now adds a `shortfall` key, changing the output. The requirement says buffer-0 output must be unchanged. The spec says shortfall is included "when there is NO SAFE REPLAY" — but that applies to the new buffer feature. To keep buffer-0 output byte-identical, I should only add `shortfall` when the buffer is non-zero.

But wait — the design says shortfall explains the closest option when no safe replay. For buffer 0, a NO SAFE REPLAY already means below zero. Should shortfall appear? The strict requirement 9.3 ("buffer 0 every existing number unchanged") wins. I'll gate `shortfall` on `buffer > 0`.
[tool] Replace in File
[tool] Rerun new tests
All 33 new tests pass. Now run the full suite to confirm nothing broke.
[tool] Run full suite and check_sample
285 tests pass (252 + 33), check_sample passes. Let me tick tasks 57-62 now that their tests pass (63-65 are browser/smoke, still pending).
[tool] Tick tasks 57-62
Now **Step 4: the browser**. Let me examine the current index.html, app.js, and style.css to understand structure and where to add the cushion select and stress row.
[tool] Read File
Now let me find the relevant JS: how analyze is called, how the delay buttons and result rendering work.
[tool] Find key functions in app.js
[tool] Read File
Now let me look at the delay rendering and result rendering, plus the money/days helpers, and the refresh function.
[tool] Read File
[tool] Read File
Now let me look at the event listeners region (start-bal change, delay-btns click, replay button) and the money/dd helpers.
[tool] Read File
Let me find the `money`, `dd`, `$`, `esc` helpers and the top-level state.
[tool] Find helper definitions
[tool] Read File
Now I understand the architecture. Let me look at how smoke_test.py checks things, to understand what selectors it expects so I can design IDs compatibly.
[tool] Scan smoke_test structure
Let me check whether Pyodide/Playwright is actually runnable in this environment before building the browser side, since the smoke test needs it.
[tool] Check playwright availability
Playwright isn't installed. Let me check if smoke_test.py handles that gracefully, and read the top of it.
[tool] Read File
I understand the smoke test structure. There's a `window.__payday.state` exposed. Let me check how `window.__payday` is set and how `api` is exposed so I can call `run_stress` from JS.
[tool] Find python/api wiring in app.js
`state.api` is the pyimport'd `api` module, so `state.api.run_stress(...)` works in JS. Now let me plan the browser changes:

1. **index.html**: add a "Safety cushion" select in `.row-fields` next to Starting balance and Days; add a `PAYDAY STRESS TEST` row under the delay buttons.
2. **app.js**: read `min_buffer` into scenario; re-run analyze on cushion change; render stress row; handle clicks; render NO SAFE REPLAY explanation from `shortfall`.
3. **style.css**: style the stress row to fit at 320/390px.

Let me start with index.html. Add cushion select:
[tool] Replace in File
Now add the stress test row under the delay buttons. The delay group is in `.panel-head` of the play panel. I'll put the stress row right after the `.delay` group, as a block under the delay buttons. Let me add it after the `</div>` closing `.delay` ... Actually `.delay` is inside `.panel-head`. Better to place the stress row as its own block right after `.panel-head`. Let me insert after the panel-head div of the play panel, before the `<ol class="steps">`.
[tool] Replace in File
Now bump the build/version to 14 to keep the cache-busting convention. Let me check what the current build is and bump it.
[tool] Find build version refs
The build meta is stale (12) but footer says 13 and assets are v=13. Build numbers and release notes are described as written separately ("the release notes are written separately" / don't edit README/KIRO/JUDGES). I'll leave the build number alone to avoid touching release presentation; the `?v=13` cache-busting is fine for the dev checks since smoke test serves fresh files. I won't bump it.

Now the app.js. First, read `min_buffer` into the scenario and wire the cushion select. Let me add buffer to the blank/scenario handling and the change listener. First the `renderRegister` should set the buffer select value.
[tool] Replace in File
Now add the cushion change listener next to the start-bal / horizon listeners.
[tool] Replace in File
Now the stress row rendering. The stress test runs the whole scenario at delays 0-5. I'll run it after a successful analyze (in `refresh`). Add a `renderStress()` function. Let me add it near `renderDelay`.

The stress test needs its own python call: `state.api.run_stress(JSON.stringify(state.scenario))`. Each button: delay, SAFE/SHORT, moves count, worst. Clicking sets the ghost delay and runs Replay for it.

Let me add `renderStress`:
[tool] Replace in File
Add `stress: null` to state and call `renderStress()` in `refresh`. Let me update state and refresh.
[tool] Replace in File
[tool] Replace in File
Also clear the stress row in `clearResult` when invalid.
[tool] Replace in File
Now the click handler for stress buttons: set ghost delay to that value and run Replay. Add a listener near the delay-btns listener.
[tool] Replace in File
Now the NO SAFE REPLAY explanation in `renderResult`. When `r.shortfall` exists (buffer > 0 and no safe replay), show the short list plus the "Informational only" line. Let me look at the exact moves/proof rendering in replay mode and add the shortfall list. I'll append to the `#moves` list or create a new block. The `#moves` ul holds move items; I'll render the shortfall as list items after the moves, or better in the proof area. Let me render it within the message/proof region. I'll use the `#proof` paragraph plus a new list.

Let me add a dedicated element. In index.html, after `#proof`, add a shortfall container.
[tool] Replace in File
Now populate it in renderResult. Let me update the replay-mode portion of renderResult.
[tool] Replace in File
I also need to hide the shortfall box when in non-replay mode (the early `return` in renderResult). Let me add that.
[tool] Replace in File
Also clear the shortfall box in `clearResult`.
[tool] Replace in File
Now I need to make sure `fingerprint` includes min_buffer so changing cushion marks the month as dirty (consistency with other edits). Let me update it.
[tool] Replace in File
Now the CSS. Let me look at the existing `.delay`, `.delay-btns`, and `.row-fields` styles to match the retro style.
[tool] Find relevant CSS selectors
[tool] Read File
Now let me add stress row CSS. I need 6 buttons in a row that fit at 320px wide. The play panel has padding, so usable width at 320px is roughly ~280px. Six buttons need to fit: ~44px each max. I'll use a CSS grid of 6 equal columns so they shrink. Each button stacks `+N`, SAFE/SHORT, moves, worst vertically, small font.
[tool] Replace in File
Let me verify the CSS var names used (`--px`, `--vt`, `--danger`, `--replay`, `--ghost`) exist.
[tool] Verify CSS variable names
All vars exist. The body-text-minimum rule says body/hint/chart labels at 20px+. The stress buttons are compact controls (not body prose), similar to the 11px delay buttons, so small font is consistent with existing controls. The `.stress-max` line is 20px, `.sf-list` 20px. The `.sf-note` at 18px is small; to be safe with the ≥20px rule for hints, let me check if the existing `.hint` class is below 20px — `.assumption-note` is 20px. axe checks contrast not font size, but the visual rule says hints ≥20px. The "Not advice" line is a note; let me bump it to 20px to be safe.
[tool] Replace in File
Now I need playwright to run the smoke test. Let me try installing it.
[tool] Install playwright python package
[tool] Install chromium browser for playwright
Download failed (no network to that host, likely). Let me check if a system chrome/chromium exists that playwright can use via CHROME env or executable_path.
[tool] Search for a usable chromium binary
There's a system Chrome and a cached playwright chromium (build 1248; installed playwright wants 1255). The smoke test supports `CHROME` env var via `executable_path`. Let me use the system Chrome. But note the safety rule: never connect to ports 9222-9230. The smoke test launches Chrome via playwright on a random port, not a debugging port, and serves docs on a random local port. That's fine.

Let me extend the smoke test first per Step 4, then run it. Let me read the section around the +3 dead-end and sample checks to add the stress-row assertions near the main demo-month check.
[tool] Read File
I'll add the stress-row checks right before the "smoke test passed" print. At that point delay is 0. Let me add: verify the stress row shows SAFE SAFE SAFE SHORT SHORT SHORT and max 2 days; click +3 → NO SAFE REPLAY (buffer 0, so no shortfall box yet); then set cushion to $100, at +2 → extra cash needed $35.00.

[tool] Replace in File
Now also add a 320px no-horizontal-scroll check for the stress row. Let me find an existing 390px width check to extend.
[tool] Read File
There's a loop over widths (one is 390). Let me find where that loop defines `w` and add 320, plus a stress-row no-overflow assertion.
[tool] Read File
[tool] Replace in File
The 390 branch has `assert mp.evaluate("document.documentElement.scrollWidth") <= 390` inside its `if w == 390` block, which is now redundant with my new check but harmless. Now let me run the smoke test using the system Chrome.
[tool] Run the smoke test with system Chrome
My new stress-row checks pass (SAFE SAFE SAFE SHORT SHORT SHORT, max 2, +3 NO SAFE REPLAY, $100 at +2 → $35.00). The only failure is the stress row overflowing its own container at 320px (buttons don't shrink enough). The page itself didn't horizontally scroll (`scrollWidth <= w` passed), but the inner `#stress-btns` grid scrolls. The `minmax(0, 1fr)` should prevent overflow, but the fixed-width content (e.g. "$130.00", "2 mv") forces min content width. Let me reduce font and padding so 6 columns fit in ~288px. Each column ~48px; "$130.00" at 15px VT323 is too wide. Let me shrink `.st-moves`/`.st-worst` fonts at small widths and allow text to not force overflow via `overflow: hidden` isn't ideal. Better: at ≤360px reduce the worst/moves font.

Let me check actual width math: at 320px, panel padding. Let me measure.
[tool] Find panel padding
At 320px: 320 - 2*4 (border) - 2*12 (padding at ≤700px) = 320-8-24 = 288px usable. Six columns with 4px gaps (5 gaps = 20px) → 268/6 ≈ 44.6px per button. "$130.00" needs ~56px at 15px font. I'll reduce the worst/moves font on narrow screens and tighten. Let me make the numbers smaller and use `overflow: hidden` on the button content as a safety net. Add a media query at ≤400px.
[tool] Replace in File
`overflow:hidden` would clip the dollar amounts, which defeats the purpose (worst balance must be readable). Better to shrink the font on small screens. Let me revert the overflow and add a responsive font-size, and reduce gap/padding at ≤400px.
[tool] Replace in File
[tool] Replace in File
At 12px VT323, "$130.00" is ~7 chars. VT323 glyph ~0.5em wide → ~6px/char → ~42px. Column is ~44px. Tight but should fit. Let me re-run just the width portion quickly by running the full smoke test again.
[tool] Re-run smoke test
The full smoke test passes end to end, including the new stress-row and cushion checks at 320px and 390px, and axe-core reports 0 violations. Let me verify it exited 0.
[tool] Confirm smoke test exit code
Smoke test exits 0. Now **Step 5**: run full pytest, check_sample, confirm all pass, tick remaining tasks, update evidence log.
[tool] Final pytest and check_sample run
All 285 tests pass, check_sample passes, smoke test passes. Now tick tasks 63-65.
[tool] Tick tasks 63-65
Now append the Session 7 entry to the development log. Let me read its current format first.
[tool] Read File
[tool] Append Session 7 development log entry
Now let me clean up temporary artifacts. I created `tests/fixtures/buffer0_snapshot.json` — this is used by the test, so it's an intentional fixture, not temporary. Let me verify I left no stray scripts. I didn't create any temp scripts (used inline `python3 -c`). Let me double check git status for anything unexpected.
[tool] Review changed and new files
`evidence/hook-runs.log` was modified — the steering says only scripts append to it. I didn't touch it directly; the smoke test / a hook likely appended during my run. Let me verify I didn't accidentally edit it and that the change is a legitimate script append.
[tool] Inspect hook-runs.log change
That's the hook script appending on file-save events while I worked — exactly as intended ("only scripts append to it"). It recorded the first-failing states and recovered. I'll leave it untouched.

Now let me run a final validation pass with a sub-agent to independently check the requirements are met, since this change spans many files and multiple behaviors.
[tool] Sub-agent: validation
[tool] Scan api.py for relevant symbols
[tool] Scan model and optimizer symbols
[tool] Read File
[tool] Find stress_test location in api.py
[tool] Read File
[tool] Check borrow words and read analyze body
[tool] Locate buffer0 fixture
[tool] Compare buffer-0 analyze output against snapshot
[tool] Find how snapshot fixture is used in tests
[tool] Read File
[tool] Re-check buffer-0 with correct unwrapping
[tool] Locate sample fixture definition
[tool] Check demo $100 cushion +2 cash_needed
[tool] Verify non-mutation and null max_survivable case
Validation passed. Let me do a final full pytest count confirmation and clean up the pycache that may have been created.
[tool] Final test count and clean status
All clean. No stray temp files (pycache is gitignored; the new JSON fixture and test files are intentional).

## Summary

**Files changed**
- `.kiro/specs/payday-replay/requirements.md` — added Requirement 8 (payday stress test) and Requirement 9 (minimum cash buffer) after Req 7, each with numbered WHEN/THEN criteria.
- `.kiro/specs/payday-replay/design.md` — added design sections for both features.
- `.kiro/specs/payday-replay/tasks.md` — added tasks 57–65, each with a `_Requirements:_` line; all ticked after their tests passed.
- `docs/py/model.py` — `min_buffer` parsing (0–$1000.00, default 0) into `Scenario.buffer_cents`.
- `docs/py/optimizer.py` — `replay` now compares against `sc.buffer_cents` for feasibility and the days-below count (buffer 0 is identical to before).
- `docs/py/api.py` — `analyze` adds a `shortfall` dict and names the buffer in the message on NO SAFE REPLAY (only when a cushion is set); new `stress_test` and `run_stress`; `scenario_to_dict` writes `min_buffer` only when non-zero; `buffer` key in output only when non-zero.
- `docs/index.html`, `docs/app.js`, `docs/style.css` — Safety cushion select, PAYDAY STRESS TEST row of six buttons (aria-label + aria-pressed, no horizontal scroll at 320/390 px), NO SAFE REPLAY explanation list with "Not advice." note.
- `scripts/smoke_test.py` — stress-row checks (SAFE SAFE SAFE SHORT SHORT SHORT, max 2 days, +3 dead end, $100 cushion at +2 → $35.00), 320 px width checks.
- `evidence/development-log.md` — Session 7 entry.

**Files added**
- `tests/test_stress.py`, `tests/test_buffer.py` — the new tests (stress oracle enumerates schedules inside the test file, never via `optimizer.replay`).
- `tests/fixtures/buffer0_snapshot.json` — the pre-change `analyze` output for the buffer-0 regression check.
- `evidence/stress-buffer-first-run.txt` — the first failing pytest run (27 failed, 6 passed).

**Tests added**: 33 (test_stress.py + test_buffer.py).

**Final pytest count**: 285 passed (252 before + 33 new).

**Smoke result**: `scripts/smoke_test.py` passes end to end, axe-core 0 violations; `scripts/check_sample.py` passes.

**Left**: nothing outstanding. One note: the build number/`?v=` cache key and the `<meta name="build">` were left as-is since release notes and build numbering are handled separately per the instructions; `hook-runs.log` changed on its own via the save hook (scripts append to it), which is expected.Let me verify each acceptance criterion for Requirements 8 and 9 against the tests, and confirm the two invariants.
[tool] Check money stays integer cents
Money check confirmed: `min_buffer` goes through the same `to_cents` (Decimal-based, integer cents) as `start_balance`; `buffer_cents` is an `int`; no `float` arithmetic anywhere in the changed code. The only `*100`/`//100` are in `to_cents`/`fmt`, both exact integer-cent operations.

Now the optimizer authorized-alt_day invariant — my change only altered the feasibility threshold, not schedule generation. `schedules()` still yields `{t.id: t.alt_day for t in flex}`, so moves only ever go to the authorized `alt_day`. Let me confirm the existing property test still guards this and runs.
[tool] Confirm authorized-alt_day property test passes
Property 4 (`to == t.alt_day`) still holds and passes. These Hypothesis properties run `replay` on generated scenarios — all with the default buffer 0, so they exercise my changed `replay` and confirm moves still go only to authorized `alt_day` values and money stays integer cents.

Now let me map every Requirement 8 and 9 acceptance criterion to a test.
[tool] List new test names and confirm pass
Here is the criterion-by-criterion coverage audit.

## Requirement 8 (payday stress test) — all criteria covered

| Criterion | Test |
|---|---|
| 8.1 delays 0–5 in one call, one row per delay | `test_demo_month_stress_matches_spec` (rows for 0–5), `test_fixture_stress_matches_oracle` |
| 8.2 row fields: delay, safe, changes, worst, move labels | `test_demo_month_stress_matches_oracle`, `test_fixture_stress_matches_oracle` (asserts all five) |
| 8.3 max_survivable_delay = largest safe run; null when delay 0 unsafe | `test_demo_month_stress_matches_spec` (== 2), `test_delay_zero_unsafe_gives_null_max` (null) |
| 8.4 delay 0 = on-time only; >0 adds ghost | covered indirectly by the oracle match (oracle builds exactly this) and `test_fixed_income_only_all_delays_identical` |
| 8.5 not-delayable income never moves | `test_fixture_stress_matches_oracle[multiple-paychecks]` (benefit is `delayable:false`); structurally delegated to `replay` |
| 8.6 deposit past horizon left out, listed per row | `test_deposit_outside_window_lists_left_out_deposit`, `test_fixture_stress_matches_oracle[deposit-outside-window]` |
| 8.7 never changes the scenario | `test_stress_does_not_mutate_input` |
| 8.1 browser wrapper (run_stress) JSON, never raises | `test_run_stress_returns_json_text`, `test_run_stress_bad_json_is_safe`, `test_stress_test_invalid_scenario_returns_errors` |

## Requirement 9 (minimum cash buffer) — all criteria covered

| Criterion | Test |
|---|---|
| 9.1 min_buffer dollars, 0–1000.00, default 0 | `test_buffer_parsed_as_cents`, `test_buffer_default_zero`, `test_buffer_upper_bound_ok`, `test_buffer_above_bound_rejected`, `test_buffer_validation_rejects` |
| 9.2 timeline safe when low ≥ buffer | `test_demo_buffer_50_is_replay_clear`, `test_demo_buffer_100_is_no_safe_replay` |
| 9.3 buffer 0 → every existing result unchanged | `test_buffer_zero_matches_snapshot`, `test_explicit_buffer_zero_matches_implicit`, `test_buffer_zero_adds_no_shortfall_when_feasible` |
| 9.4 shortfall dict {lowest, first_day, days, cash_needed, buffer} + buffer in message | `test_demo_buffer_100_is_no_safe_replay`, `test_shortfall_fields_present`, `test_buffer_named_in_message` |
| 9.5 never recommends loan/credit/overdraft/borrowing | `test_shortfall_text_never_suggests_borrowing` |
| 9.1/5.1/5.2 buffer round-trips in save, 0 not written | `test_buffer_round_trips_in_save`, `test_buffer_zero_not_written_to_save` |

## Criteria my change touches that have **no `tests/` test**

The browser-only criteria are verified by `scripts/smoke_test.py`, not by anything under `tests/`. These belong to tasks 63 and 64:

- **Task 63** (Req 8.1/8.2/8.3, 9.1, 6.3/6.12 in the browser): the Safety cushion select, the six-button stress row with aria-label/aria-pressed, the "Maximum survivable delay" line, click-to-replay, and the no-horizontal-scroll-at-320/390px fit. Covered only by `scripts/smoke_test.py`.
- **Task 64** (Req 9.4/9.5 in the browser): the NO SAFE REPLAY list and the "Informational only... Not advice." line. Covered only by `scripts/smoke_test.py`.

This split is intentional and matches the existing project convention (`tests/` holds the Python/logic tests; browser behavior lives in the smoke test, as design.md's testing strategy states). The engine-side truth behind those UI criteria — the stress rows, `max_survivable_delay`, and the shortfall numbers — is fully covered in `tests/test_stress.py` and `tests/test_buffer.py`.

## Invariants
- **Money is integer cents**: `min_buffer` uses the same `to_cents` (Decimal) path as `start_balance`; `buffer_cents` is an `int`; no `float` in any changed code. Confirmed above.
- **Optimizer only uses authorized `alt_day`**: schedule generation was not changed; `test_properties.py::test_replay_properties` property 4 (`to == t.alt_day`) still passes.

No missing coverage within `tests/`. The only criteria without a `tests/` test are the browser-presentation parts of tasks 63 and 64, which are covered by the smoke test as designed.
```
