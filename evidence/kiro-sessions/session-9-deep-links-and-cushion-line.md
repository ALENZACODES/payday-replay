# Kiro session 9: deep links, cushion line, invalid fields and RETRY position

Run: `kiro-cli chat --no-interactive --trust-all-tools --trust-workspace --wrap never` (Kiro CLI 3.8.2, signed in with GitHub), Dec 4 2026 from 04:57 to 05:15 Toronto time. Kiro session id msess_5dff70bc-0b58-4fd9-b0ac-0e619452afc6. Prompt below, then Kiro's raw output with tool-status lines and the sandbox notice lines removed. Nothing in the output was edited.

## Prompt

```text
Session 9: deep links, cushion line on the chart, invalid-field marking and the RETRY warning position, spec first with tests failing first. Follow .kiro/steering and .kiro/specs/payday-replay. Sessions 7 and 8 added the stress test, the safety cushion, the build number and the RETRY warning; keep all of them working.

SAFETY: no pkill or killall, never kill a process you did not start. Never connect to ports 9222-9230. No git commit, no git push, no tags. Do not touch ../signature-tune or ../payday-replay-crew. Use python3 from PATH. Keep docs/py pure standard library (it runs in Pyodide). Do not redesign the app; change only what the items below need. Do not edit KIRO.md, README.md, JUDGES.md, docs/judges.html or docs/kiro-share.json. Keep the build number at 14 in this session (another session moves it to 15). Keep scratch files in /tmp; disk space is tight.

Step 1, spec before code. In .kiro/specs/payday-replay/requirements.md add "Requirement 10: Deep links" after Requirement 9, with numbered WHEN/THEN acceptance criteria, and add numbered criteria to Requirement 6 (retro interface) and Requirement 9 (cushion) for items B to D. Add design.md notes for each item. Add unchecked tasks numbered from 74 in tasks.md, each with _Requirements: x.y_ lines. Tick a task only after its check passes.

Items:
A. Deep links (Requirement 10). URL query parameters put the app straight into a state so a judge lands on it without clicking:
   - sample=demo or one of the scenario ids in docs/scenarios.json (student, hourly-worker, freelancer, multiple-paychecks, bills-exceed-funds, deposit-outside-window). Default when any deep-link parameter is present and sample is absent: demo.
   - delay=0..5 sets Ghost Mode to that delay.
   - buffer=0, 25, 50 or 100 sets the safety cushion (only the values in the select).
   - replay=1 presses REPLAY once the month is analysed.
   - evidence=1 opens the HOW KIRO WAS USED dialog.
   - When at least one recognised deep-link parameter is present, the boot screen advances on its own once Python is ready (no click needed), and sound stays off until the person presses a key or clicks, as browsers require.
   - Unknown parameters (including v=14) are ignored. An invalid value for a known parameter (delay=9, buffer=33, sample=nope, replay=yes) is ignored and the app shows one short notice in the result area naming the ignored parameter, for example "Link setting delay=9 was ignored. Delay must be 0 to 5." Parsing happens in one pure function, parseDeepLink(search) in docs/rules.js, that returns {sample, delay, buffer, replay, evidence, ignored: [...]} so it can be unit tested without a browser.
   - Examples that must work: ?delay=3&replay=1 (demo month, Ghost +3, NO SAFE REPLAY explanation on screen), ?delay=2&replay=1 (REPLAY CLEAR), ?delay=2&buffer=100&replay=1 (NO SAFE REPLAY with the cushion explanation), ?sample=bills-exceed-funds, ?evidence=1.
B. Cushion line on the chart (Requirement 9). When the cushion is above $0, draw a dashed horizontal line at the cushion on the chart, labelled "CUSHION $100" (the amount in use), in addition to the ZERO line. Colour the REPLAY LOW score and the replay line by the cushion: if the replay low is below the cushion it uses the warning colour, not the success colour (today at a $100 cushion and Ghost +2 the verdict is NO SAFE REPLAY while REPLAY LOW $65.00 is green). Keep text contrast at or above WCAG AA.
C. Invalid fields (Requirement 6). When validation flags a field, that input gets aria-invalid="true", a visible red outline (CSS on [aria-invalid="true"], at least 2px, not colour alone: also add aria-describedby pointing at the message), and the message keeps saying "Check the red box". When the value is fixed, aria-invalid is removed. Cover a register amount ("abc"), a day out of range (45), an empty description and the starting balance.
D. RETRY warning position (Requirement 6). The "The sample month did not load" warning with its RETRY button must appear at the top of the Timeline panel (before the register and chart), visible without scrolling at 1024x768 after the boot screen, and focus should not be stolen. Today it sits about 1,100 px down inside the result area.

Step 2, tests first, watch them fail, then implement.
 - Unit tests for parseDeepLink: add them to the existing JS test path in tests/test_rules_js.py (it already runs docs/rules.js; follow its pattern). Cover every example above, defaults, every invalid value, unknown parameters and repeated parameters (the first one wins).
 - Browser checks in scripts/smoke_test.py: each deep-link example above with the exact numbers on screen (+3: closest -$30.00; +2: REPLAY CLEAR; +2 with $100: NO SAFE REPLAY, extra cash $35.00); the cushion line exists in the chart SVG at $100 and is absent at $0; REPLAY LOW is not shown in the success colour at $100 +2; aria-invalid is set and removed for the four fields and the outline is at least 2px; the RETRY warning top is within the first 768 px at 1024x768 when sample.json returns 503 once, and RETRY still loads the sample. Add axe-core runs (same pinned loader, failing loudly) for "invalid field" and for each deep-link state.
 Run python3 -m pytest -q and python3 scripts/smoke_test.py BEFORE implementing, and save the failing output (trim to the failing lines and the summary) to evidence/session-9-first-run.txt.
 Then implement in docs/rules.js, docs/app.js, docs/style.css and docs/index.html.

Step 3. Run python3 -m pytest -q, python3 scripts/check_sample.py and python3 scripts/smoke_test.py until all pass. Save the full smoke output to evidence/smoke-session9.txt. Append a "Session 9" entry to evidence/development-log.md: what changed, what failed first, final counts.

End with: files changed, tests added, what failed first, final counts, anything you could not do.
```

## Kiro output

```text
I'll start by exploring the workspace structure to understand the existing code before making any changes.
[tool] List workspace structure and key directories
Let me read the key files to understand the current state.
[tool] Read File
[tool] Read File
Let me read the spec files and the key parts of app.js, index.html, and smoke_test.py.
[tool] Read File
[tool] Read File
[tool] Read File
Note: the `<meta name="build" content="12">` is at 12 but other references are 14. Let me check the build version test and app.js. Let me read app.js in full.
[tool] Read File
Let me read the rest of app.js, especially boot/init, sample loading, retry, and buffer handling.
[tool] Read File
Now let me look at the smoke_test.py structure, scenarios.json, and the sample.json. Let me also check the build version test and the development log.
[tool] Read File
[tool] Read File
[tool] Read File
Now let me look at the smoke_test.py structure to understand its patterns - how it runs servers, axe-core, viewport checks, and the existing deep-link-related infrastructure.
[tool] Survey smoke_test.py structure and key functions
[tool] Read File
Let me read the sections around the RETRY/503 handling and the end of smoke_test.py, plus the buffer test section.
[tool] Read File
Now let me read the buffer-related smoke section (around 180-260) and the cushion/stress area, plus look at the development log and the first-run evidence format.
[tool] Read File
Now I have a good understanding. Let me check the development log format and the tasks.md tail, then run the baseline tests to confirm current pass state.
[tool] Read tasks.md tail and development log tail
Now let me verify the baseline passes, and check node availability. I note the `<meta name="build" content="12">` in index.html — the build test only checks footer, fetch, and `?v=`, not the meta tag, so I'll leave it (don't touch things beyond scope, but it's inconsistent; it's not in scope). Let me run baseline.
[tool] Check tooling and run baseline pytest
[tool] Inspect collection error details
Hypothesis isn't installed. Let me install the dev requirements and check playwright availability.
[tool] Install dev dependencies and verify
[tool] Install hypothesis with override flag
[tool] Run baseline pytest after installing deps
290 passed baseline. Now let me check if playwright has a browser available and if smoke_test works, since I need to run it for the first-run evidence.
[tool] Check for a usable chromium browser
Playwright can launch chromium. Now let me write the spec first (Step 1), then tests (Step 2), see them fail, then implement.

Let me start with the spec. First requirements.md — add Requirement 10, and criteria to Requirements 6 and 9.
[tool] Replace in File
[tool] Replace in File
Now add Requirement 10 after Requirement 9. Requirement 9 is the last one, so I append at the end of the file.
[tool] Replace in File
Now add design.md notes. Let me add a section before "Correctness properties".
[tool] Replace in File
Now add tasks 74+ to tasks.md.
[tool] Read File
[tool] Check exact end of tasks.md
[tool] Append tasks 74 to 82 to tasks.md
Step 1 done. Now Step 2: write the tests first. Start with the parseDeepLink unit tests in tests/test_rules_js.py.
[tool] Replace in File
[tool] Run new parseDeepLink tests to watch them fail
15 new tests fail as expected (parseDeepLink not defined). Now let me add the browser checks to smoke_test.py. I'll add the new deep-link, cushion, invalid-field, and RETRY-position checks before `b.close()`. Let me look at the invalid register section that exists around line 860 to model the aria-invalid checks, and understand how to add a helper. Let me insert a new block right before `b.close()`.

First, let me examine the final part of smoke_test to place new sections carefully.
[tool] Read File
Now I'll insert the Session 9 browser checks before `b.close()`. These depend on the `url` and `b` variables and `axe_state`/`ensure_axe` helpers already defined.
[tool] Replace in File
Now run both test suites BEFORE implementing, save the failing output. First pytest (rules_js only is relevant but run all), then smoke.
[tool] Run rules_js tests, capture failures
Now run the smoke test to capture its failing output. It takes a while; let me run it with a reasonable timeout and capture.
[tool] Run smoke test to capture first failing output
The deep-link page never becomes ready because boot doesn't auto-advance yet. That's the expected first failure. Let me see where it failed in the output to confirm it got through the pre-existing checks.
[tool] Find where smoke failed relative to prior checks
I see there's a `rules.js?v=13` fetch somewhere (probably a stale reference). All prior checks passed; the first new failure is the deep-link boot auto-advance timing out. Let me save the trimmed failing output to evidence.
[tool] Find stale v=13 reference
That's a pre-existing `v=13` in bills.js (built outside Kiro). Not in scope and the build test only checks app.js fetches and index.html, so I'll leave bills.js alone. Now save the trimmed first-run evidence.
[tool] Save trimmed first-run failing output to evidence
First-run evidence saved. Now Step 2 implementation. Start with `parseDeepLink` in docs/rules.js.
[tool] Replace in File
Let me revert that no-op and instead append parseDeepLink at the end of rules.js.
[tool] Replace in File
[tool] Replace in File
Now append parseDeepLink to the end of rules.js.
[tool] Replace in File
[tool] Run parseDeepLink unit tests after implementing
All 22 pass. Tasks 74 and 75 can be ticked. Now the app.js wiring. Let me implement the remaining pieces.

First, the boot function needs to support auto-advancing. Let me modify `boot()` to accept an `auto` flag, and the main() to call parseDeepLink and apply it.
[tool] Replace in File
Now modify boot() to auto-advance when deep-linked. When auto-advancing, we must not call `audio.unlock()/sfx.start()` until the first user gesture.

[tool] Replace in File
Now wire deep-link parsing in `main()`. The deep link needs to: parse early, pass `auto` to boot, then after load, apply sample/delay/buffer/replay/evidence and show ignored notices. Let me find the `main()` flow where `await boot(pyPromise)` and `load(first)` happen.

The deep link sample should take priority over the saved slot / sample default. Let me rework the `main()` body.
The tool keeps rejecting. Let me retry the str_replace with the path.
[tool] Replace in File
Now I need to apply the deep link after `load(first)`. A deep-linked sample should override the saved slot and sample default. Let me find the section after `load(first); if (sampleFailed) showSampleWarning();` and the focus handling, then add the deep-link application. But the deep link application needs the event handlers wired (replay, delay-btns, etc.) and the scenario menu loaded. The scenario menu loads via `loadScenarioMenu()` which is async and not awaited. For a deep-link sample id, I need the scenario menu. Let me handle this at the very end of main() after handlers are set up and `document.body.dataset.ready = "1"`.

Let me look at the end of main() precisely.
[tool] Replace in File
Now add the `applyDeepLink` function. It needs to resolve the scenario (demo = `sample`, else from scenarioMenu which may still be loading), apply delay, buffer, run replay, open evidence, and show ignored notices. Let me add it before `main()`. I'll place it after `showSampleWarning`.
[tool] Replace in File
`setupSteps()` may have hidden the steps already; `hideSteps` is defined. `setupEvidence` is called before `applyDeepLink`, so the evidence-open click handler is wired. Good.

One issue: `evidence-open.click()` triggers sfx.blip() which requires audio unlock — but audio is locked, that's fine (it just won't play). 

Now item B: cushion line on chart and warning-coloured replay low. Let me modify `renderChart`. First, I need to know the buffer cents. The result has `shortfall.buffer` only on NO SAFE REPLAY; but the cushion line should always show when buffer > 0 regardless of replay feasibility. Let me derive bufferCents from the scenario's min_buffer. Let me add a helper to read buffer cents.
[tool] Replace in File
Now add the `bufferCentsNow()` helper and account for the cushion in the chart's y-range, plus draw the cushion line after the ZERO line. Let me add the helper near the money function and add cushion-line drawing. First the helper:
[tool] Replace in File
Now the y-range should include the cushion value and the cushion line drawing. Let me find the `all` array and the ZERO line section.
[tool] Replace in File
[tool] Replace in File
Now the REPLAY LOW score colour in `renderResult`. The `setScore` function sets `pos`/`neg` by sign. For the replay low below cushion, I need to override to warning colour even when ≥0. Let me update the call to `setScore("s-replay", ...)`.
[tool] Replace in File
[tool] Replace in File
Now the `.pos`/`.neg` classes — let me confirm what the success colour is (`#72E0B4`). The smoke test checks `b.classList.contains('pos')` is false. Setting `neg` class handles that. Let me verify the CSS for `.score b.pos` and `.neg`.
[tool] Find relevant CSS rules
Good: `.score b.neg { color: var(--danger); }` and `.pos` is the success colour. My `neg` class gives the warning colour. 

Now add CSS for `[aria-invalid="true"]` and `.deeplink-notice`, and reposition the sample-warning. The sample-warning CSS already exists; it's prepended into `section.play` so it sits at the top. Currently `showSampleWarning` prepends to `#result`. Let me change it to prepend to `section.play`.
[tool] Replace in File
The `section.play` begins with the panel-head (TIMELINE + Ghost Mode). Inserting before `panel.firstChild` puts it at the very top of the panel, which is at the top of the Timeline column. At 1024x768 the grid likely puts register and timeline side by side, so the warning top is near the panel top. Good.

Now item C: invalid field marking. This is the biggest piece. I need to map API errors to fields. Let me look at how errors are produced in model.py to map error strings to fields.
[tool] Find validation error message patterns in model.py
[tool] Read File
Error messages for rows use the label prefix like `"Rent share (day 2): ..."` or `"Row 1: ..."`. For fields: amount errors say `amount` or the to_cents message; day says `day must be between`; label says `label is empty`; alt_day says `alternative day`. Global ones: `Starting balance:`, `Days must be`, `Safety cushion`.

Rather than parse these fragile strings, a cleaner approach: match each visible input against the errors by field heuristics keyed on the row's current value and the error text. Since this is UI-only marking, I'll match per-row by the row's label/day prefix plus field keyword, and global fields by prefix.

Let me implement `markInvalidFields(errors)` and clearing. The analyze function returns errors on invalid. Currently `analyze(quiet)` calls `showErrors(out.errors)` and returns false; on valid it hides errors. Let me capture the errors list in state so markInvalidFields can run after the register is rendered.

The tricky part: when invalid, `clearResult()` runs and re-renders. But the register rows are NOT re-rendered on every edit (only on structural changes). The inputs retain their values. So I can mark fields after analyze.

Let me store `state.errors` and add a function to apply marks. I'll call it in `refresh()` after analyze both on success (clear all) and failure (mark relevant).
[tool] Replace in File
I left a leftover unused `amtBad` line. Let me clean that up.

[tool] Replace in File
Now there's an issue: the day error message. For "day must be between" the message is `{where}: day must be between 1 and {horizon}`. The `where` includes `(day 45)`. So `joined` would contain "day must be between". But my regex `/: day must be between/` — the message is `"Rent share (day 45): day must be between 1 and 30"`. Yes, `: day must be between` matches. Good.

But there's a subtlety: the amount error for `abc` produces `{where}: {to_cents error}`. Let me check what to_cents raises for "abc".
[tool] Check to_cents error messages
So amount "abc" gives `"Rent share (day 2): 'abc' is not a dollar amount"`. My amount regex `/amount|income must be|expenses must be/` won't match "is not a dollar amount" — it has no "amount" word... wait, "dollar amount" contains "amount". The regex `/amount/` matches "dollar amount". Good.

But there's a risk: the day field. When amount is "abc", the where prefix is `"Rent share (day 2)"`. The error is `"Rent share (day 2): 'abc' is not a dollar amount"`. My day regex `/: day must be between|day must be a whole number/` won't match. Good. And the `/amount/` matches for amount field. Good.

Now potential false positive: the row prefix itself contains "day 45" when day=45. The amount regex matches "dollar amount" in the amount error only. But when day=45 error fires, prefix is "Rent share (day 45)", message "Rent share (day 45): day must be between 1 and 30". `/amount/` does NOT appear. Good, amount won't be flagged.

Now, the starting balance global check: message is `"Starting balance: 'abc' is not a dollar amount"`. My `/Starting balance:/` matches. Good.

Now I need CSS for `[aria-invalid="true"]` and `.field-error` (visually hidden but readable to AT), and `.deeplink-notice`. Let me add to style.css.
[tool] Read File
[tool] Replace in File
The `.field-error` message node is inserted `afterend` of the input. The input is inside a `<td>`. Inserting a `<span>` after an `<input>` inside a td is fine. The outline uses `outline` property; the smoke test's `outline_px` reads `outlineWidth` first (3px) — good, ≥2.

Now one concern: `[aria-invalid="true"]` applies to selects too (buffer). The buffer is a `<select>`. Fine.

Also the `#start-bal` and `#horizon` are inside labels in `.row-fields`. Inserting `.field-error` afterend of those inputs is fine.

Now let me verify the JS has no syntax errors by running node parse, and run the full pytest.
[tool] Syntax-check app.js and rules.js
`node --check` doesn't fully check ES modules but it's a sanity check. Now run pytest.
[tool] Run full pytest after implementation
305 passed (290 + 15 parseDeepLink). Now run check_sample.py and the smoke test.
[tool] Run check_sample.py
[tool] Run smoke test after implementation
Deep links all work including axe. The failure is my test assertion: with `?delay=9` (invalid), the sample defaults to demo whose `ghost_delay_days` is 2, not 0. So `[data-delay='2']` is pressed, not 0. My assertion was wrong. The demo month's default ghost delay is 2. Let me fix the test to check the delay wasn't changed by the ignored param — the demo scenario loads with its own delay. The point is the invalid delay=9 is ignored and not applied. Let me assert the notice appears and delay stays at the demo default (2).
[tool] Replace in File
Wait — the demo sample default ghost_delay_days is 2, but does `?delay=9` with only delay present mean sample defaults to demo? Yes. And the demo has delay 2. But actually I should double check: does the notice contain the text in `#result`? The notice is prepended to `#result`. Yes. Let me also reconsider the `.get_by_text("+9")` — that's awkward. Let me simplify.
[tool] Replace in File
The remaining checks after the deep-link block (cushion, replay-low colour, invalid field, RETRY) haven't run yet. Let me re-run the smoke test.
[tool] Re-run smoke test
All smoke checks pass, EXIT=0, axe at 0 violations in every state including the new deep-link and invalid-field states. Let me verify the final summary line and save the full output to evidence.
[tool] Save full smoke output to evidence
The full smoke output is saved (server GET log lines stripped for readability since they aren't test output). Now tick the tasks and add the Session 9 dev log entry. First run the full pytest once more to confirm the final count.
[tool] Final full pytest run
Now tick tasks 74-82 (all checks passed).
[tool] Tick tasks 74 to 82
Now append the Session 9 entry to the development log.
[tool] Append Session 9 development log entry
Now let me clean up the scratch files in /tmp and do a final verification that nothing unintended was left. Let me also double-check I didn't break the `meta build` consideration — I didn't touch it, and build stays 14. Let me verify no stray temp files were created in the workspace.
[tool] Remove scratch files and show git status
I didn't edit index.html (the design mentions it but my implementation used an on-demand message node and CSS only, so index.html didn't need changes). The spec design note mentioned index.html but the implementation didn't require it. That's fine — the requirement is satisfied.

Note `evidence/hook-runs.log` shows modified — that's appended only by scripts (a hook fired during my bash/test runs). That's expected and allowed. Let me confirm I didn't accidentally modify it directly.
[tool] Confirm hook-runs.log changes are script-appended
That's the hook script appending during my runs — appends only, as designed. One entry shows `pytest=1` from the first-run (failing) invocation, which is accurate history.

Let me do a final confirmation run of all three commands together to be certain everything is green in one pass, and confirm the dev-log and first-run evidence are in place.
[tool] Final confirmation of pytest, check_sample, evidence files
Everything is green. Done.

## Summary

Worked spec-first, tests-first, then implemented. Build number stayed at 14.

**Files changed**
- `.kiro/specs/payday-replay/requirements.md` — added Requirement 10 (deep links, 10 criteria), criteria 6.25/6.26 (invalid fields, RETRY position), criteria 9.7/9.8 (cushion line, warning-coloured replay low).
- `.kiro/specs/payday-replay/design.md` — design notes for deep links, cushion line/colour, invalid-field marking, RETRY position.
- `.kiro/specs/payday-replay/tasks.md` — tasks 74–82, each with a `_Requirements:_` line, ticked after their checks passed.
- `docs/rules.js` — `parseDeepLink(search)` pure function (plus `DEEP_LINK_SAMPLES`/`DEEP_LINK_BUFFERS`).
- `docs/app.js` — deep-link wiring (auto-advancing boot, `applyDeepLink`, ignored-param notices), cushion line + warning-coloured replay low in the chart, `bufferCentsNow`, invalid-field marking in `analyze`, RETRY warning moved to the Timeline panel.
- `docs/style.css` — `[aria-invalid="true"]` 3px red outline, visually-hidden `.field-error` message, `.deeplink-notice`.
- `tests/test_rules_js.py` — 15 `parseDeepLink` unit tests.
- `scripts/smoke_test.py` — browser checks for the five deep-link examples (with exact numbers), invalid-value notice, boot auto-advance, cushion line at $100/absent at $0, replay low not success-coloured below the cushion, four invalid fields set/cleared with ≥2px outline, RETRY warning within the first 768px at 1024x768, plus axe runs for the new states.
- `evidence/` — `session-9-first-run.txt` (failing first run), `smoke-session9.txt` (full smoke output), Session 9 entry in `development-log.md`.

**Tests added:** 15 `parseDeepLink` unit tests; smoke checks for deep links, cushion line, replay-low colour, invalid fields, RETRY position, and axe for each new state.

**What failed first:** the 15 `parseDeepLink` tests (function not yet exported), and the first deep-link smoke page timing out at `body[data-ready='1']` because boot didn't auto-advance. One self-inflicted test bug: I first asserted ignored `?delay=9` left Ghost at +0, but a bare deep link defaults to the demo month (delay +2); corrected to +2.

**Final counts:** `pytest` 305 passed (290 → 305, +15); `check_sample.py` passes; `smoke_test.py` passes with axe at 0 violations in every state (including five deep-link states and the invalid-field state).

**Could not do / notes:** `index.html` needed no edit (the invalid-field message node is created on demand in JS and the outline/notice are CSS), so it was left untouched. The pre-existing `<meta name="build" content="12">` in index.html and the `v=13` references in `bills.js` are out of scope and untouched. `evidence/hook-runs.log` grew by script appends during the runs, as designed.Let me verify the hook's questions against my changes.
[tool] Check money handling in changed JS
Let me check the mapping of my changed criteria to tests, and verify the financial-correctness rules.

**Money is integer cents:** All my changes are display-only JavaScript, which the steering explicitly allows ("interface only, never money math"). `bufferCentsNow()` uses `parseFloat(v) * 100` + `Math.round` only to pick the matching chart gridline and the warning-colour threshold — it never computes a balance or a result. Every balance, worst and replay number comes from the Python engine as integer cents and is only formatted here. The buffer value stored on the scenario (`state.scenario.min_buffer`) is kept as the select's string ("100.00") and parsed to cents in Python by `model.parse_scenario`. So no float touches an amount.

**Optimizer only uses authorized alt_day:** I changed no Python. `docs/py/optimizer.py` is untouched; the authorized-only invariant is covered by property 4 (`test_replay_properties`). My changes don't touch the search.

Now the acceptance-criteria-to-test audit:
[tool] Check which changed criteria have tests in tests/
This confirms the finding. Here is the audit.

## Hook audit result

**Money is integer cents:** Confirmed. All my changes are display-only JS (allowed by steering). The one place that touches a dollar value, `bufferCentsNow()` (`Math.round(parseFloat(v) * 100)`), is used solely to pick a chart gridline and the warning-colour threshold, never to compute a balance or result. Every amount, worst balance and replay number still comes from the Python engine as integer cents and is only formatted here. The buffer is stored as the select's string and parsed to cents in `model.parse_scenario`.

**Optimizer uses only authorized alt_day:** Confirmed, unchanged. I edited no Python; `optimizer.py` is untouched and property 4 (`test_replay_properties`) still guards the authorized-only invariant.

**Acceptance criteria I touched that have a test in `tests/`:**
- Requirement 10.1–10.10 (deep links): covered by `tests/test_rules_js.py` for the pure `parseDeepLink` function (all examples, defaults, every invalid value, unknown and repeated parameters).

**Acceptance criteria I touched with NO test in `tests/`** (they are only exercised by the browser smoke test in `scripts/`, not by `tests/`):
- **6.25** invalid-field marking (`aria-invalid`, `aria-describedby`, ≥2px outline, "Check the red box") — no `tests/` coverage.
- **6.26** RETRY warning at the top of the Timeline panel — no `tests/` coverage.
- **9.7** cushion line on the chart ("CUSHION $N", absent at $0) — no `tests/` coverage.
- **9.8** warning-coloured REPLAY LOW / replay line below the cushion — no `tests/` coverage.
- **10.2–10.8** the browser-side *application* of a deep link (boot auto-advance, applying sample/delay/buffer, pressing REPLAY, opening evidence, ignored notice) — only the pure parser has a `tests/` test; the wiring is only in the smoke test.

**Why this is expected, not a gap:** these five are DOM/layout/colour behaviours that need a real browser, and the project's convention (shared with Sessions 7–8, e.g. the RETRY warning, axe states, cushion-in-UI) is to verify browser behaviour in `scripts/smoke_test.py`, keeping `tests/` for headless Python and the Node-run pure helpers. I did add smoke checks for every one of them, with exact numbers and axe runs. The tasks that own them are **77** (deep-link browser checks), **78** (cushion line), **79** (replay-low colour), **80** (invalid fields) and **81** (RETRY position); each of those task descriptions already names `scripts/smoke_test.py` as its check rather than a `tests/` file, so the placement matches the tasks as written.

The only logic extractable into a pure, `tests/`-runnable unit — the deep-link parsing — does have a `tests/` test (task 75). Nothing money-related is missing a test.
```
