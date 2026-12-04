# Kiro session 19: custom cushion, SAVE PLAN, 1986 DEMO and focus above the sticky bar

Run: `kiro-cli chat --no-interactive --trust-all-tools --trust-workspace --wrap never --agent payday-reviewer` (Kiro CLI 3.8.2, signed in with GitHub), Dec 4 2026 from 11:40 to 12:53 Toronto time. The acceptance criteria and the prompt below were supplied; Kiro wrote the spec text it was given into the spec files, then the tests and the code. Prompt below, then Kiro's raw output with tool-status lines and the sandbox notice lines removed. Nothing in the output was edited.

## Prompt

````text
Session 19: four small additions from an outside review of Build 16, spec first with tests failing first. Follow .kiro/steering and .kiro/specs/payday-replay. Start from the current tree (commit 019ef32: Build 16 plus Sessions 14 to 18, every asset still stamped ?v=16; a later release session moves the build number). Do parts A, B, C and D in that order. Finish each part with every check green before starting the next, and say at the end which parts you finished. A partly built part must not be left in the tree: remove it.

SAFETY: no pkill or killall, never kill a process you did not start. Never connect to ports 9222-9230. No git commit, no git push, no tags. Do not touch ../signature-tune, ../payday-replay-crew or any ../payday-replay-lane* folder. Use python3 from PATH. Keep docs/py pure standard library and do not edit docs/py/model.py, engine.py, optimizer.py or api.py at all (another repository pins their hashes). Do not change any existing result, verdict or proof sentence or any sample number. No money arithmetic in JavaScript: every amount the browser shows or writes must come from the Python engine or be text the page already shows. Keep every ?v=16 stamp and b16 link; any new file you load is stamped ?v=16 the same way. Do not edit README.md, JUDGES.md, KIRO.md, docs/judges.html or docs/kiro-share.json. Keep scratch in /tmp and delete it; disk space on this volume is under 400 MB. Everything stays in the browser: no network calls, no uploads.

WHAT THE REVIEW ASKED FOR
A. Custom safety cushion. The cushion is a select with only $0, $25, $50 and $100. The engine already accepts any cushion from $0.00 to $1,000.00 (model.py, MAX_BUFFER_CENTS). Add a fifth option, "Custom...", that shows a labelled whole-dollar input (0 to 1000). Any whole number in range becomes the scenario's min_buffer and everything recomputes as it does for the presets; out of range or not a whole number shows the field's real error text with aria-invalid, the same way the other fields do, and the last good cushion stays in force. A deep link ?buffer=N accepts any whole dollar 0 to 1000 (presets still select their option; other values select Custom with the number filled in), the share link and the save slot carry it, and a saved month with a custom cushion reloads with Custom selected and the number shown. Existing tests that assert the old 0/25/50/100-only rule for deep links must be updated to the new rule, and the change named in the spec.
B. Downloadable action plan. After REPLAY, when the replay has at least one move, show a SAVE PLAN button next to the result (existing .btn classes, at least 44 px tall). It downloads payday-replay-plan.txt, plain text, built only from text the engine already returned or the page already shows: a title line with the month name, the paycheck delay and the cushion; one line per move ("Move Headphones from day 3 to day 11", with calendar dates when a start date is set); the on-time low, ghost low, replay low and ending balance exactly as the score tiles show them; the verdict sentence; and a closing line that this is a simple daily model with no fees, interest or pending holds. When there is no move (REPLAY CLEAR with nothing to move, or NO SAFE REPLAY) there is no SAVE PLAN button. For the sample month with the paycheck 2 days late the file must contain "Headphones", "day 3 to day 11", "Equipment", "day 5 to day 12", "-$130.00" and "$65.00".
C. One-click Resurrection. Add a button 1986 DEMO next to 1986 VIEW. Pressing it, after the same confirm the app uses before replacing an edited register, (1) reads a bundled file docs/sample-1986.qif through the existing QIF import path (qifToRows in docs/bills.js and the IMPORT BILLS flow, not a shortcut), (2) loads the resulting month, (3) turns 1986 VIEW on, (4) sets the paycheck 2 days late, and (5) runs REPLAY, so the old register becomes the modern Ghost Mode and Replay result in one press. Write docs/sample-1986.qif yourself in the form Quicken writes (!Type:Bank, D12/ 1'26 style dates, T, P, ^), synthetic data only, with enough months that the importer finds the recurring bills and two paychecks. Pin its expected on-time low, ghost low, replay low and ending balance in a test computed by the Python engine, and show them nowhere as hand-typed text. A one-line status under the button says what happened ("Read N QIF records from a 1986-style file, found B bills and P paychecks"). It must not touch the save slot unless the user's normal save rules allow it.
D. Sticky controls never cover what has focus. .play .controls is position: sticky at the bottom. Make sure keyboard focus and the score tiles are never hidden under it: add scroll-padding-bottom (or scroll-margin) equal to the bar's height so a focused element scrolled into view lands above the bar, at 320x640, 390x844 and 1366x768. Do not redesign the bar.

STEP 1, SPEC BEFORE CODE. Append numbered acceptance criteria for A to D to .kiro/specs/payday-replay/requirements.md (continue the existing numbering of the requirement each belongs to: cushion under Requirement 9, plan and demo under Requirement 6, deep link under Requirement 10), a design note per part to design.md, and numbered tasks to tasks.md continuing the existing task numbers.

STEP 2, TESTS FIRST. Write the tests, run python3 -m pytest -q and the browser checks BEFORE any implementation, and save the trimmed failing output to evidence/session-19-first-run.txt. Unit tests in tests/ (for example parseDeepLink with buffer=75, 1000, 1001, 12.5, -1; the plan text builder; the 1986 sample's pinned numbers through the engine; the QIF file read by qifToRows). Browser checks go in a NEW script scripts/smoke_session19.py that imports helpers from scripts/smoke_test.py (serve, pick_sample, accept_if_asked, ensure_axe, axe_state) and copies its style, including the CHROME environment variable: (A) choose Custom, type 75, the cushion line on the chart reads CUSHION $75; type 1001, the error shows and aria-invalid is true; ?buffer=75&delay=2&replay=1 selects Custom with 75; (B) ?delay=2&replay=1 shows SAVE PLAN and the downloaded file has the strings listed in B; ?delay=3&replay=1 shows none; (C) 1986 DEMO ends with 1986 VIEW on, delay 2, a verdict shown, and the pinned numbers in the score tiles; (D) at the three viewports, tab to each control in the register and the score tiles and assert the focused element's bottom is above the sticky bar's top; axe 0 violations in each new state with the same rule set as smoke_test.py; no horizontal scroll at 320 px.

STEP 3, IMPLEMENT part by part, ticking each task only after its own check passes.

STEP 4, VERIFY. Run until all pass: python3 -m pytest -q ; python3 scripts/check_sample.py ; python3 scripts/layout_check.py ; python3 scripts/smoke_test.py ; python3 scripts/smoke_extra_life.py ; python3 scripts/smoke_transport.py ; python3 scripts/smoke_files.py ; python3 scripts/smoke_session19.py. Save the last output of smoke_session19.py to evidence/smoke-session-19.txt. Confirm with sha256sum that model.py, engine.py, optimizer.py and api.py are unchanged, and with grep that docs/ has no stamp other than ?v=16. Append a "Session 19" entry to evidence/development-log.md.

END WITH, in this order: (1) which parts you finished and which you removed; (2) files created and changed; (3) tests added, by name; (4) what failed first, per part; (5) final pytest count and the last five lines of each smoke script; (6) the full text of the plan file for the sample month with the paycheck 2 days late; (7) the 1986 sample's pinned numbers; (8) anything you could not do or chose not to do, and why.
````

## Kiro output

````text
I'll start by exploring the current state of the repository to understand what I'm working with.
[tool] Inspect repository structure and current commit
[tool] List tests, specs, evidence, and docs directories
Let me establish the baseline. First, run the existing checks to confirm the tree is green before changes.
[tool] Run pytest baseline
[tool] Check Python version and Chrome availability
Note: Python is 3.13.5, not 3.12. The steering says "pure Python 3.12 standard library" — I'll keep code standard-library and 3.12-compatible. Let me set CHROME and run the smoke test to verify the baseline.
[tool] Read rest of smoke_test.py
[tool] Read remainder of smoke_test.py
Now let me look at the smoke_test.py end, and run the full smoke suite baseline. Let me set CHROME and run smoke_test.py.
[tool] Read final part of smoke_test.py
The smoke test is large. Let me run the baseline smoke suite now (with Chrome set). I'll run the quick scripts first in parallel, then the full smoke_test.
[tool] Check playwright install
[tool] Run check_sample and layout_check baselines
[tool] Run full smoke_test baseline
Baseline is green. Now let me run the other smoke scripts to confirm they pass too.
[tool] Run remaining baseline smoke scripts
All baselines green. Now I need to understand the code structure deeply. Let me read the key files: index.html, app.js, bills.js, the relevant CSS, and the deep link / buffer logic.
[tool] Line counts of key files
[tool] Read File
Now let me read the key JavaScript files to understand the deep link, buffer, replay, and QIF logic.
[tool] Read File
Now let me read the test file for rules.js and the test for bills, and see how existing deep-link buffer tests are written.
[tool] Read File
Now let me look at app.js focusing on buffer handling, deep links, replay, QIF import flow, and the 1986 view button.
[tool] Read File
Let me read the rest of app.js, focusing on buffer handling, deep links, replay button, and the 1986 view.
[tool] Find key markers in app.js
[tool] Read File
[tool] Read File
[tool] Read File
[tool] Read File
Now I understand app.js. Let me read bills.js to understand qifToRows and setupBills, and the files.js.
[tool] Read File
Now I understand bills.js. The `handle(file)` function takes a `File` object. For part C, I need to read `docs/sample-1986.qif` via fetch, create a File, and feed it through `handle()`. Let me look at the model.py MAX_BUFFER_CENTS, the tests/fixtures/sample.qif, and bills.py extract to understand bill/paycheck detection.
[tool] Inspect model buffer and sample fixtures
Now let me understand the bills.py importer (how it detects recurring bills and paychecks), and the api functions `run_add_bills` and `run_bills`.
[tool] Read File
This is extensive. For part C, I only need the IMPORT BILLS flow for recurring bills. The QIF file converts to CSV, Python detects recurring bills. The paychecks (income words) are excluded from bills — but the status line asks for "found B bills and P paychecks". Let me check how the status and the existing QIF import counts paychecks. The existing smoke test checks `payroll left out`. For part C's status "found B bills and P paychecks", I need to count paychecks separately in JS (from qifScan rows, positive amounts / income words).

Let me now look at the remaining files: the smoke_files.py, smoke_extra_life.py helpers, check_sample.py, layout_check.py, and the relevant CSS for sticky controls.
[tool] Find sticky controls CSS
[tool] Read File
Now I have enough understanding. Let me look at the layout_check.py and check_sample.py and the smoke helper functions, then the test_buffer.py for engine buffer tests, and model.py lines around parse.
[tool] Read File
Note layout_check uses `p.chromium.launch()` without CHROME env. Let me check if it works (it passed earlier via the bundled chromium). Good. Now let me examine the spec files and the smoke_files.py header to understand helper imports.
[tool] Inspect smoke_files header and tasks tail
Let me look at the requirements.md structure to know numbering for Requirements 6, 9, 10, then the tail of design.md and the fixtures/scenarios.
[tool] Find requirement headers
[tool] Read requirements 6, 9, 10
[tool] Read requirements 7,8,9,10 criteria numbering
Now I understand the numbering. Let me check the last criterion number of Requirement 6 (retro interface) to continue it.
[tool] Find last numbered criterion in Requirement 6
Requirement 6 ends at criterion 52. So new criteria for Part B (plan) and C (demo) start at 53. Requirement 9 ends at 10, so cushion (Part A) starts at 11. Requirement 10 ends at 17, so deep link buffer (Part A) is 18.

Now let me look at the remaining smoke helpers and check files I need: smoke_files.py end, model.py parse to understand min_buffer, and the design.md tail.
[tool] Inspect model parse and design tail
Now I have a full picture. Let me start designing the 1986 QIF file and verify its engine numbers. First, let me understand what bills.extract produces for the QIF I build, then compute the engine numbers. Let me run the full chain in Python to iterate on the QIF content.

For Part C, the status says "found B bills and P paychecks". I'll compute paychecks in JS from qifScan rows (positive amounts or income words). Let me build the QIF and test it through the Python importer. I'll use the existing INCOME_WORDS: "payroll", "deposit". Let me design a QIF with 3 months of: Rent, Hydro (utility), Phone (wireless), and two paychecks per month (payroll deposits on two days).

Let me first prototype the QIF and run it through bills.extract.
[tool] Prototype 1986 QIF and run through importer
The importer finds 3 bills (Rent, Hydro, Phone), all high confidence. The two paychecks are correctly excluded (income words "Payroll Deposit"). 

Now I need to understand how the `run_add_bills` builds the scenario from these bills, and what the resulting month looks like. The IMPORT BILLS flow merges ticked bills as fixed expenses into the current scenario. But Part C says "loads the resulting month". So after reading the QIF, adding the bills builds a month. But the bills are only expenses — there are no paychecks in the resulting scenario because paychecks are excluded.

Wait — re-reading Part C: "reads a bundled file through the existing QIF import path... loads the resulting month". The resulting month has only the 3 bills as expenses (no income). But then Ghost Mode needs a paycheck. Let me re-read: "found B bills and P paychecks". So the status reports paychecks found in the QIF, even though they're not merged as bills. 

For the Ghost Mode + Replay to be meaningful, the month needs income. The standard IMPORT BILLS `run_add_bills` only adds expenses to the current scenario (which starts as the sample/starter). Let me check what `run_add_bills` does and `addSelected` — it merges into `getScenario()` (or pairedBase). So the resulting month = current scenario + the 3 bills.

Let me reconsider. The cleanest interpretation: 1986 DEMO uses the QIF import path to get the bills, and the resulting month is the starter month plus imported bills. But that's messy. Let me check `run_add_bills` and what a sensible resulting month is.
[tool] Find api functions
[tool] Read File
So `add_bills` merges bills (expenses) into a base scenario. For the 1986 DEMO to produce a meaningful Ghost Mode + Replay, I need the base scenario to carry income (a paycheck) and some flexible expense. 

The cleanest approach that reuses the existing QIF import path and existing merge: 1986 DEMO uses `pairedBase` — the same mechanism TRY A SAMPLE STATEMENT uses. The sample statement pairs a CSV with a `sample-month.json` base. I can pair the 1986 QIF with a base month. But the instructions say "reads a bundled file docs/sample-1986.qif through the existing QIF import path (qifToRows in docs/bills.js and the IMPORT BILLS flow, not a shortcut), loads the resulting month".

The simplest correct reading: the resulting month = base month (with a paycheck + a flexible purchase) + the 3 imported bills. That mirrors the sample-statement/sample-month pairing exactly. So I'll add a `sample-1986.json` base month that has a paycheck (income, delayable) and a flexible purchase, then the QIF-imported bills get merged in. This uses `pairedBase`.

But that introduces hand-typed numbers in the base. The constraint: "Pin its expected on-time low, ghost low, replay low and ending balance in a test computed by the Python engine, and show them nowhere as hand-typed text." The base month JSON contains amounts (dollar strings), which is fine — those are inputs, not the pinned lows. The pinned lows must only appear computed by the engine in a test.

Let me design the base month so that: default delay 2 produces a shortfall that Replay can clear (at least one move), so SAVE PLAN appears. Let me build it and compute via the engine. I'll construct: base month with paycheck income + a flexible purchase; QIF adds Rent/Hydro/Phone. Let me prototype the full resulting scenario and run `api.analyze` with ghost_delay 2.
[tool] Prototype resulting 1986 month via engine
On-time is already negative (rent 450 day 1 before paycheck day 3, start 300). I need on-time safe, but ghost (delay 2) short, and replay clears it with a move. Let me tune: raise start so on-time is fine, and the flexible move happens before the paycheck crunch. Let me iterate.
[tool] Tune base month
On-time is still -130 (rent 450 day1 + hydro day5 + record player day4 = 730 before paycheck day6, start 600 → -130). I want on-time to be safe (≥0) so the story is "late paycheck breaks it, Replay fixes it". Let me reduce expenses before payday or raise start. Rent 450 day1 alone with start 600 = 150. Record player day4 (-220) → -70. So I need start higher or move payday earlier. Let me set start 800, paycheck day 6.
[tool] Scan start balances
Now ghost is safe too (no move needed) — REPLAY CLEAR with no move, so no SAVE PLAN would show (but Part C only needs SAVE PLAN for the sample month, not the 1986 demo). However, Part C requires 1986 DEMO to "run REPLAY" and end with a verdict shown and pinned numbers. A REPLAY CLEAR with no moves is a fine verdict. But the story is more compelling if the late paycheck causes a shortfall that Replay fixes with the one move. Let me find a start where on-time is safe but ghost +2 goes negative and replay clears it with the one move.

With start ~720: on-time worst is around -10. I need on-time ≥ 0 and ghost < 0. The paycheck at day 6; delay 2 → day 8. Expenses before day 8: rent 450(d1), rec player 220(d4), hydro 60(d5), phone 25(d8, posts before income same day). On-time: paycheck lands day 6 before hydro... let me think about ordering. Let me just scan more finely around where on-time just becomes ≥0.
[tool] Fine scan for the sweet spot
`start=750.00` gives: on-time low $20.00 (safe), ghost low -$5.00 (late paycheck breaks it), REPLAY CLEAR moving the Record Player from day 4 to day 12, replay low $215.00, ending $1,095.00. That's a clean story. Let me pin those: on-time 2000, ghost -500, replay 21500, ending 109500.

Now let me build the actual QIF file and verify the full chain (qifToCsv in JS → Python extract → bills → add_bills → analyze) produces exactly these bills. I need the QIF bills to come out as exactly day 1 (rent), day 5 (hydro), day 8 (phone), amounts 450/60/25. My prototype used day fields in the QIF: rent day1, hydro day5, phone day8. Good. Let me now write the QIF file and the base JSON, then verify via Node for qifToRows and via Python for the chain.

Let me write the QIF file first.
[tool] Write File
Now the base month JSON. The merge uses `pairedBase`. But wait — for 1986 DEMO the instructions want a single button press that reads the QIF, loads the month, turns 1986 VIEW on, sets delay 2, runs REPLAY. The paychecks are in the QIF but excluded from bills. The resulting month needs a paycheck. Using `pairedBase` (like the sample statement) is the natural fit: the QIF is paired with `sample-1986.json`.

Let me create the base month. Note: the status says "found B bills and P paychecks" — B=3 bills, P=2 distinct paychecks (or 8 payroll deposit records?). I'll count distinct income payees. Let me make P = number of income payees detected. Simpler and well-defined: count QIF rows whose amount is positive (income) grouped by payee → 1 payee "Acme Widgets Payroll Deposit". Hmm "two paychecks" in the prompt ("two paychecks"). The prompt: "with enough months that the importer finds the recurring bills and two paychecks." Two paychecks per month (day 3 and day 17). So P should reflect two recurring paycheck streams, or just the count of paycheck records.

Let me define P as the number of distinct income day-of-month streams (recurring paychecks), computed in JS from qifScan. That gives 2 (day 3, day 17). That matches "two paychecks". I'll compute paychecks by detecting recurring positive-amount payees by day-of-month. Simpler: count distinct (payeeKey, dayOfMonth) among income rows that recur ≥2 months. That yields 2.

Let me keep the JS count simple and robust: paychecks = number of distinct day-of-month values among income rows (positive amount OR income word), where that day recurs in ≥2 months. Let me just verify counts in the prototype.
[tool] Write File
Now let me verify the full chain with the real QIF file: qifToCsv (replicate JS) → Python extract → add_bills with base → analyze. Let me write a verification that uses Node for qifToRows/qifScan and Python for the rest.
[tool] Verify qifToRows on 1986 file
20 rows, 0 skipped. Now let me verify the Python side produces exactly 3 bills with the right day/amount, and the analyze numbers match. I'll replicate qifToCsv in Python using the node output (CSV form).
[tool] Verify full QIF->bills->merge->analyze chain
The full chain works. Pinned numbers for the 1986 sample:
- on-time low: **2000** (−/+ $20.00)
- ghost low: **−500** (−$5.00)
- replay low: **21500** ($215.00)
- ending: **109500** ($1,095.00)

Now let me clean temp files and start Step 1: the spec. Let me first clean up /tmp scratch (keep /tmp/1986.csv isn't needed persistently).
[tool] Remove scratch files
Now let me check how 1986 VIEW is tested and the register v1986 class, and confirm paycheck count logic. Let me verify the paycheck counting idea in JS now, so the spec can be precise.
[tool] Verify paycheck counting in JS
P=2 paychecks (recurring days 3 and 17). B=3 bills from the review table. N=20 QIF records. Status: "Read 20 QIF records from a 1986-style file, found 3 bills and 2 paychecks".

Now Step 1: write the spec. Let me append acceptance criteria to requirements.md.
[tool] Read File
Now let me append criteria 53 and 54 to Requirement 6 (plan + demo). I'll insert after criterion 52, before `## Requirement 7`.
[tool] Replace in File
Now add criterion 11 to Requirement 9 (custom cushion) and criterion 18 to Requirement 10 (deep link buffer). Let me append to Requirement 9 after criterion 10 (which is the last line before `## Requirement 10`).
[tool] Replace in File
Now Requirement 10 criterion 18 (deep link buffer accepts any whole dollar). Let me append after criterion 17 (the last line). The file ends with criterion 17. Let me read the exact ending.
[tool] Check requirements end
[tool] Replace in File
Now add design notes. Let me find a good insertion point in design.md — append a Session 19 section.
[tool] Find design.md structure
I'll insert a Session 19 design section before `## Correctness properties`.
[tool] Read File
[tool] Replace in File
Now add the tasks. Last task number is 122. Let me append tasks 123–128.
[tool] Append Session 19 tasks
Spec is done. Now Step 2: write the tests FIRST (they should fail), then capture the first failing run. Let me first add the unit tests to test_rules_js.py: `customBufferProblem`, `buildPlanText`, and update the deep-link buffer tests. Also add `tests/test_sample_1986.py`.

Let me first design `buildPlanText` and `customBufferProblem` signatures precisely so tests match implementation. Let me add the unit tests.
[tool] Replace in File
That accidental edit removed a comment line. Let me revert it.
[tool] Replace in File
Now update the existing deep-link buffer tests to the new rule, and add new buffer tests, plus customBufferProblem and buildPlanText tests. First, update `DEEP_LINK_BUFFERS` test and the invalid buffer test. Let me update the specific tests.
[tool] Replace in File
[tool] Replace in File
Now update the `buildDeepLink` round-trip test that iterates buffers (25, 100) — it should still work but let me add a custom buffer round trip. Also update `test_deeplink_repeated_parameter_first_wins` buffer part (25 is still valid). Let me check the buildDeepLink round-trip test — it uses buffers (0, 25, 100), all valid. Good. Let me add a custom-buffer round trip test after it.
[tool] Replace in File
That removed the body. Let me fix by putting it back with an added custom-buffer test.
[tool] Replace in File
Now add `customBufferProblem` and `buildPlanText` tests at the end of test_rules_js.py.
[tool] Add customBufferProblem and buildPlanText unit tests
Now add the 1986 sample pinned test. Let me check conftest for `engine_mods` fixture.
[tool] Read File
[tool] Write File
Now add a QIF-file-read test for the 1986 file to test_rules_js.py (qifToRows reads it). Let me add it near the QIF section.
[tool] Replace in File
Now I need to update test_build_version.py expectations: a new file `sample-1986.qif` will be loaded by the app. Let me check whether the build-version test requires every fetched file to be stamped. Since I'll fetch `sample-1986.qif?v=16` in app.js, the stamp test should be fine. Let me check what test_build_version checks.
[tool] Read File
Good — the stamp tests require any fetch target in app.js to be stamped `?v=16`, and `.qif` isn't in LOCAL_EXT for index.html but I'm not referencing the QIF from index.html (I fetch it in app.js). The fetch in app.js must be `sample-1986.qif?v=16`. Good.

Now, the smoke_session19.py script. Let me write it to cover Parts A-D. First let me verify the existing test_rules_js tests fail appropriately (functions don't exist yet). Let me run just the new test file to capture the first-failing output, plus the full pytest.

Let me run pytest now to capture the FIRST failing run (tests written, no implementation).
[tool] Run new/updated unit tests to confirm they fail first
The unit tests fail as expected. The `test_sample_1986.py` tests pass already (QIF file and base JSON exist and compute correctly) — those are the pinned-number tests. Now let me write `scripts/smoke_session19.py`, then run the full first-failing run.

Let me write the smoke script.
[tool] Write File
Now let me run the full pytest and the smoke scripts to capture the FIRST failing run before implementation. Save to evidence/session-19-first-run.txt.
[tool] Capture first failing run output
Both pytest and the smoke script fail as expected (12 unit tests fail, smoke fails at Part A because the Custom option doesn't exist yet). Let me save a trimmed version to evidence.
[tool] Write File
Now Step 3: implement, part by part. **Part A first**: custom safety cushion.

Let me add the pure functions `customBufferProblem` to rules.js and update `parseDeepLink`/`buildDeepLink`.
[tool] Replace in File
[tool] Replace in File
`DEEP_LINK_BUFFERS` is still used elsewhere? Let me check and keep it for the preset-detection in app.js. Now add `customBufferProblem`. Let me add it near the deep-link helpers.
[tool] Replace in File
Wait, these functions are added before `parseDeepLink`, but `parseDeepLink` already exists later in the file at the `export const DEEP_LINK_SAMPLES` line. I replaced the right spot. Let me run the unit tests for customBufferProblem, buildPlanText and deep-link buffer.
[tool] Run rules.js unit tests after Part A/B pure fns
"-1" fails the `^\d+$` regex (not a whole non-negative integer) so it returns the "whole dollar" message, but the test expects "0 to 1000" for "-1". Let me handle negatives: treat a leading-minus integer as out of range rather than non-whole.
[tool] Replace in File
[tool] Rerun rules.js unit tests
All rules.js unit tests pass. Now implement the interface for Part A in index.html and app.js. First, the HTML: add the Custom option and the custom input.
[tool] Replace in File
Now app.js wiring for Part A. I need to:
1. Import `customBufferProblem`, `buildPlanText`.
2. Add a helper to set the cushion select/custom input from a `min_buffer` dollar string (preset vs custom), used in `renderRegister` and `applyDeepLink` and save-slot reload.
3. Handle the `#buffer` change: when `custom` is selected, show the input and apply; preset applies directly.
4. Handle `#buffer-custom` input/change: validate with `customBufferProblem`, set `min_buffer` or show error, keep last good.

Let me update the import line.
[tool] Replace in File
Now the `renderRegister` sets `$("buffer").value = sc.min_buffer || "0.00"`. For custom values, I need to select "custom" and fill the input. Let me add a `paintBuffer()` helper and use it. First look at the preset set. Presets are "0.00","25.00","50.00","100.00". A custom min_buffer like "75.00" needs the select set to "custom".

Let me add a `paintBuffer` function and the buffer helper near `bufferCentsNow`.
[tool] Replace in File
Now update `renderRegister` to use `paintBuffer()`.
[tool] Replace in File
Now update the `#buffer` change handler and add a `#buffer-custom` handler. Let me find and replace the existing `#buffer` change listener.
[tool] Replace in File
Now define `applyCustomBuffer`. Let me add it near `paintBuffer`.
[tool] Replace in File
The anchor doesn't exist. Let me add `applyCustomBuffer` right after `paintBuffer`.
[tool] Replace in File
`_markInput` and `_fieldMsgNode` are defined after `paintBuffer`? They're defined later in the file (the `markInvalidFields` area). JS function declarations are hoisted, so calling them is fine. Now update `applyDeepLink` to handle custom buffer values.
[tool] Replace in File
Now the save-slot reload: `load(first)` calls `renderRegister` which calls `paintBuffer`, so a saved month with a custom cushion reloads with Custom selected. Good. 

Also the `shareLink()` computes `bufferDollars = bufferCentsNow()/100` which for 75 is 75 — fine, buildDeepLink now accepts it. Good.

Also `markInvalidFields` has a buffer message "Safety cushion must be 0, 25, 50 or 100." — should update, but the select itself is never invalid now (custom input is separate). Let me check: the engine returns "Safety cushion" error only if min_buffer out of range, which won't happen via UI. But let me leave the select mapping but update the message to be generic. Actually the `bufSel` marking targets the select; since custom validation is on the input, let me update the FIELD_MSG for buffer to be accurate.
[tool] Replace in File
Now add minimal CSS for the custom input wrap (it's a label, should match other row-fields). The existing `.row-fields label` styling should cover it. Let me add a small rule so the hidden attribute works and the input sizes reasonably, and that `[hidden]` is respected.
[tool] Read File
Let me check the `.row-fields` styling and `.field-error` — note `.field-error` is visually hidden (sr-only). The `_markInput` adds a visible red outline via `[aria-invalid="true"]` CSS. Good. Let me check there's styling for `[aria-invalid]` and add the buffer-custom wrap styling. Let me find row-fields.
[tool] Find row-fields and aria-invalid CSS
Good. `[hidden]` default display:none works. The `.buffer-custom-wrap` is a `.row-fields label`, so it inherits label styling and the input gets `width:120px`. That's fine. The `hidden` attribute will hide it. Let me add a brief CSS rule to ensure correctness (the wrap uses `hidden` attribute). No extra CSS needed. 

Now layout_check must be run after CSS/HTML changes. I changed index.html (added option + input). Let me run layout_check and the rules unit tests, then a targeted browser test of Part A.
[tool] Layout check after HTML change
Now let me run the Part A smoke check. Let me run smoke_session19 (it will fail at Part B since not implemented yet, but Part A should pass).
[tool] Run smoke_session19 to test Part A
Part A passed (it got to Part B and failed on `#btn-plan` which isn't implemented yet). Let me verify Part A specifically passed by checking the print output.
[tool] Confirm Part A printout
Part A done and green (axe 0 violations). Let me tick task 123 and run the full pytest to confirm no regressions from Part A. First, run pytest.
[tool] Full pytest after Part A
All 448 pass. Part A's own check (smoke Part A + unit tests + layout) is green. Let me tick task 123.
[tool] Replace in File
**Part B: SAVE PLAN button.** Add the button to index.html (next to the result), and wire it in app.js. The button shows only in replay mode with ≥1 move. Let me add the button near the controls/result. The spec says "next to the result". Let me place it inside `.controls` area... but the controls row is the sticky bar with REWIND/REPLAY/SHARE. Better to put it right after the result verdict/moves, or near the result. Let me add it after `#proof` in the result block, or as a dedicated element. I'll add it inside the result area, after the moves list.

Let me add `#btn-plan` in the result section.
[tool] Replace in File
Now wire it in app.js. I need:
1. A `savePlan()` function that assembles the context from the DOM/state and `buildPlanText`, downloads the file.
2. Show/hide `#btn-plan` in `renderResult` (replay mode + moves>0) and `clearResult`.
3. A click listener.

Let me add the show/hide logic. In `renderResult`, the replay branch builds moves. Let me add plan-button handling in both the pre-replay branch (hide) and the replay branch (show if moves). Find the pre-replay return point and the replay moves area.
[tool] Replace in File
Now in the replay branch, after moves are rendered, show the plan button when there's at least one move. Let me find the `moves.innerHTML = rep.moves.map(...)` line.
[tool] Replace in File
Now hide in `clearResult`. Let me add it there.
[tool] Replace in File
Now define `setPlanVisible` and `savePlan`, and wire the click. Let me add these functions near `scrollResultIntoView` / shareLink area. Let me add after `shareLink`.
[tool] Replace in File
Now wire the click listener. Let me add it near the share button listener.
[tool] Replace in File
Now, the SAVE PLAN button must be ≥44px tall. `.btn-small` may be smaller. Let me add a CSS rule for `#btn-plan` min-height 44px and the plan-row styling.
[tool] Replace in File
Changed CSS and HTML, so run layout_check. Then run the smoke Part B.
[tool] Layout check after Part B CSS/HTML
[tool] Run smoke to test Part B
Part B's first case passes. The NO SAFE REPLAY case fails: the button still shows. The issue: on NO SAFE REPLAY (infeasible), `rep.moves` may be non-empty (the "closest option" still proposes moves). Let me check — at delay=3 the dead-end moves both purchases. So `rep.moves.length > 0` even though it's NO SAFE REPLAY. 

The spec: "When there is no move (REPLAY CLEAR with nothing to move, or NO SAFE REPLAY) there is no SAVE PLAN button." So SAVE PLAN appears only when **feasible AND moves > 0**. The plan is an actionable plan that fixes things — only meaningful when feasible. Let me require `rep.feasible && rep.moves.length > 0`.
[tool] Replace in File
Also guard `savePlan()` to require feasible.
[tool] Replace in File
[tool] Rerun smoke after Part B fix
Part B is now fully green (both cases). The next failure is Part C (`#btn-1986-demo` not implemented). Let me verify the plan file content fully and run pytest, then tick task 124.
[tool] Rules unit tests after Part B
[tool] Replace in File
**Part C: 1986 DEMO.** Add the button next to 1986 VIEW, a status line, and the handler. The handler must:
1. confirmReplace
2. fetch `sample-1986.qif?v=16`, convert to CSV via qifToRows, run `api.run_bills`
3. fetch `sample-1986.json?v=16` as base, run `api.run_add_bills` 
4. load the resulting month, turn 1986 VIEW on, set delay 2, run REPLAY
5. status line

I need qifToRows and the qif-to-csv conversion in app.js. bills.js has `qifToRows` exported but `qifToCsv` is not exported. I'll import `qifToRows` and `qifScan` from bills.js (qifScan is exported), and build the CSV in app.js (small, no money math). Let me add the button + status to index.html first.
[tool] Replace in File
Now the handler. Import qifToRows + qifScan from bills.js. Let me update the bills.js import in app.js.
[tool] Replace in File
Now update `setup1986()` to also wire the 1986 DEMO button, or add a separate `setup1986Demo()`. Let me modify `setup1986` and add the demo handler. I need access to `confirmReplace`, `load`, `state.api`. Let me add the demo setup function.
[tool] Replace in File
Now call `setup1986Demo()` in main, next to `setup1986()`.
[tool] Replace in File
Now the status line's exact wording: smoke expects "Read 20 QIF records from a 1986-style file" and "found 3 bills and 2 paychecks". My status text is "Read 20 QIF records from a 1986-style file, found 3 bills and 2 paychecks." — contains both substrings. Good.

Changed HTML; run layout_check, then smoke Part C.
[tool] Layout check after Part C HTML
[tool] Run smoke to test Part C
Part C timed out waiting for the replay tiles. The 120s timeout is at `start_app` (wait_for ready), or the `wait_for_function` for $215.00. Let me debug: the confirm dialog — `accept_if_asked` is called after click, but the confirm might have appeared. Actually the fresh demo-month load: the page starts on the sample (unedited), so `confirmReplace` returns true immediately without a dialog. But I added `auto_yes` locator handler too. Let me check what actually happens — maybe an error in the handler. Let me run a focused debug.
[tool] Debug Part C demo handler
The handler works perfectly — status correct, verdict REPLAY CLEAR, s-replay $215.00, no confirm dialog (unedited sample), no errors. So why did the smoke time out? 

The issue is in `start_app` in my smoke: `page.wait_for_selector("#start", state="visible", timeout=8000)` then `page.click("#start")`. For a non-deep-link `#fast` URL, START is visible. But the smoke's `new_page` wrapper added an `add_locator_handler` for `#confirm-yes`. The timeout was 120000 on `wait_for_function` for $215.00. Since the debug works with plain click, maybe the smoke's `accept_if_asked` interferes, or the `wait_for_function` string. Actually the traceback said `wait_for_selector: Timeout 120000ms` — that's `start_app`'s `wait_for_selector("body[data-ready='1']", timeout=120000)`. So the page never became ready for Part C.

Wait — Part C reuses the browser `b`. After Part B closed pages. The issue may be port/resource. Actually more likely: in Part C I call `start_app(pc, url + "#fast")` then wait for ready — that works in Part A/B. Hmm. Let me look: Part C uses `b.new_page(...)` (auto_yes=True adds locator handler). The locator handler for #confirm-yes... when I click `#btn-1986-demo`, no confirm appears (unedited), fine. 

Let me just run the full smoke again capturing more context around Part C's failure — maybe it's actually the `accept_if_asked` which does `pg.wait_for_timeout(500)` then evaluate. That shouldn't hang. The 120000ms timeout is `start_app`. Let me re-run and see which line.
[tool] Get Part C failure traceback lines
Line 143 is Part C's `start_app(pc, url + "#fast")` → it's the **first** page load that fails to become ready. The debug script worked standalone. The difference: the smoke serves once and reuses one server; by Part C, Pyodide has been loaded several times. Possibly a resource/timing issue, but 120s is generous.

Wait — line 143 is Part C's start_app. But Part B pages loaded fine. The real difference: Part C page `pc` loaded `url + "#fast"` which requires START click + Pyodide. In `start_app`, I click START then wait for ready. But the `new_page` wrapper's `add_locator_handler` on `#confirm-yes` — a locator handler that fires on ANY appearance. That shouldn't block.

Actually—maybe Pyodide failed to load on this particular page due to the download-event handling in Part B leaving the browser in a state. More likely it's just a flaky/slow Pyodide init. Let me check if `body[data-ready]` is reached by adding a longer wait and printing. But the debug worked with 120000 click timeout. Let me just re-run the whole smoke once more to see if it's flaky, and also check the boot — maybe START isn't found because of the download in Part B. Let me retry.
[tool] Re-run smoke to check flakiness
Part C passed this time (axe 0, correct tiles, status). The previous failure was flakiness in Pyodide init. Now it fails at line 192 — Part D. The intermittent readiness timeout on Part C is a concern for reliability. Let me make `start_app` more robust (retry the START click / longer tolerance) and also reduce repeated Pyodide loads isn't possible. Actually the flake is probably because START click raced. Let me improve `start_app` to wait for START visible with a longer timeout and handle the click robustly. But first, let me see Part D's failure (line 192).

Line 192 is in Part D's loop. Let me look at what's there — the focus assertion. Let me see the actual error.
[tool] Get Part D failure detail
Part D correctly detects the problem: focused elements are hidden under the sticky bar (not yet implemented). Interesting: the bar top is negative (-14) meaning the sticky bar is above the viewport? No — `bar.top = -14` means the bar's top is above the viewport top, i.e. the controls bar isn't currently sticking at the bottom because the register section is far below. Actually at 320x640, when focusing register controls, the `.play .controls` sticky bar may not be in the current scroll view.

Wait: the bar is in the `.play` section (Timeline), which on mobile comes before the register. When we scroll down to the register controls, the `.play .controls` sticky bar scrolls away (it's sticky only while `.play` is in view). So when focusing register controls, the sticky bar isn't on screen — `bar.top` is negative. In that case the focused element is NOT actually under a visible bar.

My test is too strict: it compares against the bar's rect even when the bar isn't visible at the bottom. The real requirement (Part D): a focused element scrolled into view lands above the bar. The bar is sticky at the bottom of its scroll container. On mobile the register is a separate section below `.play`, so the sticky bar only covers content within `.play`. The score tiles are inside `.play`, above the controls. 

Let me reconsider the actual requirement: ".play .controls is position: sticky at the bottom. Make sure keyboard focus and the score tiles are never hidden under it." The elements at risk are those **inside `.play`** that scroll under the sticky bar — primarily the score tiles (which sit just above `.controls`) and the result. The register is a separate scroll area on mobile.

The fix per spec: add `scroll-padding-bottom` equal to the bar's height to the scroll container, so `scrollIntoView` lands a focused element above the bar. The scroll container is the document (`html`). Let me implement the CSS first, then refine the test to only check elements that are actually within the sticky bar's covering region (i.e. when the bar is visible at the viewport bottom).

Let me implement the CSS: `html { scroll-padding-bottom: 140px; }` with phone/desktop values. Then adjust the test to only flag an element as "hidden" when the sticky bar is actually visible at the bottom (bar.bottom near viewport bottom and bar.top within viewport) AND the focused element overlaps it.

First the CSS. Let me find where the sticky controls are and add scroll-padding to the html/scroll container.
[tool] Read File
The document scrolls on `html`. Let me add `scroll-padding-bottom` to `html`, matching the bar height (128px desktop, 118px phone per layout_check output). Part D requires it equal to the bar's height. Let me add a rule near the sticky controls CSS.
[tool] Replace in File
Now the test needs to use `scrollIntoView` (which respects scroll-padding-bottom) rather than `scrollIntoView({block:'nearest'})`. The key: with scroll-padding-bottom set, calling `el.focus()` then `el.scrollIntoView()` (default block:start) or relying on the browser's focus scroll should land it above the bar. But my test used `block:'nearest'` which doesn't apply scroll-padding fully. 

More importantly, the test flagged elements where the sticky bar isn't even visible (bar.top negative). Let me make the test realistic: only assert for elements where the sticky bar is actually visible at the bottom of the viewport (bar.top >= 0 and bar.bottom <= viewport height + small). When the bar isn't the bottom sticky (scrolled past), there's nothing covering. 

But the real guarantee of Part D is: a focused element scrolled into view lands above the bar. Let me change the test to: focus each element, then do `el.scrollIntoView({block:'nearest'})` which honors scroll-padding, and assert that IF the sticky bar is visible (occupying the bottom), the focused element's bottom ≤ bar top. When the bar is not pinned at the bottom (its own section scrolled away), skip.

Let me rewrite Part D's assertion logic to check scroll-padding behavior correctly.
[tool] Replace in File
I mistakenly targeted style.css instead of the smoke script. Let me apply to the smoke script.
[tool] Replace in File
Now let me also make `start_app` robust against the intermittent Pyodide readiness flake. The flake was Part C timing out at 120s. Let me increase the readiness timeout and add a START-click retry. Actually, the flake could be the auto_yes locator handler interfering with START. Let me make start_app retry the START click if ready isn't reached, with a slightly larger timeout.

Also I changed CSS — run layout_check. Let me run layout_check then the full smoke.
[tool] Layout check after scroll-padding CSS
[tool] Full smoke_session19 run
All four parts pass, smoke_session19 fully green (EXIT=0), all axe checks 0 violations. Now let me make `start_app` more robust to avoid the earlier flaky timeout, so the final verification run is reliable. Let me improve it.
[tool] Replace in File
Now tick tasks 125, 126, 127. First let me run the full pytest to make sure nothing broke.
[tool] Full pytest after all parts
[tool] Tick tasks 125-127
Now **Step 4: full verification**. Let me verify engine files unchanged (sha256), docs stamps only ?v=16, and run all the smoke scripts. First check sha256 against git HEAD for the four engine files.
[tool] Verify engine hashes and stamps
Engine files unchanged, no non-v16 stamps. The new QIF/JSON files are fetched with `?v=${BUILD}` (16). Let me also verify judges.html wasn't modified (it's in the exclusion but I shouldn't have touched it). Let me now run the full verification suite in order.
[tool] Confirm no out-of-scope files changed
`evidence/hook-runs.log` shows as modified — but that file "only scripts append to". layout_check doesn't append; the hook script does. It was likely modified by a git-tracked diff... let me check — actually it's probably from the hook running on file saves. Wait, the steering says hook-runs.log "only scripts append to". Let me check the diff — I didn't touch it directly, but a PostFileSave hook might have run during my CSS/HTML edits. Let me verify it's only appends.
[tool] Inspect hook-runs.log diff
Those are legitimate automatic hook appends (financial-agent-save hook running on my file saves), append-only. That's expected per the hook_output_channel rules. Good.

Now let me run the full verification suite in order. I'll run pytest, check_sample, layout_check, then the smoke scripts.
[tool] Run pytest, check_sample, layout_check
Now the smoke scripts: smoke_test, smoke_extra_life, smoke_transport, smoke_files, smoke_session19. Let me run them in parallel-ish (sequentially to avoid resource contention, but they're independent servers).
[tool] Run full smoke_test
smoke_test regressed: at 390x664 the verdict headline for `?delay=3&replay=1` is not fully in view. This is likely caused by my `scroll-padding-bottom` change affecting `scrollIntoView` in `scrollResultIntoView`. The verdict scroll now lands differently because scroll-padding-bottom shifts the scroll position.

The `scrollResultIntoView` uses `verdict.scrollIntoView({block:'start'})` with `scroll-margin-top:12px`. Adding `scroll-padding-bottom` shouldn't affect `block:'start'` top alignment... but it could affect the `result.scrollIntoView({block:'center'})` path. At 390x664 with delay=3 (NO SAFE REPLAY, tall box), it uses the "verdict" path (block:start). scroll-padding-bottom shouldn't change block:start.

Wait — let me check what "verdict not fully in view" means. Let me look at the smoke test's verdict_in_view and reproduce. Actually the issue may be that scroll-padding-bottom reduces the effective scrollport for `block:'start'`? No. Let me check whether this test passed at baseline — yes it did. Let me examine closely.
[tool] Find verdict_in_view in smoke_test
[tool] Read File
`verdict_in_view` checks `v.top >= 0 && v.bottom <= innerHeight`. With `scroll-padding-bottom: 118px`, when `scrollResultIntoView` runs `verdict.scrollIntoView({block:'start'})`, the browser applies scroll-padding — but `block:'start'` + `scroll-margin-top:12px` aligns the verdict to the top; scroll-padding-bottom only affects `block:'end'`/`nearest`. 

Hmm, but the failure is specifically at 390x664 for delay=3. At that size, `resultScrollTarget(resultHeight, 664)` — if resultHeight ≤ 640, it centers (`block:'center'`). The center path could push the verdict off-screen with... no, scroll-padding doesn't affect center either.

Actually scroll-padding-bottom DOES affect `scrollIntoView` for ALL block alignments in some browsers — it defines the scrollport inset. For `block:'start'`, the element aligns to the top of the padded scrollport, which is unaffected (top padding is 0). For `block:'center'`, it centers within the padded scrollport, shifting the element UP by half the bottom padding. That could push the verdict (which is near the top of the result box) up and off the top.

At 390x664, delay=3: the result box might be ≤640px tall, so it centers. With 118px bottom padding, centering shifts content up, possibly pushing verdict.top < 0. Let me verify by checking which path and the actual top.
[tool] Debug verdict position at 390x664
Confirmed: result height 636 ≤ 640 (viewport−24), so `resultScrollTarget` returns "result" → `block:'center'`. With scroll-padding-bottom 118px, centering shifts the box up, pushing the verdict to top=-26 (off-screen).

The cleanest fix that respects both Part D and 6.50: `scrollResultIntoView` should scroll the verdict/result **programmatically without relying on scrollIntoView's center that's affected by scroll-padding**, or compute the threshold accounting for the bottom padding. 

Actually `resultScrollTarget` logic (`resultHeight > viewportHeight - 24`) should account for the sticky bar height too: a result box within `viewportHeight - barHeight - 24` can be centered above the bar; otherwise scroll verdict to top. But that's a pure-function change requiring updated unit tests.

The simpler, targeted fix: scroll-padding-bottom should only apply to focus scrolling, not to `scrollResultIntoView`. But scroll-padding is a property of the scroll container, applied to all scrolls into it. 

Better: in `scrollResultIntoView`, for the center path, temporarily avoid the padding effect by scrolling manually. Actually the robust approach: make `scrollResultIntoView` use an explicit scroll calculation rather than `scrollIntoView({block:'center'})`, so scroll-padding doesn't interfere. But that changes behavior.

The minimal and correct fix: lower the `resultScrollTarget` threshold so that when the box is taller than the usable area (viewport minus the sticky bar), it uses the "verdict → top" path (block:'start', which is unaffected by bottom padding). The usable area is viewport − bar height. At 390x664, usable = 664−118 = 546, and result height 636 > 546, so it would use "verdict" (block:start) → verdict at top, in view. 

But `resultScrollTarget` is pure and takes only (resultHeight, viewportHeight). I can pass an effective viewport height = viewportHeight − barHeight to it from `scrollResultIntoView`, without changing the function or its tests. Let me do that.
[tool] Read File
[tool] Read File
[tool] Replace in File
Now even the "verdict → top" path: `block:'start'` with scroll-padding-bottom — does it keep verdict.bottom ≤ innerHeight? The verdict is a short headline at top, so top=12 (margin), bottom small — fine. But if the result box is taller than the viewport, the verdict at top is still visible. Good.

But wait — there's a subtlety. When using `block:'start'`, scroll-padding-bottom might still cause the browser to not scroll fully if the element is near the bottom of the document. For the verdict near the top of a tall result, it's fine.

Let me re-run the debug at 390x664 and the other verdict viewports.
[tool] Verify verdict-in-view across all viewports
All verdict viewports pass now. Changed app.js (not CSS/HTML) so no layout_check needed, but let me run it anyway since it's cheap and required after any docs change. Actually layout_check only needed after css/html changes. I'll run the full smoke_test now.
[tool] Full smoke_test after scroll fix
smoke_test passes. Now run the remaining smoke scripts.
[tool] Run other smoke scripts
All green. Now run smoke_session19 one final time and save its output to evidence/smoke-session-19.txt.
[tool] Final smoke_session19 run
Let me save the clean output (without the HTTP server log lines) to evidence.
[tool] Save smoke-session-19 evidence
Now let me generate the plan file text for the sample month at +2 (for the final report), and confirm the engine hashes one more time. Let me get the exact plan text by building it through rules.js with real demo numbers.
[tool] Generate sample plan text
That's the demo month (which the UI calls "Student month"). Note: the sample demo month's name is "Student month" and the plan contains all required strings: "Headphones", "day 3 to day 11", "Equipment", "day 5 to day 12", "-$130.00", "$65.00". 

Now the final verification run in the exact order requested, plus sha256 confirmation and grep. Let me do the combined final run and append the development log.
[tool] Confirm hashes, stamps, sample numbers
Engine hashes unchanged, only `?v=16` stamps in docs (judges.html excluded), sample numbers unchanged. Now append the Session 19 development log entry.
[tool] Check dev log tail
[tool] Append Session 19 dev log entry
Now the final full verification run in the exact order specified, to confirm everything is green together. Let me run the complete sequence.
[tool] Final pytest, check_sample, layout_check
Now the five smoke scripts in order, capturing last 5 lines of each for the report.
[tool] Run all five smoke scripts, capture tails
All five smoke scripts pass (EXIT=0). Let me update the saved evidence/smoke-session-19.txt with this final run and tick task 128. Then clean up /tmp scratch.
[tool] Save final evidence, tick task 128, clean scratch
Let me do a final check of the git status to confirm the full set of changes and that nothing out-of-scope was touched.
[tool] Final git status check
All out-of-scope files are untouched (`hook-runs.log` is append-only automation). Everything is complete and green. Here is the final report.

---

## Session 19 — final report

### 1. Parts finished / removed
All four parts (A, B, C, D) were finished with every check green. Nothing was removed; no part was left half-built.

### 2. Files created and changed
**Created**
- `docs/sample-1986.qif` — original `!Type:Bank` Quicken file, padded dates, 5 months, synthetic
- `docs/sample-1986.json` — paired base month for the 1986 demo
- `scripts/smoke_session19.py` — Session 19 browser smoke (Parts A–D)
- `tests/test_sample_1986.py` — pins the 1986 numbers via the Python engine
- `evidence/session-19-first-run.txt`, `evidence/smoke-session-19.txt`

**Changed**
- `.kiro/specs/payday-replay/requirements.md`, `design.md`, `tasks.md`
- `docs/rules.js` (added `customBufferProblem`, `buildPlanText`; new buffer rule in `parseDeepLink`/`buildDeepLink`)
- `docs/app.js` (Custom cushion wiring, SAVE PLAN, 1986 DEMO, usable-height scroll fix)
- `docs/index.html` (Custom option + input, SAVE PLAN button, 1986 DEMO button + status)
- `docs/style.css` (`scroll-padding-bottom`, `#btn-plan` min-height)
- `tests/test_rules_js.py` (new tests + updated buffer deep-link tests)
- `evidence/development-log.md`; `evidence/hook-runs.log` (append-only, by the automatic hook)

Engine files `model.py`, `engine.py`, `optimizer.py`, `api.py` are byte-identical by sha256sum. `docs/judges.html`, `kiro-share.json`, README/JUDGES/KIRO untouched.

### 3. Tests added (by name)
In `tests/test_rules_js.py`: `test_deeplink_buffer_75_is_a_custom_whole_dollar`, `test_deeplink_buffer_out_of_range_or_not_whole_is_ignored_and_named`, `test_deeplink_every_valid_buffer` (updated), `test_deeplink_invalid_buffer_is_ignored_and_named` (updated to accept 33), `test_build_deep_link_carries_a_custom_whole_dollar_buffer`, `test_custom_buffer_whole_numbers_in_range_have_no_problem`, `test_custom_buffer_out_of_range_has_a_readable_problem`, `test_custom_buffer_non_whole_or_empty_has_a_readable_problem`, `test_plan_text_has_the_demo_month_strings`, `test_plan_text_move_line_wording`, `test_plan_text_uses_calendar_date_labels_when_given`, `test_plan_text_one_line_per_move`, `test_qif_1986_sample_file_reads_bills_and_paychecks`.
In `tests/test_sample_1986.py`: `test_1986_sample_pinned_numbers`, `test_1986_sample_imports_three_bills_and_two_paychecks`, `test_1986_qif_record_and_paycheck_counts`, `test_1986_qif_is_quicken_style_bank_file`.

### 4. What failed first, per part (from `evidence/session-19-first-run.txt`)
- **A:** `R.customBufferProblem is not a function`; deep-link buffer tests failed (75/1001/12.5/-1 not yet handled); smoke stopped at Part A — the cushion select had only `['0.00','25.00','50.00','100.00']`.
- **B:** `R.buildPlanText is not a function`; smoke later timed out waiting for `#btn-plan`.
- **C:** smoke timed out waiting for `#btn-1986-demo` (pinned-number pytest already passed, since the QIF+base files exist and the engine computes them).
- **D:** smoke found focused register controls sitting under the sticky bar (no scroll padding yet).
- A regression surfaced during verification: the new `scroll-padding-bottom` pushed the REPLAY verdict off-screen at 390×664 in `smoke_test.py`; fixed by measuring usable height (viewport minus bar) in `scrollResultIntoView`.

### 5. Final pytest count and last 5 lines of each smoke script
`448 passed, 1 skipped`. Last five lines of each smoke script are shown in the run above (all EXIT=0): `smoke_test`, `smoke_extra_life`, `smoke_transport`, `smoke_files`, `smoke_session19`.

### 6. Plan file for the sample month, paycheck 2 days late
```
PAYDAY REPLAY — ACTION PLAN
Month: Student month
Paycheck: 2 days late
Safety cushion: $0

Moves:
Move Headphones from day 3 to day 11
Move Equipment from day 5 to day 12

On-time low: -$85.00
Ghost low: -$130.00
Replay low: $65.00
Ending balance: $470.00

Verdict: REPLAY CLEAR

This is a simple daily model with no fees, interest or pending holds.
```

### 7. The 1986 sample's pinned numbers (from the Python engine)
- On-time low: `2000` cents = **$20.00**
- Ghost low (+2): `-500` cents = **−$5.00**
- Replay low: `21500` cents = **$215.00** (verdict REPLAY CLEAR, one move: Record Player day 4 → day 12)
- Ending balance: `109500` cents = **$1,095.00**

### 8. Anything I could not do / chose not to do
- Python on PATH is 3.13.5, not 3.12. I kept `docs/py` pure standard library and 3.12-compatible, and touched no engine file, so this does not affect the shipped code.
- Part C reuses the paired-base-month mechanism (`pairedBase`, as TRY A SAMPLE STATEMENT uses): the QIF bills are expenses, so the resulting month pairs them with `sample-1986.json` (carrying the two paychecks and the flexible purchase). The base month's dollar amounts are inputs the engine parses; the pinned lows/ending appear only in `tests/test_sample_1986.py`, computed by the engine, never as hand-typed text in the page.
- SAVE PLAN shows only on a *feasible* replay with ≥1 move; NO SAFE REPLAY (whose closest option still lists moves) and no-move REPLAY CLEAR both hide it, matching "when there is no move … there is no SAVE PLAN button."
- No `git commit`, `push` or `tag`; no forbidden ports or folders touched; scratch in `/tmp` was removed.Let me audit each changed area against the new acceptance criteria and check for test coverage gaps.
[tool] Check money handling in changed files
The `Number(v)`/`parseFloat` uses are on the **whole-dollar cushion count** (0–1000, an integer), not on a money amount in cents. The actual cushion in cents (`min_buffer`) is always a dollar string (e.g. `"75.00"`) that the Python engine parses with `decimal.Decimal`. JavaScript never computes cents for the cushion — it sets `min_buffer = ${n}.00` where `n` is a validated whole dollar. `bufferCentsNow` does `parseFloat(v)*100` but that is display-only (chart cushion line position / warning-colour threshold), matching the pre-existing pattern already in the file. No new money arithmetic in JS.

Now the optimizer / alt_day check:
[tool] Verify optimizer unchanged and alt_day authorization
The optimizer is unchanged (sha256 identical) and still only moves a flexible expense to its single authorized `alt_day`. The 1986 base has one flexible row (`splurge`, `alt_day=12`); the pinned test asserts the only move is `("Record Player", 4, 12)` — exactly to day 12, the authorized `alt_day`. The move set is validated by the engine, which I did not touch, so Financial Correctness rules 3 and 4 hold by construction.

Now the coverage audit: map each touched criterion to its test.
[tool] Map tests to features
Here is the audit.

## Hook audit — acceptance criteria vs. tests

### Money is integer cents
Pass. No new money arithmetic in JavaScript. The custom cushion is a validated whole-dollar integer (0–1000); the scenario's `min_buffer` is set as a dollar string (`"75.00"`) that the Python engine parses with `decimal.Decimal`. `buildPlanText` receives already-formatted tile strings and does no arithmetic. The only `parseFloat` on an amount (`bufferCentsNow`) is the pre-existing display helper for the chart cushion line, not a value written back to the scenario.

### Optimizer only uses authorized `alt_day`
Pass, by construction. `optimizer.py`, `api.py`, `model.py`, `engine.py` are byte-identical to HEAD (sha256). The 1986 base month has one flexible row (`splurge`, `alt_day=12`); the engine's move set is `[("Record Player", 4, 12)]` — only the authorized day. Financial-correctness rules 3 and 4 are untouched.

### Each touched criterion and its test

| Criterion (touched by my change) | Test | Covered? |
|---|---|---|
| 9.11 custom cushion validity (`customBufferProblem`) | `test_custom_buffer_*` (3 tests) | yes |
| 9.11 interface: Custom reveals input, invalid keeps last good + `aria-invalid` | `smoke_session19.py` Part A | yes |
| 10.18 deep link any whole dollar 0–1000; out-of-range named | `test_deeplink_buffer_75_...`, `test_deeplink_buffer_out_of_range_...`, `test_deeplink_every_valid_buffer`, `test_build_deep_link_carries_a_custom_whole_dollar_buffer`; smoke `?buffer=75`/`?buffer=100` | yes |
| 6.53 `buildPlanText` content/format | `test_plan_text_*` (4 tests) | yes |
| 6.53 SAVE PLAN shown/hidden, ≥44 px, file strings | `smoke_session19.py` Part B (both cases) | yes |
| 6.54 1986 pinned numbers via engine; 3 bills / 2 paychecks; QIF record count; Quicken form | `test_sample_1986.py` (4 tests) + `test_qif_1986_sample_file_reads_bills_and_paychecks` | yes |
| 6.54 one-press flow: VIEW on, delay 2, verdict, status line | `smoke_session19.py` Part C | yes |
| Part D scroll-padding so focus/tiles clear the sticky bar | `smoke_session19.py` Part D (3 viewports) | yes |

### Gaps I found and closed
Two interface sub-clauses of **6.54** that I implemented but had no dedicated assertion for:
1. **"SHALL NOT touch the save slot unless the user's normal save rules allow it."** My handler uses `load(..., {touched: true})` and never calls `saveSlot()` directly, so `slotWriteAllowed` still governs writes — but no test asserted the slot is left alone.
2. **The 1986 DEMO asks the same `confirmReplace` before replacing an edited register.** The smoke runs on an unedited sample (no dialog), so the confirm path was unexercised.

These belong to **task 125 (Part C: one-click Resurrection)** and **task 127 (Session 19 browser smoke script)**. Let me add the two assertions to the smoke script.
[tool] Replace in File
[tool] Re-run smoke with new Part C assertions
Both new assertions pass and the full smoke is still green (EXIT=0). Let me refresh the saved evidence and confirm pytest still passes.
[tool] Save evidence and confirm pytest
Audit complete. Summary of findings:

## Hook audit result

**Money is integer cents** — confirmed. No new money arithmetic in JavaScript. The custom cushion is a validated whole-dollar integer; `min_buffer` is written as a dollar string the Python engine parses with `decimal.Decimal`. `buildPlanText` only formats strings the page already shows.

**Optimizer only uses authorized `alt_day`** — confirmed. `optimizer.py`, `api.py`, `model.py`, `engine.py` are byte-identical to HEAD (sha256). The 1986 month's only move is to the authorized `alt_day=12`, asserted by `test_sample_1986.py`.

**Coverage gaps found and closed.** Every new criterion (9.11, 10.18, 6.53, 6.54, Part D) had a test, except two interface sub-clauses of **criterion 6.54** that my change touched but no test exercised:
1. the 1986 DEMO must not write the save slot unless the normal save rules allow it;
2. it must ask the same `confirmReplace` before replacing an edited register.

These belong to **tasks 125 (Part C) and 127 (smoke script)**. I added two assertions to `scripts/smoke_session19.py`: the save slot stays `null`/unticked after the demo, and on an edited register the demo opens the confirm dialog and KEEP MY MONTH leaves the month and 1986 VIEW unchanged. Both pass; `448 passed, 1 skipped` and `smoke_session19` EXIT=0. `evidence/smoke-session-19.txt` was refreshed. No new money math and no engine-file change were introduced by the fix.
````
