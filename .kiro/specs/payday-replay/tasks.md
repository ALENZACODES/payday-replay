# Implementation Plan

- [x] 1. Set up the project structure
  - Create `docs/py`, `tests`, `scripts`, pinned dev requirements
  - _Requirements: 6.1_

- [x] 2. Build the scenario model
  - [x] 2.1 Frozen `Transaction` and `Scenario` dataclasses with integer cents
  - [x] 2.2 Decimal dollar parsing that rejects fractions of a cent
  - [x] 2.3 Validation rules with readable messages
  - _Requirements: 1.1, 1.2, 4.1, 4.2, 4.3_

- [x] 3. Build the simulation engine
  - [x] 3.1 Day buckets with outflows before inflows
  - [x] 3.2 Timeline summary: worst balance, worst day, shortfall days, ending
  - _Requirements: 1.3, 1.4, 1.5_

- [x] 4. Add Ghost Mode
  - Delay delayable deposits, report deposits outside the window
  - _Requirements: 2.2, 2.3_

- [x] 5. Build the replay optimizer
  - [x] 5.1 Enumerate all authorized schedules
  - [x] 5.2 Rank by changes, worst balance, total shift, id order
  - [x] 5.3 Closest option when nothing is feasible
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

- [x] 6. JSON API with error list
  - _Requirements: 4.4_

- [x] 7. Write unit tests and pin the sample scenario numbers
  - _Requirements: 1, 2, 3, 4_

- [x] 8. Write property tests for the seven correctness properties
  - _Requirements: 3.6, design properties 1 to 7_

- [x] 9. Build the retro interface
  - [x] 9.1 Boot screen, register editor, ghost delay control
  - [x] 9.2 Stepped pixel chart for on time, ghost and replay timelines
  - [x] 9.3 Score panel and plain language move list
  - [x] 9.4 Muted by default chiptune sound effects
  - _Requirements: 2.1, 2.4, 6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 10. Connect the Pyodide runtime
  - Load pinned Pyodide, mount `docs/py`, call `api.run`
  - _Requirements: 5.4_

- [x] 11. Save files and the browser save slot
  - _Requirements: 5.1, 5.2, 5.3_

- [x] 12. Release checks
  - Headless browser smoke test, link check, GitHub Pages deploy
  - _Requirements: all_

- [x] 13. Surface outside-window deposits in the interface
  - Read `outside_window` from each timeline in the API result and display a warning in the result panel naming any deposit the ghost delay pushed past the horizon.
  - _Requirements: 2.3, 2.5_

- [x] 14. Add a test for Req 5.2 (import re-runs the engine)
  - Add a unit or integration test that loads a save-file JSON, confirms `analyze` is called, and asserts the result numbers match a fresh run rather than the stored replay summary.
  - _Requirements: 5.2_

- [x] 15. Add an accessibility smoke test for Req 6.3
  - Done with task 31: scripts/smoke_test.py runs a keyboard only path and axe-core (0 serious or critical violations, Dec 3 2026). The spec-task-verification hook never fired in our runs.
  - Add a headless check (axe-core or similar CLI tool, or a focused pytest-playwright test) that the register table, delay buttons, Replay button and result region pass basic ARIA and keyboard-focus rules.
  - _Requirements: 6.3_

- [x] 16. Hook catches sample regressions (Defect 1)
  - Extend check_sample.py to assert 4 schedules, 1 feasible schedule, 2 changes, verdict REPLAY CLEAR, and the two specific moves phones 3→11 and gear 5→12. Fix hook-check.sh to capture the check_sample exit code and exit 1 if either pytest or check_sample fails; log both codes in evidence/hook-runs.log.
  - _Requirements: all_

- [x] 17. Strict cent parsing and limits (Defect 2)
  - Rewrite to_cents to accept only plain amounts (optional sign, optional leading $, correct thousands grouping, up to two decimal places). Reject scientific notation, misplaced commas and embedded symbols. Cap any single amount and the starting balance at $10,000,000.00. Cap transactions at 200. Make delayable a strict boolean (true/false or the strings "true"/"false"); reject anything else with a readable error.
  - _Requirements: 1.2, 4.5_

- [x] 18. Safe save-file import (Defect 3)
  - Add load_save(text) and run_save(text) to api.py. load_save accepts a raw scenario or a save envelope {format: "payday-replay-save", version: 1, scenario: {...}}, rejects other formats, unsupported versions, non-object roots, a missing or non-list transactions field, and input over 200 KB. Always re-runs the engine; never trusts the stored replay summary.
  - tracked in .kiro/specs/untrusted-save-files
  - _Requirements: 5.5, 5.6_

- [x] 19. Safe rendering of user text
  - Ensure the interface renders all user-supplied labels and scenario names as text content (not innerHTML) so no input can alter the page structure.
  - tracked in .kiro/specs/untrusted-save-files
  - _Requirements: 6.7_

- [x] 20. No stale results on invalid input
  - When validation errors are present the interface clears the result panel and disables the Replay and Save buttons; re-enables them only after the register is valid again. Validate quietly on input, show errors only on change/blur.
  - _Requirements: 6.6_

- [x] 21. Explicit alternative day authorization
  - When a row becomes Flexible set alt_day to null and require the user to type one; clear alt_day when it goes back to Fixed or Income. Hint text: "Enter one alternative day you would genuinely accept. Replay only considers dates you allow." Replay stays disabled with a readable reason until each flexible row has a valid alt day. When nothing is flexible, do not say "Press Replay".
  - _Requirements: 3.1, 6.8_

- [x] 22. Replay preview separate from editable days
  - The day input always shows the original day; the proposed day appears beside it (e.g. "-> 11"). Remove the special case in onEdit. Rewind hides proposals. Cancel any pending edit timer on Replay, Rewind, Sample, New, and load.
  - _Requirements: 6.9_

- [x] 23. Startup and storage resilience
  - Check response.ok on every Python module and sample fetch. Load modules in parallel. Show a startup error with a Retry button. Wrap localStorage in try/catch and fall back to the sample with a warning if the slot is corrupt. Add a noscript message plus og:title, og:description, og:image (use docs/assets/og.png if present, else skip og:image) and twitter:card meta tags in index.html.
  - _Requirements: 6.10_

- [x] 24. Mobile layout at 390 px
  - style.css grid columns minmax(0,1fr); .boot-logo font-size clamp(30px,11vw,56px); .boot-text clamp(18px,4.6vw,30px); .errors left:16px;right:16px;margin:0 auto;width:fit-content with no transform; a max-width:700px block that stacks each register row into two captioned lines and puts .scores in one column; touch targets ~44px; in app.js renderChart use a 560-wide viewBox when #chart is narrower than 560px. No horizontal page scroll at 390x844.
  - _Requirements: 6.12_

- [x] 25. Financial assumptions shown in the UI
  - Show shortfall days ("with N days below zero") for ghost and replay timelines, feasible count, "ON-TIME ENDING" label, day 0 shown as Starting balance, and a one-line note near the timeline: "Bills are modeled before deposits on the same day. Green means no projected shortfall under these assumptions, not a guarantee against overdraft."
  - _Requirements: 6.11_

- [x] 26. Type decides sign
  - In onEdit(), when a row's kind is income the amount is forced positive; when kind is fixed or flexible the amount is forced negative, regardless of what sign the user types. Test that typing "95" on an income row stores "+95" and on a fixed row stores "-95".
  - _Requirements: 1.6_

- [x] 27. User-facing error messages use row label and field names
  - In model.py: "Row {i}" becomes the row label and day (e.g. "Headphones (day 3)"); field names "Days" and "Ghost delay" instead of horizon_days and ghost_delay_days. Update tests/test_model.py to match.
  - _Requirements: 4.1_

- [x] 28. Keyboard and screen reader improvements
  - inert on header/main/footer until PRESS START; focus moves into app after start; LOAD SAVE is a real button with visible focus ring opening the hidden file input; the title is an h1; Ghost delay buttons built once with aria-pressed; keep focus after renderRegister() rebuilds; focus the new row after ADD ENTRY; "1 day late" not "1 days late"; each input has an accessible name naming its row; low opacities raised to 0.72 and 0.65; no endless blinking on START.
  - _Requirements: 6.3_

- [x] 29. Ghost voice copy and ghost icon in result
  - The error heading, the READY hint and the LOOKING SAFE line get short playful ghost-voice wording fitting the visual-design steering; show docs/assets/ghost.svg beside #message.
  - _Requirements: 6.1_

- [x] 30. pytest.ini with testpaths = tests
  - Add pytest.ini so scripts/smoke_test.py is not collected by pytest.
  - _Requirements: all_

- [x] 31. Smoke test enhancements
  - In scripts/smoke_test.py: wait for #s-ghost b to read -$130.00 instead of a fixed sleep; add checks at 390x844 (no horizontal scroll: document.documentElement.scrollWidth <= 390), keyboard-only path (Tab to START, Enter, Tab to Ghost 2-day button, Enter, Tab to REPLAY, Enter, final worst reads $65.00), and run axe-core if it can be loaded from a CDN, failing on serious or critical violations.
  - _Requirements: 6.3, 6.12_

- [x] 32. Bump Python module cache key to ?v=3
  - Change the ?v=2 cache-busting query in docs/app.js to ?v=3 because model.py and api.py changed since the last deploy.
  - _Requirements: all_

- [x] 33. Sound (built outside Kiro, no Kiro session)
  - docs/audio.js: Web Audio effects and a quiet loop, SOUND ON/OFF toggle with aria-pressed, remembered choice, first click unlock.
  - _Requirements: 6.4_

- [x] 34. IMPORT BILLS (built outside Kiro, no Kiro session)
  - docs/bills.js dialog, docs/py/bills.py parser and recurring detection, api.add_bills merging through load_save, pdf.js and tesseract.js loaded on demand, tests/test_bills.py and fixtures.
  - _Requirements: 7.1 to 7.10_

- [x] 35. Importer fixes after an outside review (built outside Kiro, no Kiro session)
  - One job per column, majority sign rule, income words, years numbered in file order, amounts that were actually charged, property test written first and its failing output kept in evidence/bill-importer-property-test-first-run.txt.
  - _Requirements: 7.3, 7.4, 7.6, 7.7_

- [x] 36. TRY A SAMPLE STATEMENT with a paired month (built outside Kiro, no Kiro session)
  - docs/sample-statement.csv and docs/sample-month.json: 256 schedules, shortfall of $564.02 that Replay lifts to $40.98, dead end at +3.
  - _Requirements: 7.11_

- [x] 37. Importer accuracy after a second outside review (built outside Kiro, no Kiro session)
  - Credits no longer hide bills (CR and DR respected, both sign readings tried, user choice), incoming transfers never become bills, ambiguous slash dates ask instead of guessing, two units under one landlord stay two bills. Tests written first and failing output kept in evidence/bill-importer-defects-first-run.txt; properties 9 to 11.
  - _Requirements: 7.4, 7.12, 7.13, 7.14_

- [x] 38. First use and phone (built outside Kiro, no Kiro session)
  - Three step hint, REPLAY always on the first phone screen (sticky bar), chart labels sized in screen pixels, a question before replacing a changed month, import controls disabled while reading and stale reads dropped, estimated day and HIGH CONFIDENCE wording.
  - _Requirements: 6.12, 7.15, 7.16, 7.17_

- [x] 39. Kiro evidence in the app and a counted share (built outside Kiro, no Kiro session)
  - HOW KIRO WAS USED panel and a requirement to code to test table on the judge page; scripts/kiro_share.py counts the Kiro share from git, docs/kiro-share.json holds the last count and a test checks it against git.
  - _Requirements: none_

- [x] 40. Running balance column and the phone first screen (built outside Kiro, no Kiro session)
  - engine.row_balances and api.analyze's row_balances, a read only BALANCE column (red below zero) in posting order, property 12 (the lowest running balance equals the reported on time low, the last equals the ending balance). Phone header cut from about 300 px to 150 px, REPLAY verdict scrolled into view on a phone, body text, hints and chart labels at 20 px, desktop register fits six columns.
  - _Requirements: 6.13, 6.14, 6.16_

- [x] 41. Decimal comma amounts and the question before replacing a played month (built outside Kiro, no Kiro session)
  - parse_amount reads -950,00 as $950.00 and 1.234,56 as $1,234.56 (tests failed first, see evidence/decimal-comma-first-run.txt). Pressing REPLAY or changing the Ghost Mode delay now counts as working on the month, so NEW, SAMPLE, LOAD SAVE and the sample statement ask KEEP MY MONTH or REPLACE IT.
  - _Requirements: 7.17, 7.18_

- [x] 42. 1986 VIEW (built outside Kiro, no Kiro session)
  - A toggle that draws the same register as green text on black; display only, same rows and balances, checked by the browser test and axe in that state.
  - _Requirements: 6.15_

Note on tasks 20 to 32: Kiro built them in session 6 and hit the Kiro free plan monthly usage limit while re-running the smoke test. The rest was finished outside Kiro: two keyboard path loops in scripts/smoke_test.py (START already has focus; the +2 button is about 47 Tab stops in), the empty "Press Replay" hint when nothing is flexible, ghost voice wording, and the "Move to" column header. See evidence/kiro-sessions/session-6-interface.md.

Fixes made outside Kiro after the release checks (Dec 3 2026, no Kiro session): third party notices now list Playwright, NumPy and axe-core; unused docs/assets/player.svg and its grid in scripts/make_assets.py removed; JUDGES.md caveat about hand work after the Kiro free limit.

Fixes made outside Kiro after the outside re-grade (Dec 3 2026, commit 8c6c472 at 9:45 PM, no Kiro session): score cards inside the Timeline at 1280 to 1440 px; focus stays on the Type menu; singular "lifts"; a reason shown instead of a blank chart; NEW opens a starter month in the black; skip link; assumptions note 20 px; ranking oracle no longer imports the optimizer; og:image; smoke test checks 1280, 1366, 1440 and 1600 px; requirement 6.12 says 390 px; duplicate requirement 1.6 removed (the sign rule is now 1.6). See KIRO.md.

Fixes made outside Kiro after the second outside re-grade (Dec 3 2026, commit a8c7601 at 9:57 PM, no Kiro session): save import loads the engine-validated scenario instead of re-reading the file (nested "scenario" key no longer wins); save version must be the integer 1; the browser save slot uses the same path; NEW button renamed STARTER MONTH; cache key bumped to ?v=4 because api.py changed; README section on the historical register. New tests in tests/test_api.py and scripts/smoke_test.py. See KIRO.md.

Made outside Kiro: sound (Dec 3 2026, commit c63cbd3 at 10:09 PM, no Kiro session): requirement 6 sound item changed from "start muted" to on after the first click; new docs/audio.js (Web Audio chiptune effects and a quiet loop, no audio files); SOUND ON/OFF toggle with aria-pressed and a remembered choice; AudioContext created and resumed on the first gesture; cache key ?v=5 on app.js, style.css, audio.js and the Python modules; new smoke checks. See KIRO.md.

Made outside Kiro: IMPORT BILLS (Dec 3 2026, commit d9b8126 at 10:16 PM, no Kiro session): new docs/bills.js (dialog, CSV/PDF/picture reading in the browser, review table), docs/py/bills.py (parsing and recurring bill detection), api.find_bills/run_bills and api.add_bills/run_add_bills (merge, then the load_save validation), pdf.js and tesseract.js pinned and listed in THIRD_PARTY_NOTICES.md, tests/test_bills.py with fixtures in tests/fixtures, smoke test checks, cache key ?v=6. Nothing is uploaded. See KIRO.md.

- [x] 43. Amount grammar for every import path (built outside Kiro, no Kiro session)
  - One amount grammar for CSV cells, statement text, picture text and single invoices: 950.00, 1,234.56, 950,00 and 1.234,56 are read; 12,3456, 1,23,456, 1.234,5678 and 1,2345.00 are refused and counted in a visible note. Statement text with -950,00 is detected, and -1.234,56 is no longer read as -$1.23. The tests failed first, see evidence/amount-grammar-first-run.txt (11 failed against the previous importer).
  - _Requirements: 7.18, 7.19_

- [x] 44. Bills keep their due day (built outside Kiro, no Kiro session)
  - api.add_bills now keys a duplicate on name, amount, due day (after moving a late day to the last day) and expense direction. Two $950 rents on different days are both kept ($1,500 start ends at -$400.00, not +$550.00), a same name, amount and day bill is skipped and named, and an income with the same name is not a duplicate.
  - _Requirements: 7.9, 7.20_

- [x] 45. Balance column says which schedule it shows (built outside Kiro, no Kiro session)
  - engine.row_balances takes the replay moves, api.analyze returns replay_row_balances, and the column is headed Original balance, or Replay balance after REPLAY with moved purchases on their proposed day and a visible note, including the closest option for NO SAFE REPLAY. Property 13 checks it on 250 generated months, plus the $65.00 clear case and the -$30.00 dead end. No money is added up in JavaScript.
  - _Requirements: 6.17_

- [x] 46. Crew checked as far as free (built outside Kiro, no Kiro session)
  - kirocrew doctor ran with no sign in. The coach agent registered once the install was outside /tmp (Agents registered: 1, Skills registered: 1), the engine files were re-synced and have the same SHA-256 as docs/py, and the tool and coach prompt now say the ending balance is the on time ending balance. No chat was opened and no credits were used. Evidence is in the Crew repo, evidence/crew-install-check-2026-12-04.txt.

- [x] 47. Checks run in CI (built outside Kiro, no Kiro session)
  - .github/workflows/ci.yml runs pytest, the sample check, the Kiro share recount, the importer benchmark and the browser smoke test on every push and tag, and publishes the results for that commit. .github/workflows/crew.yml checks the Crew repo's tests and verification bundle against this engine.
  - _Requirements: all_

- [x] 48. Shortfall days per timeline (built outside Kiro, no Kiro session)
  - The Replay proof line used to add the on time and late paycheck shortfall days together, which can count one calendar day twice. It now lists each timeline's count (docs/rules.js replayShortNote, tests/test_rules_js.py, smoke test).
  - _Requirements: 1.7_

- [x] 49. A CAN BE LATE switch on each paycheck (built outside Kiro, no Kiro session)
  - Income rows show a checkbox in place of Move to. Unticking it keeps that paycheck on time in Ghost Mode (the model already had the delayable field). Smoke test: unticking the sample paycheck makes the ghost low -$85.00, ticking it brings back -$130.00.
  - _Requirements: 2.6_

- [x] 50. Long PDFs are refused, not read in part (built outside Kiro, no Kiro session)
  - The PDF reader stopped at page 30 without saying so. A PDF over 30 pages is now refused with a message that says how many pages it has and what to do (docs/rules.js pdfPageProblem, tests/test_rules_js.py, scripts/import_checks.py with a real 31 page and 30 page PDF).
  - _Requirements: 7.21_

- [x] 51. Daily balance table (built outside Kiro, no Kiro session)
  - A DAILY BALANCE TABLE under the chart lists each day's lowest balance for every timeline on screen, straight from the Python timelines, as a text version of the chart. axe runs with it open.
  - _Requirements: 6.3, 6.18_

- [x] 52. Scenario fixtures (built outside Kiro, no Kiro session)
  - Six synthetic months in tests/fixtures/scenarios (student, hourly worker, freelancer, two jobs and a benefit, bills bigger than the money, a paycheck pushed past the last day), each with hand worked expected numbers checked by tests/test_scenarios.py.
  - _Requirements: 2, 3_

- [x] 53. Importer benchmark and OCR name folding (built outside Kiro, no Kiro session)
  - scripts/benchmark_importer.py scores IMPORT BILLS on 120 labeled synthetic statements in six layouts. It showed one-off duplicates when a letter was misread in one month; bills.ocr_fold now joins those, only when the two name groups never share a month. Results in evidence/importer-benchmark.md.
  - _Requirements: 7.22_

- [x] 54. Network evidence for imports (built outside Kiro, no Kiro session)
  - scripts/import_checks.py records every request while a CSV, PDF and picture are read. Only GET requests for the reader code and fonts, none with a body. evidence/privacy-network-log.json.
  - _Requirements: 5.4, 7.2_

- [x] 55. Current screenshots and build number (built outside Kiro, no Kiro session)
  - scripts/make_screenshots.py drives the app and saves media/screens. The site shows Build 12 in the footer and every file is loaded with ?v=12. Running axe with the daily table open after REPLAY found the dimmed chart legend at 4.45 to 1 contrast; it is now 0.65 opacity and passes.
  - _Requirements: 6_

- [x] 56. Build 13 fixes (built outside Kiro, no Kiro session)
  - REPLAY bar sticks to the bottom of the screen at every width while the Timeline is in view, and the Timeline comes first up to 1,259 px; checked at 1366x768, 1024x768, 1440x900 and 390x844.
  - The register hint refreshes on every edit, so the alternative day warning goes away once the day is typed.
  - Requirement 3.5: the closest option breaks equal worst balances by fewest days below zero before fewest changes; the oracle and the Crew expected output follow it.
  - Ghost sprite kept off the day labels, phone Type menu widened, fixed rows hide the empty MOVE TO box, ghost legend and pre-Replay day counts reworded.
  - SAMPLE opens a menu of the demo month and the six worked scenarios (docs/scenarios.json, checked against tests/fixtures/scenarios).
  - Crew links and the two in-app evidence links pinned to tagged commits; build 13 in the footer, every file loaded with ?v=13.


- [x] 57. Minimum cash buffer in the model
  - `model.parse_scenario` reads `min_buffer` (dollars, same grammar as start_balance), 0 to 1000.00, default 0, stored as `buffer_cents` on `Scenario`. Readable errors for negative, above 1000, more than two decimals and text. With buffer 0 the parsed scenario is unchanged.
  - _Requirements: 9.1_

- [x] 58. Buffer in the optimizer
  - `optimizer.replay` uses `sc.buffer_cents` for the feasible test and the day-below counts instead of 0. With buffer 0 every existing optimizer number is identical.
  - _Requirements: 9.2, 9.3_

- [x] 59. Shortfall explanation in the API
  - When no schedule is feasible, `api.analyze` adds a `shortfall` dict ({lowest, first_day, days, cash_needed, buffer}) for the closest option and puts the buffer in the message. The text names no loan, credit, overdraft or borrowing product.
  - _Requirements: 9.4, 9.5_

- [x] 60. Buffer round-trips in save files
  - `scenario_to_dict` writes `min_buffer` only when it is not 0, so old saves stay byte-identical, and a loaded buffer comes back on re-run.
  - _Requirements: 9.1, 5.1, 5.2_

- [x] 61. Payday stress test engine call
  - `api.stress_test(data)` evaluates delays 0 to 5 in one call, returning one row per delay (delay, safe, changes, worst, move labels, deposits left out) and `max_survivable_delay`. It honors the buffer and the not-delayable flag and never changes the scenario.
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7_

- [x] 62. Stress test browser wrapper
  - `api.run_stress(text)` returns JSON text, never raises, same style as `api.run`.
  - _Requirements: 8.1_

- [x] 63. Safety cushion control and stress row in the browser
  - A "Safety cushion" select ($0, $25, $50, $100) next to Starting balance and Days re-runs analyze on change. A compact PAYDAY STRESS TEST row of six result buttons (+0 to +5) shows SAFE or SHORT, moves and worst balance, with a "Maximum survivable delay" line. Clicking a result sets the Ghost delay and runs Replay. Buttons carry aria-labels and aria-pressed; the row fits with no horizontal scroll at 320 px and 390 px. All money math is in Python.
  - _Requirements: 8.1, 8.2, 8.3, 9.1, 6.3, 6.12_

- [x] 64. NO SAFE REPLAY explanation in the browser
  - On NO SAFE REPLAY the explanation shows as a short list (lowest achievable balance, first day below the cushion, days below the cushion, extra cash needed at the start of the month) plus "Informational only, under these assumptions. Not advice." It never suggests borrowing.
  - _Requirements: 9.4, 9.5_

- [x] 65. Smoke test for the cushion and stress row
  - `scripts/smoke_test.py` checks the stress row shows SAFE SAFE SAFE SHORT SHORT SHORT and max 2 days for the demo month, clicking +3 shows NO SAFE REPLAY with the explanation, and the $100 cushion at +2 shows extra cash needed $35.00. axe reports 0 violations.
  - _Requirements: 8.3, 9.4_

- [x] 66. One build number for every asset (build 14)
  - `docs/app.js` carries a single `BUILD` constant ("14") used for every fetch (the Python modules, `sample.json`, `scenarios.json`, `kiro-share.json`); `docs/index.html` stamps every local asset with `?v=14`, the footer reads "Build 14, Dec 4 2026". `tests/test_build_version.py` fails if any local asset in `index.html` or any fetch in `app.js` lacks `?v=14`, or if the footer build number differs.
  - _Requirements: 6.19_

- [x] 67. Sample download failure warning with RETRY
  - WHEN `sample.json` fails to load, `app.js` shows a warning in the result area ("The sample month did not load. Check your connection and press RETRY.") with a RETRY button that re-fetches, instead of a silent blank month. The STARTER MONTH and the rest of the app stay usable. The smoke test routes `sample.json` to a 503 once, checks the warning, presses RETRY and sees the sample numbers.
  - _Requirements: 6.20_

- [x] 68. Ending balance clarity, on-time and late payday
  - The ending score keeps the ON-TIME ENDING label and, when the ghost timeline is on screen, shows a second small line "Late payday ending $X" (baseline[1].ending). WHEN a delayed deposit lands past the last day the line says "(paycheck lands after day N, not counted)" from `outside_window_labels`. The browser only formats; numbers come from the engine. The smoke test asserts both the normal line and the past-horizon line (a paycheck on day 28 delayed 5 days).
  - _Requirements: 6.21_

- [x] 69. axe across interface states, failing loudly
  - `scripts/smoke_test.py` runs axe-core on the boot screen, the sample selector dialog, the IMPORT BILLS dialog, an invalid register, replay success, replay failure with the NO SAFE REPLAY explanation visible, and the evidence dialog, printing one line per state "axe <state>: N violations". axe is loaded from the pinned CDN with one retry and the test FAILS (does not skip) if it cannot load.
  - _Requirements: 6.22, 6.3_

- [x] 70. Widths and zoom in the smoke test
  - The smoke test loads the sample at widths 320, 360, 375, 390, 768, 1024 and 1366 (height 800, plus 844 for phones) and at 200% zoom (683x384 at device scale factor 2), asserting no horizontal page scroll, REPLAY and the stress row visible after scrolling into view, and no clipped text in the score cards. One line printed per width.
  - _Requirements: 6.23, 6.12_

- [x] 71. Evidence dialog Crew test count
  - The HOW KIRO WAS USED dialog in `index.html` describes the Crew companion as "The Crew companion has 58 tests: 57 pass on their own and 1 more runs when the web repository sits next to it." No other number in the dialog changes.
  - _Requirements: 6.24_

- [x] 72. Shortfall explanation at the default $0 cushion
  - `api.analyze` attaches `shortfall` on every NO SAFE REPLAY result, buffer 0 included, with every other key and value identical at buffer 0 (demo month +3: lowest -$30.00, first day 11, 1 day below zero, extra cash $30.00). `_shortfall` asserts the first day below the cushion instead of defaulting to day 1. `tests/test_buffer.py` and the buffer-0 snapshot say exactly that, the +3 numbers are checked with an independent calculation, and the smoke test shows the +3 explanation list at $0.
  - _Requirements: 9.4, 9.6_

- [x] 73. Session 8 production interface checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py` and `python3 scripts/smoke_test.py` all pass; the full smoke output is saved to `evidence/smoke-build14.txt` and `evidence/development-log.md` has a Session 8 entry.
  - _Requirements: 6.19, 6.20, 6.21, 6.22, 6.23, 6.24, 9.6_

- [x] 74. parseDeepLink pure function in docs/rules.js
  - Add `parseDeepLink(search)` to `docs/rules.js`: query string in, `{sample, delay, buffer, replay, evidence, ignored}` out, no page access. Recognises `sample` (demo or the six scenario ids), `delay` (0..5), `buffer` (0, 25, 50, 100), `replay` (1), `evidence` (1). Unknown parameters (including `v`) are ignored silently; a known parameter with an invalid value is dropped and appended to `ignored` as `{param, value, reason}`. `sample` defaults to `demo` when any recognised parameter is present and `sample` is absent, and is `null` when no deep-link parameter is present. A repeated parameter uses its first value.
  - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.8, 10.9_

- [x] 75. Unit tests for parseDeepLink
  - Add tests to `tests/test_rules_js.py` (the existing Node path) covering every example (`?delay=3&replay=1`, `?delay=2&replay=1`, `?delay=2&buffer=100&replay=1`, `?sample=bills-exceed-funds`, `?evidence=1`), the defaults, every invalid value (delay=9, buffer=33, sample=nope, replay=yes), unknown parameters (v=14) and repeated parameters (first wins).
  - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.8, 10.9_

- [x] 76. Apply deep links on load in app.js
  - `main()` calls `parseDeepLink(location.search)` once. When any recognised parameter is present the boot screen advances on its own after Python is ready (no PRESS START click) and sound stays off until the first real key or pointer gesture. The chosen sample loads, delay and buffer are set, REPLAY is pressed when `replay=1`, the evidence dialog opens when `evidence=1`, and each ignored parameter prints one short notice in the result area naming it.
  - _Requirements: 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8_

- [x] 77. Browser checks for deep links
  - `scripts/smoke_test.py` loads each deep-link example and asserts the exact numbers on screen (+3: closest -$30.00; +2: REPLAY CLEAR; +2 with $100: NO SAFE REPLAY, extra cash $35.00), that `?sample=bills-exceed-funds` loads that scenario and `?evidence=1` opens the dialog, that an invalid value shows the one-line notice, and that the boot screen advanced without a click. axe-core runs (same pinned loader, failing loudly) for each deep-link state.
  - _Requirements: 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 6.22_

- [x] 78. Cushion line on the chart
  - `renderChart` draws a dashed horizontal line at the cushion, labelled "CUSHION $N" with the amount in use, in addition to the ZERO line, when the cushion is above $0, and none at $0. The smoke test asserts the cushion line exists in the chart SVG at $100 and is absent at $0.
  - _Requirements: 9.7_

- [x] 79. Warning-coloured replay low below the cushion
  - The REPLAY LOW score and the replay timeline line use the warning colour, not the success colour, when the replay worst balance is below the cushion, even when it is at or above zero. The smoke test asserts REPLAY LOW is not shown in the success colour at a $100 cushion with Ghost +2 (REPLAY LOW $65.00). Contrast stays at or above WCAG AA.
  - _Requirements: 9.8_

- [x] 80. Invalid field marking
  - When validation flags a field, `app.js` sets `aria-invalid="true"`, points `aria-describedby` at a "Check the red box" message, and CSS on `[aria-invalid="true"]` draws a red outline of at least 2px (not colour alone). When the value is fixed the attributes are removed. The smoke test sets and clears `aria-invalid` for a register amount ("abc"), a day out of range (45), an empty description and the starting balance, and checks the outline is at least 2px. axe-core runs for the invalid-field state.
  - _Requirements: 6.25, 6.22_

- [x] 81. RETRY warning at the top of the Timeline panel
  - `showSampleWarning` prepends the warning to `section.play`, before the register and chart, visible without scrolling at 1024x768 after the boot screen, without moving focus. The smoke test routes `sample.json` to a 503 once, checks the warning top is within the first 768px at 1024x768, and that RETRY still loads the sample.
  - _Requirements: 6.26_

- [x] 82. Session 9 interface checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py` and `python3 scripts/smoke_test.py` all pass; the full smoke output is saved to `evidence/smoke-session9.txt` and `evidence/development-log.md` has a Session 9 entry.
  - _Requirements: 10.1, 9.7, 9.8, 6.25, 6.26_

- [x] 83. Score amounts on one line and sized to fit below 375 px
  - Add `white-space: nowrap` to `.score b`. Below 375 px drop the score amount font size so the longest sample amount (-$564.02 in the sample statement month, -$130.00 in the demo month) fits a two-column tile at 320 and 360 px without wrapping or clipping. Widen the smoke test so that, at every width in the list (320, 360, 375, 390, 768, 1024, 1366), each `.score b` is one line tall (offsetHeight at most 1.5 × its line height) and does not overflow its `.score` tile.
  - _Requirements: 6.27, 6.23_

- [x] 84. Ghost Mode buttons inside the panel at 320 px, axis labels not overlapping
  - Make `#delay-btns` wrap and, below 360 px, shrink the buttons so every delay button (including "+5") lies inside the Ghost Mode panel's content box at 320 px. Thin or shorten the chart day-axis labels at narrow render widths so no two axis text boxes overlap. Smoke assertions: every delay button's right edge is within its panel's content box at all widths, and no two chart axis text bounding boxes overlap at all widths.
  - _Requirements: 6.28, 6.12_

- [x] 85. NO SAFE REPLAY caption names where the shortfall is
  - Add `replayBalanceNote(result)` to `docs/rules.js`: feasible → the existing caption; not feasible with the on-time column at or above zero → "Replay balance: the closest option, on time. It goes short in the late-paycheck timeline (lowest -$X on day N)." with numbers from `replay.timelines[1]`; not feasible with the on-time column itself short → the same shape naming the on-time timeline's lowest and day. `app.js` uses it in `markBalances` instead of the inline "still short" string. Unit test the wording in `tests/test_rules_js.py` and smoke-check it at `?delay=3&replay=1`.
  - _Requirements: 6.29, 6.17_

- [x] 86. Ghost bored copy respects the delay
  - Add `ghostBoredNote(delay)` to `docs/rules.js`: delay 0 keeps "Nothing dips below zero. The ghost is bored. Try Ghost Mode to see a late paycheck."; a delay above 0 returns "Nothing dips below zero, even with the paycheck N days late. The ghost is bored." `app.js` uses it for the no-shortfall message. Unit test and a smoke check where an edit makes a delay above 0 safe.
  - _Requirements: 6.30_

- [x] 87. Stress tiles legible and spelled out
  - Keep `.stress-btn .st-tag` (SAFE/SHORT) at 12 px or larger at every width (remove the rule that dropped it to 7 px below 420 px). Replace the visible "N mv" with "no moves", "1 move" or "N moves". Keep each tile's `aria-label` reading the delay, verdict and move count in words. Smoke assertion on the computed `.st-tag` font size at 320 and 1366 px (>= 12 px).
  - _Requirements: 6.31_

- [x] 88. Build 15 stamping everywhere, with a widened test
  - Set `BUILD = "15"` in `docs/app.js`. Stamp every static import and fetch in every `docs/*.js` (including `bills.js`'s `rules.js` import and its `sample-statement.csv` and `sample-month.json` fetches, and `app.js`'s `assets/ghost.svg` chart reference), every local `src`/`href` in `docs/index.html`, every `url()` in `docs/style.css`, the `<meta name="build">` tag (15) and the footer ("Build 15, Dec 4 2026"), plus any og:image or icon link. Widen `tests/test_build_version.py` to fail if any static import or fetch in any `docs/*.js` lacks the stamp, any local `src`/`href` in `index.html` lacks `?v=15`, any `url()` in `style.css` lacks `?v=15`, the meta tag or footer differs from `BUILD`, or `BUILD` differs across files. Write the widened test first and save its failing output. Leave `docs/judges.html` alone.
  - _Requirements: 6.32, 6.19_

- [x] 89. Session 10 interface checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py` and `python3 scripts/smoke_test.py` all pass; the full smoke output is saved to `evidence/smoke-build15.txt`, the first failing run to `evidence/session-10-first-run.txt`, and `evidence/development-log.md` has a Session 10 entry.
  - _Requirements: 6.27, 6.28, 6.29, 6.30, 6.31, 6.32_

- [x] 90. Skip link stays hidden on deep links
  - `boot(auto)` sets `state.startedByKeyboard = false` and `main()` focuses the `h1` title on the auto branch, so the yellow "Skip to Ghost Mode and Replay" box does not appear over the title on any deep link. The smoke test opens a deep link at 1366x768 and asserts the skip link is off-screen (top < 0 or zero size) and does not overlap the h1.
  - _Requirements: 6.33, 10.11_

- [x] 91. Verdict scrolled into view at every width after REPLAY
  - `#result` is scrolled into view with `{block: "center"}` (no smooth animation under `prefers-reduced-motion`) at every width after REPLAY, after a stress-tile click and after a `replay=1` deep link, not only under 700 px. The smoke test, at 1024x768, 1280x720, 1366x768, 1440x900 and 1536x864, asserts the `#result` verdict line is inside the viewport after REPLAY and after `?delay=2&replay=1`.
  - _Requirements: 6.34_

- [x] 92. Deep link never wipes the save slot
  - While a deep link drives the interface and the month is unedited, `saveSlot()` is a no-op (a `state.deepActive` flag cleared on the first real gesture), and a one-line notice "Opened a shared link. Your saved month is still kept." shows near the top of the result area when a slot exists. The smoke test saves a month (8 rows, start 999.00), opens `?delay=2&replay=1`, reloads with no query, and asserts the saved month comes back unchanged.
  - _Requirements: 6.35, 10.12_

- [x] 93. Four-digit score amounts fit their tile
  - `.score b` keeps `white-space: nowrap`; the amount font size shrinks by string length (a `data-long` attribute plus a CSS length rule) so every amount in all seven SAMPLE entries fits inside its `.score` tile at 320, 360, 375, 390, 768, 1024 and 1366 px, including -$1,020.00 in the fixed-bills sample. Requirement 6.27's longest-amount text is corrected to -$1,020.00. The smoke test loads every SAMPLE entry, presses REPLAY where possible, and asserts every `.score b` is one line with its `scrollWidth` inside the tile at those widths.
  - _Requirements: 6.36, 6.27, 6.23_

- [x] 94. D30 chart label not clipped
  - `renderChart` draws the last day label with `text-anchor="end"` (or otherwise keeps it inside the plot), so "D30" is not clipped at 320 or 360 px. The smoke test asserts every `<text>` in the chart SVG has a bounding box inside the SVG's box at every width.
  - _Requirements: 6.37_

- [x] 95. Cushion honoured before REPLAY in Ghost Mode
  - `cushionVerdictNote(worstBeforeCents, bufferCents)` in `docs/rules.js` returns the under-cushion wording and a warn flag when the lowest on-screen balance before REPLAY is below the cushion, even at or above zero; `app.js` uses it so the pre-REPLAY verdict and colour follow the cushion, not just zero. Unit tested in `tests/test_rules_js.py`, plus a smoke check at `?buffer=100&delay=2` before REPLAY showing the under-cushion warning, not green.
  - _Requirements: 9.9_

- [x] 96. Cushion caption names the timeline that holds the low
  - `replayBalanceNote`'s under-cushion branch names the timeline holding the lowest achievable balance ("on time" or "the late-paycheck timeline, N days late") with the number from that timeline, never calling a late low "on time". Unit tested for this branch in `tests/test_rules_js.py`, plus a smoke check at `?buffer=100&delay=2&replay=1`.
  - _Requirements: 9.10, 6.29_

- [x] 97. Invalid-field focus keeps the ring and names the real error
  - A `[aria-invalid="true"]:focus-visible` rule keeps the gold focus ring plus a red box-shadow as a second cue. The per-field message and the summary line carry the real error for that field (for example "Amount needs at most 2 decimals, like 12.34") instead of "Check the red box". The smoke test checks the field description text is the real error, and axe runs for the invalid-field focus state.
  - _Requirements: 6.38, 6.25, 6.22_

- [x] 98. Evidence dialog opens at its top
  - On open the evidence dialog's `scrollTop` is set to 0 and focus moves to its heading. The smoke test asserts `scrollTop` is 0 after open at 1024x768 and 390x844.
  - _Requirements: 6.39_

- [x] 99. Tab order follows reading order
  - The Timeline section is placed before the register in the DOM; the desktop two-column layout is kept with `grid-template-areas`. The smoke test asserts, at 1024 and 390, the first focusable control inside the Timeline section comes before the first register input in tab order.
  - _Requirements: 6.40_

- [x] 100. Small items: notice, alert, footer stamp, border contrast
  - The ignored-link notice moves to the top of the first screen; the RETRY warning gets `role="alert"`; the footer `judges.html` link is stamped `?v=<BUILD>`; field borders reach at least 3:1 against the panel. Smoke or unit checks for each.
  - _Requirements: 6.41_

- [x] 101. Build 16 stamping everywhere
  - `BUILD = "16"`, every `?v=` stamp becomes `?v=16` (imports, fetches, `url()` in style.css, local `src`/`href` in index.html including the footer `judges.html` link), the meta build tag is 16 and the footer reads "Build 16, Dec 4 2026". `tests/test_build_version.py` expects 16 and fails on any unstamped local href and any stamp other than `?v=16`. `docs/judges.html` is left alone.
  - _Requirements: 6.32, 6.19_

- [x] 102. Session 11 reviewer checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py` and `python3 scripts/smoke_test.py` all pass; the full smoke output is saved to `evidence/smoke-build16.txt`, the first failing run to `evidence/session-11-first-run.txt`, and `evidence/development-log.md` has a Session 11 entry.
  - _Requirements: 6.33, 6.34, 6.35, 6.36, 6.37, 6.38, 6.39, 6.40, 6.41, 9.9, 9.10, 10.11, 10.12_

- [x] 103. Session 12 tests first, failing run saved
  - Write the new pytest assertions (`buildDeepLink` round trips and `dayLabel` cases in `tests/test_rules_js.py`; `qifToRows` unit tests in `tests/test_rules_js.py`; the QIF harness test and the QIF round-trip-to-cents property in `tests/test_bills.py`; the `start` parameter cases in `tests/test_rules_js.py`) and the new smoke assertions (COPY SHARE LINK copies a correct link with clipboard granted; `?start=2026-12-04&delay=2&replay=1` shows calendar dates; the QIF fixture imports and previews). Add `tests/fixtures/sample.qif` (6 to 10 made-up records). Run `python3 -m pytest -q` and `python3 scripts/smoke_test.py` before implementing and save the trimmed failing output to `evidence/session-12-first-run.txt`.
  - _Requirements: 10.13, 10.14, 6.42, 7.23_

- [x] 104. Share link (COPY SHARE LINK)
  - `buildDeepLink(state)` in `docs/rules.js` builds an absolute `https://alenza.dev/payday-replay/` URL carrying only `parseDeepLink`-accepted parameters (`sample`, `delay`, `buffer`, `replay`, `start`), round-tripping through `parseDeepLink`. `app.js` adds a "COPY SHARE LINK" button near REPLAY that builds the link for the current state, copies it with `navigator.clipboard` (read-only selectable field fallback), and announces "Link copied" in a polite live region. A hand-edited (non-sample) month still copies settings but says "Share links cover the sample months and settings, not your own rows." Unit tested in `tests/test_rules_js.py`; smoke clicks it with clipboard granted and checks the copied text.
  - _Requirements: 10.13_

- [x] 105. Calendar dates (Month starts on)
  - `dayLabel(day, startIso)` in `docs/rules.js` returns "day N (Mon D)" when `startIso` is a real ISO date and "day N" when empty/invalid, computed in local time with no drift, covering month ends and Feb 29 2028. `app.js` adds an optional "Month starts on" `<input type="date">` (default empty); when set it shows the calendar date beside each day number in the daily table, the worst-point message and the REPLAY LOW caption; when empty everything is unchanged. `parseDeepLink` validates `start=YYYY-MM-DD` and names an invalid value in `ignored`. Unit tested in `tests/test_rules_js.py`; smoke checks `?start=2026-12-04&delay=2&replay=1`.
  - _Requirements: 6.42, 10.14_

- [x] 106. QIF import
  - `qifToRows(text)` in `docs/bills.js` parses `!Type:Bank` QIF records (D date, T amount, P payee, `^` terminator), reads `M/D'YY` and `M/D/YYYY` dates and comma-thousands amounts, and returns rows in the CSV path's shape (amount as written, positive T income, negative T money out) with no cents math in JavaScript. `bills.js` routes `.qif` files through `qifToRows` → a synthesized CSV → the existing `run_bills` CSV pipeline, reusing the Python validation and review table. `.qif` is added to the `#bills-file` accept list and the import dialog says QIF files from old money programs work too, read in the browser; OFX is not claimed. `tests/fixtures/sample.qif` added. Unit tests in `tests/test_rules_js.py`, a CSV-harness test and a round-trip-to-cents property in `tests/test_bills.py`; smoke imports the fixture and sees preview rows.
  - _Requirements: 7.23_

- [x] 107. Session 12 reviewer checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py` and `python3 scripts/smoke_test.py` all pass; the full smoke output is saved to `evidence/smoke-build16.txt`, and `evidence/development-log.md` has a Session 12 entry. The sample numbers (on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00) and every Build 16 stamp are unchanged.
  - _Requirements: 10.13, 10.14, 6.42, 7.23_

- [x] 108. Session 13 tests first, failing run saved
  - Write `tests/test_judges_page.py`: build the page into `/tmp` with `make_judges_page`'s own function and fail on a `div.tw` without `tabindex` and an accessible name, any empty `<th>`, any local `src`/`href`/`url()` without `?v=16`, and any `github.com/.../payday-replay/(blob|tree)/<ref>/` link whose `<ref>` is not `kiroween-submission-2026-12-04-b16`. In the same file, test the `make_screenshots.assert_in_frame` helper against a stubbed page (both boxes inside the frame passes; a box outside raises). Run `python3 -m pytest -q tests/test_judges_page.py` BEFORE implementing and save the failing output to `evidence/session-13-first-run.txt`.
  - _Requirements: 6.43, 6.44, 6.45, 6.47_

- [x] 109. Judges page focusable table regions and no empty headers
  - `scripts/make_judges_page.py` post-processes its HTML so every `div.tw` carries `tabindex="0"`, `role="region"` and an `aria-label` (nearest preceding heading, else "Table N"), with a visible `:focus-visible` gold ring; every empty `<th>` is given real (visually-hidden) text, and a header row whose cells are all empty is turned into a plain body row (no empty `<th>`). Regenerate `docs/judges.html` after `tests/test_judges_page.py` passes.
  - _Requirements: 6.43, 6.44_

- [x] 110. Judges page stamps and b16 tag pin
  - `scripts/make_judges_page.py` sets `TAG = "kiroween-submission-2026-12-04-b16"` and stamps every local `src`/`href`/`url()` (favicon, both fonts, ghost sprite, PLAY link, storyboard images, footer) with `?v=16`; every GitHub repo link is pinned to the b16 tag. Regenerate `docs/judges.html`; `tests/test_judges_page.py` fails on any unstamped local reference or any repo link not pinned to b16.
  - _Requirements: 6.45_

- [x] 111. Hero screenshots show verdict and REPLAY LOW
  - `scripts/make_screenshots.py` scrolls `#result` into view before capturing `3-replay.png` and `4-no-safe-replay.png`, and a new `assert_in_frame(pg, path)` helper asserts `#verdict` and `#s-replay` lie inside the captured viewport, exiting non-zero otherwise. Run it against local `docs/` so `media/screens` is refreshed; PNGs replace the existing files, no new large files.
  - _Requirements: 6.47_

- [x] 112. Judges page axe scan at phone and laptop widths
  - Run axe-core on `docs/judges.html` at 390x844 and 1366x768 and save the result lines to `evidence/judges-axe-build16.txt`; it must show 0 violations at both widths.
  - _Requirements: 6.46_

- [x] 113. Session 13 reviewer checks run
  - `python3 -m pytest -q` and `python3 scripts/smoke_test.py` pass; the sample numbers (on time low -$85.00, ghost low -$130.00, replay low $65.00, ending $470.00) and every Build 16 `?v=16` stamp in `docs/` are unchanged; everything from Sessions 11 and 12 still works. Append a Session 13 entry to `evidence/development-log.md`.
  - _Requirements: 6.43, 6.44, 6.45, 6.46, 6.47_

- [x] 114. Controls row never clips or wraps
  - Fix `docs/style.css` so criterion 6.48 holds; add `scripts/layout_check.py`; add the smoke assertions; add a static pytest that no rule for `.play .controls` declares `flex-wrap: nowrap` and at least one declares `flex-wrap: wrap`.
  - _Requirements: 6.48, 6.49_
- [x] 115. Layout hook and steering rule
  - Add `.kiro/hooks/layout-regression.json` (PostFileSave on `docs/*.css`, `docs/*.html`, `docs/*.js`) running `bash scripts/layout-check.sh layout-agent-save`, which runs `scripts/layout_check.py` and appends the real output to `evidence/hook-runs.log`; add a "Controls row" rule to `.kiro/steering/visual-design.md`.
  - _Requirements: 6.49_
- [x] 116. Verdict headline stays in view for tall results
  - `resultScrollTarget` in `docs/rules.js` with unit tests; `scrollResultIntoView()` uses it; smoke checks at the eight viewports of 6.50 for `?delay=2&replay=1`, `?delay=3&replay=1` and `?sample=bills-exceed-funds&replay=1`, and after pressing REPLAY at +3.
  - _Requirements: 6.50_
- [x] 117. Save slot is held after a deep link
  - `slotWriteAllowed` in `docs/rules.js` with unit tests; `state.slotHeld`; unticked box, new notice, confirm on tick; smoke: after the deep link press +3, REPLAY and change the cushion, slot unchanged; tick then KEEP MY MONTH, slot unchanged and box unticked; tick then REPLACE IT, slot holds the linked month; plain reload after the KEEP path brings the saved month back.
  - _Requirements: 10.15, 10.16_
- [x] 118. Share link names the right sample
  - `rowsKey` in `docs/rules.js` with unit tests; `shareLink()` uses it; smoke: `?sample=freelancer&replay=1` gives a link with `sample=freelancer` and `replay=1` and no rows sentence; after editing one amount the sentence appears.
  - _Requirements: 10.17_
- [x] 119. QIF dates as Quicken writes them, and no silent skips
  - `qifScan` in `docs/bills.js`; date fix; status sentence; new fixture `tests/fixtures/quicken-padded.qif`; tests through the existing QIF harness in `tests/test_bills.py`.
  - _Requirements: 7.24, 7.25_
- [x] 120. Judges page regions have unique names
  - Fix `_wrap_tables` in `scripts/make_judges_page.py`, regenerate `docs/judges.html`, test in `tests/test_judges_page.py`, axe with every rule enabled at 390x844 and 1366x768 saved to `evidence/judges-axe-session-14.txt`.
  - _Requirements: 6.51_
- [x] 121. KIRO.md matches the repository
  - Apply the three exact replacements from the session prompt; add `tests/test_kiro_docs.py`.
  - _Requirements: 6.52_
- [x] 122. Session 14 reviewer checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py`, `python3 scripts/layout_check.py` and `python3 scripts/smoke_test.py` pass; sample numbers and every `?v=16` stamp unchanged; Sessions 11 to 13 still work. Append a Session 14 entry to `evidence/development-log.md`.
  - _Requirements: 6.48, 6.49, 6.50, 6.51, 6.52, 7.24, 7.25, 10.15, 10.16, 10.17_

- [x] 123. Part A: custom safety cushion
  - Add `customBufferProblem(value)` to `docs/rules.js` with unit tests in `tests/test_rules_js.py` (whole numbers 0 and 1000 pass; 1001, -1, 12.5, "", "abc" fail with a readable message). Add a fifth `custom` option to `#buffer` and a hidden whole-dollar input `#buffer-custom` (0 to 1000) in `docs/index.html`; wire `app.js` so choosing Custom reveals the input, a valid whole number sets `min_buffer` and recomputes, and an invalid value shows the field's real error with `aria-invalid` while the last good cushion stays in force. Update `parseDeepLink`/`buildDeepLink` for any whole dollar 0 to 1000; update the existing deep-link buffer tests to the new rule. Save slot and share link carry the custom value; a saved month with a custom cushion reloads with Custom selected and the number shown.
  - _Requirements: 9.11, 10.18_

- [x] 124. Part B: downloadable action plan
  - Add `buildPlanText(ctx)` to `docs/rules.js` with unit tests in `tests/test_rules_js.py` (title line, one line per move with and without calendar dates, the four tile strings, the verdict sentence, the closing model line). Add a `SAVE PLAN` button (`#btn-plan`, `.btn` classes, min-height 44 px) next to the result in `docs/index.html`; show it only when the replay has at least one move, hide it otherwise; download `payday-replay-plan.txt`. Smoke: `?delay=2&replay=1` shows SAVE PLAN and the file has the strings from criterion 6.53; `?delay=3&replay=1` shows none.
  - _Requirements: 6.53_

- [x] 125. Part C: one-click Resurrection
  - Write `docs/sample-1986.qif` (`!Type:Bank`, Quicken padded dates, synthetic, five months, recurring bills and two paychecks) and the paired base month `docs/sample-1986.json`. Add a `1986 DEMO` button (`#btn-1986-demo`) next to 1986 VIEW; its handler asks `confirmReplace`, reads the QIF through `qifToRows` and `api.run_bills`/`api.run_add_bills`, loads the month, turns 1986 VIEW on, sets delay 2 and runs REPLAY, with a status line "Read N QIF records from a 1986-style file, found B bills and P paychecks". Pin the resulting month's on-time low, ghost low, replay low and ending in a pytest computed by the Python engine (`tests/test_sample_1986.py`). Smoke: the button ends with 1986 VIEW on, delay 2, a verdict shown and the pinned numbers in the score tiles.
  - _Requirements: 6.54_

- [x] 126. Part D: sticky controls never cover what has focus
  - Add `scroll-padding-bottom` equal to the sticky bar height to the scroll container in `docs/style.css` (desktop and phone values). Smoke: at 320x640, 390x844 and 1366x768, tab to each control in the register and the score tiles and assert the focused element's bottom is above the sticky bar's top. Run `scripts/layout_check.py` after the CSS change.
  - _Requirements: 6.48, 6.50_

- [x] 127. Session 19 browser smoke script
  - Add `scripts/smoke_session19.py` importing helpers from `scripts/smoke_test.py` (serve, pick_sample, accept_if_asked, ensure_axe, axe_state, CHROME env), covering Parts A to D, axe 0 violations in each new state with the same rule set, and no horizontal scroll at 320 px. Save the last output to `evidence/smoke-session-19.txt`.
  - _Requirements: 6.53, 6.54, 9.11, 10.18_

- [x] 128. Session 19 reviewer checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py`, `python3 scripts/layout_check.py`, `python3 scripts/smoke_test.py`, `python3 scripts/smoke_extra_life.py`, `python3 scripts/smoke_transport.py`, `python3 scripts/smoke_files.py` and `python3 scripts/smoke_session19.py` all pass; `model.py`, `engine.py`, `optimizer.py` and `api.py` unchanged by sha256sum; `docs/` has no stamp other than `?v=16`; sample numbers unchanged. Append a Session 19 entry to `evidence/development-log.md`.
  - _Requirements: 6.53, 6.54, 9.11, 10.18_

- [x] 129. Session 20 spec and failing tests first (A and B)
  - Append acceptance criteria 6.55 and 6.56 to `requirements.md`, design notes for both parts to `design.md`, and these tasks to `tasks.md`. Add `tests/test_glyphs.py` (Part A) and `scripts/smoke_session20.py` (Part B, importing `serve`, `pick_sample`, `accept_if_asked`, `ensure_axe`, `axe_state` from `scripts/smoke_test.py` and copying its style and `CHROME` handling). Run `python3 -m pytest -q tests/test_glyphs.py` and `python3 scripts/smoke_session20.py` BEFORE any implementation and save the trimmed failing output to `evidence/session-20-first-run.txt`.
  - _Requirements: 6.55, 6.56_

- [x] 130. Part A: replace the missing button glyphs with inline pixel SVG icons
  - In `docs/extra-life.js` replace `&#10022;` on EXTRA LIFE and `&#9760;` on HAUNT ALL with original `aria-hidden="true"` inline pixel-grid SVG icons sized to the button text, filled with the Shadow `#070A14` palette colour; keep the accessible names unchanged. `tests/test_glyphs.py` passes: no button label character is outside the Press Start 2P cmap. `scripts/smoke_extra_life.py` still passes.
  - _Requirements: 6.55_

- [x] 131. Part B: keep GOT IT clear of the sticky controls bar
  - Add `scroll-margin-bottom` to `#steps-x` in `docs/style.css` equal to the sticky bar height plus a gap, so `scrollIntoView` and focus never leave GOT IT under `.play .controls`. Run `python3 scripts/layout_check.py` after the CSS change. `scripts/smoke_session20.py` passes at 320x640, 360x740, 390x844 and 1366x768 (GOT IT fully above the bar, after scroll and after tab). No bar or card redesign; no result, verdict, proof or sample change.
  - _Requirements: 6.56_

- [x] 132. Session 20 reviewer checks run
  - `python3 -m pytest -q`, `python3 scripts/check_sample.py`, `python3 scripts/layout_check.py`, `python3 scripts/smoke_test.py`, `python3 scripts/smoke_extra_life.py`, `python3 scripts/smoke_transport.py`, `python3 scripts/smoke_files.py` and `python3 scripts/smoke_session20.py` pass; save the last output of `smoke_session20.py` to `evidence/smoke-session-20.txt`; confirm the four engine files are byte-for-byte unchanged; every `?v=17` stamp and b17 link unchanged. Append a Session 20 entry to `evidence/development-log.md`.
  - _Requirements: 6.55, 6.56_
