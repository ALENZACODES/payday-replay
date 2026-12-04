# Requirements Document

## Introduction

Payday Replay resurrects the electronic check register of the 1980s as a forward looking cash flow planner. The user enters a 30 day register, the app simulates it day by day, a Ghost Mode replays the same month with a late paycheck, and an exact optimizer finds the fewest authorized date changes that keep every modeled timeline at or above zero. Everything runs in the browser through Python on Pyodide. No bank connection, no accounts, no server.

## Glossary

- **Register**: the ordered list of transactions in a scenario.
- **Fixed transaction**: an expense or deposit whose date cannot move.
- **Flexible transaction**: an expense the user marks as movable, with exactly one alternative day.
- **Ghost timeline**: the same register with every delayable deposit moved later by the ghost delay.
- **Daily low**: the balance after that day's outflows post and before that day's inflows post.
- **Worst balance**: the lowest daily low across the horizon, including the starting balance.
- **Schedule**: one choice of original or alternative day for every flexible transaction.

## Requirement 1: Exact accounting

**User Story:** As a student, I want every balance to be exact to the cent, so that I can trust the warning before payday.

### Acceptance Criteria

1. THE Engine SHALL store and compute every amount as an integer number of cents.
2. WHEN an amount is supplied in dollars THE Engine SHALL convert it with decimal arithmetic and SHALL reject amounts with more than two decimal places. THE Validator SHALL accept only plain dollar amounts: an optional leading minus, an optional single leading dollar sign, digits with optional correct thousands grouping (1,234,567 — first group one to three digits, subsequent groups exactly three digits), and an optional decimal point with one or two digits. It SHALL reject scientific notation, misplaced commas, embedded dollar signs and amounts above $10,000,000.00. THE Validator SHALL cap any single transaction amount and the starting balance at $10,000,000.00 and SHALL cap the number of transactions at 200.
3. WHEN outflows and inflows share a day THE Engine SHALL post outflows first and inflows second, so the daily low is always at most the end of day balance for that day.
4. THE Engine SHALL report for each day the daily low and the end of day balance.
5. THE Engine SHALL report the worst balance, the first day it occurs, the number of shortfall days and the ending balance.
6. THE Interface SHALL ensure the Type column decides the sign of every amount: income amounts are always stored positive and expense amounts (fixed and flexible) are always stored negative, regardless of what sign the user types.
7. THE Interface SHALL report shortfall days for each timeline separately and SHALL never add the on time and ghost counts together, because one calendar day can be short in both. (Made outside Kiro.)

## Requirement 2: Ghost Mode

**User Story:** As a young worker, I want to see what happens if my paycheck is late, so that a delay does not surprise me.

### Acceptance Criteria

1. THE User SHALL be able to choose a ghost delay of 0 to 5 days.
2. WHEN the ghost delay is greater than 0 THE Engine SHALL simulate a second timeline where every delayable deposit posts that many days later.
3. IF a delayed deposit would land after the horizon THEN THE Engine SHALL leave it out of the ghost timeline and SHALL report it as outside the window.
4. THE Interface SHALL show the on time and ghost timelines together with clear labels and colors that do not rely on color alone.
5. THE Interface SHALL surface any deposits the ghost delay pushed outside the window so the user knows they were excluded.
6. THE Interface SHALL let the user mark each deposit as able to be late or not (a CAN BE LATE switch on every income row), and the ghost timeline SHALL delay only the deposits that are ticked. (Made outside Kiro.)

## Requirement 3: Replay optimizer

**User Story:** As a user, I want the app to tell me the smallest change that fixes my month, so that I do not have to try every combination by hand.

### Acceptance Criteria

1. THE Optimizer SHALL consider only flexible transactions and only the single alternative day the user authorized for each.
2. THE Optimizer SHALL always evaluate the on time timeline and SHALL additionally evaluate the ghost timeline WHEN the ghost delay is greater than zero.
3. A schedule SHALL be feasible only WHEN its worst balance is at or above zero in every selected timeline.
4. THE Optimizer SHALL rank feasible schedules by fewest changes, then highest worst balance, then smallest total days moved, then a deterministic id order.
5. IF no schedule is feasible THEN THE Optimizer SHALL say so plainly and SHALL show the schedule with the highest worst balance as the closest option, breaking ties by fewest days below zero (the most on any one timeline, then the total across timelines), then fewest changes, then smallest total days moved, then id order. (The days below zero tie break was added outside Kiro in build 13.)
6. THE Optimizer SHALL never add, remove or change the amount of any transaction.
7. THE Scenario SHALL allow at most 10 flexible transactions so that the search stays at or below 1,024 schedules.
8. THE Optimizer SHALL never move a deposit (income transaction). Deposits never change day in any replay schedule.
9. WHEN the ghost delay is greater than zero THE Engine SHALL shift every delayable deposit later by the delay, but the Optimizer does not move deposits regardless of their delayable flag.

## Requirement 4: Validation

**User Story:** As a user, I want clear errors when my register has a mistake, so that I never get a silent wrong answer.

### Acceptance Criteria

1. THE Validator SHALL reject days outside 1 to the horizon, horizons outside 7 to 60, duplicate ids, empty labels and zero amounts.
2. THE Validator SHALL reject a flexible transaction without an alternative day, or with an alternative day equal to its original day.
3. THE Validator SHALL reject flexible deposits; only expenses can be flexible.
4. WHEN validation fails THE API SHALL return a list of readable error messages instead of a result.
5. THE Validator SHALL accept the delayable field only as a boolean true or false (or the strings "true" and "false") and SHALL reject any other value with a readable error.

## Requirement 5: Save files

**User Story:** As a user, I want to save a replay like a game save, so that I can come back to my plan later.

### Acceptance Criteria

1. THE Interface SHALL export the scenario and its replay result as a JSON save file.
2. THE Interface SHALL import a save file and SHALL rerun the engine before showing any numbers.
3. THE Interface SHALL store data in the browser only WHEN the user turns on the save slot switch.
4. THE App SHALL send no financial data to any server.
5. THE API SHALL expose a load_save function that accepts either a raw scenario object or a save envelope with format "payday-replay-save" and version 1, and SHALL reject other formats, unsupported versions, non-object roots, a missing or non-list transactions field, and input over 200 KB.
6. THE API SHALL never use a stored replay summary from a save file; it SHALL always recompute results from the scenario data.

## Requirement 6: Retro interface

**User Story:** As someone in my twenties, I want planning money to feel like a game I would actually open, so that I keep doing it.

### Acceptance Criteria

1. THE Interface SHALL use an original pixel art style with an 8 and 16 bit palette and no third party characters, logos or names.
2. THE Interface SHALL keep body text at a readable size with a contrast ratio of at least 4.5 to 1.
3. THE Interface SHALL be fully usable with a keyboard and SHALL announce results to screen readers.
4. THE Interface SHALL play original chiptune sound effects and a quiet looping tune, synthesized with Web Audio, from the first click, with a visible keyboard accessible SOUND ON/OFF toggle whose choice is remembered. _Changed by hand on Dec 3 2026: it used to start muted, so nobody heard anything._
5. THE Interface SHALL load a fictional sample scenario with one click.
6. THE Interface SHALL clear results and disable Replay and Save WHEN the register contains invalid input, and SHALL re-enable them only after all validation errors are resolved.
7. THE Interface SHALL render all user-supplied text (labels, scenario names) as text content, never as HTML, so that no user input can alter the page structure.
8. THE Interface SHALL require the user to explicitly authorize each alternative day before Replay can consider it, and SHALL make clear which day a move goes to before the user confirms.
9. THE Interface SHALL show the replay preview (proposed new days) separately from the editable original days so the user can compare them without confusion.
10. THE Interface SHALL start cleanly with no previous data visible WHEN local storage is empty, missing or corrupt.
11. THE Interface SHALL present the financial assumptions (outflows before inflows on the same day, ghost mode shifts only delayable deposits, optimizer only moves flexible expenses) somewhere visible in the UI so users understand the model.
12. THE Interface SHALL be usable on a mobile viewport of 390 pixels wide (the width the browser test checks) without horizontal scrolling or overlapping controls.
13. THE Interface SHALL show a read only running balance beside each entry (the balance after that entry posts, paychecks on time, in posting order), in red below zero, with every number computed by the Python engine and the smallest of the starting balance and these values equal to the on time low. (Made outside Kiro.)
14. THE Interface SHALL keep the phone header about 150 px tall at 390 pixels wide, and SHALL scroll the REPLAY verdict into view after REPLAY on a phone. (Made outside Kiro.)
15. THE Interface SHALL offer a 1986 VIEW toggle that draws the same register as green text on black, changing only how it looks. (Made outside Kiro.)
16. THE Interface SHALL keep body text, hints and chart labels at 20 px or larger. (Made outside Kiro.)
17. THE Interface SHALL label the balance column with the schedule it describes: Original balance (the dates as entered, paychecks on time) before REPLAY, and Replay balance (the proposed schedule, paychecks on time, moved purchases on their proposed day, rows in posting order) after it, with a visible note, and SHALL say the replay balance is the closest option and still short WHEN the verdict is NO SAFE REPLAY. Both sets of numbers are computed by the Python engine, never in JavaScript. (Made outside Kiro.)
18. THE Interface SHALL offer a daily balance table, a text version of the chart, listing each day's lowest balance for every timeline on screen, taken from the engine's timelines. (Made outside Kiro.)
19. THE Interface SHALL stamp every version-controlled asset it loads with one shared build number: a single BUILD constant in `docs/app.js` SHALL be used for every fetch (the Python modules, `sample.json`, `scenarios.json` and `kiro-share.json`), every local asset reference in `docs/index.html` SHALL carry `?v=<BUILD>`, and the footer build text SHALL name the same build number. A missing or mismatched version SHALL fail a test.
20. WHEN the sample month cannot be downloaded THE Interface SHALL show a clear warning in the result area ("The sample month did not load. Check your connection and press RETRY.") with a RETRY button that tries the download again, and SHALL keep the rest of the app usable, including the STARTER MONTH, rather than silently falling back to a blank month.
21. THE Interface SHALL label the ending score as the on-time ending, and WHEN the ghost timeline is on screen SHALL also show the late-payday ending as a second small line "Late payday ending $X". WHEN a delayed deposit lands past the last day THE ending score SHALL say "(paycheck lands after day N, not counted)". These numbers come from the engine (baseline[1].ending, outside_window_labels); the interface only formats them.
22. THE Interface SHALL pass an axe-core accessibility check (no serious or critical WCAG 2 A/AA violations) in every state the smoke test exercises: the boot screen before PRESS START, the sample selector dialog, the IMPORT BILLS dialog, an invalid register, replay success, replay failure with the NO SAFE REPLAY explanation visible, and the HOW KIRO WAS USED evidence dialog. WHEN axe-core cannot be loaded from its pinned CDN the check SHALL fail, never skip.
23. THE Interface SHALL show no horizontal page scroll, SHALL keep REPLAY and the payday stress test row reachable, and SHALL not clip text in the score cards at viewport widths 320, 360, 375, 390, 768, 1024 and 1366 pixels (and at 200% browser zoom emulated as a 683x384 viewport at device scale factor 2).
24. THE HOW KIRO WAS USED dialog SHALL describe the Crew companion as having 58 tests: 57 that pass on their own and 1 more that runs when the web repository sits next to it.
25. WHEN validation flags a field THE Interface SHALL set `aria-invalid="true"` on that input, give it a visible red outline of at least 2 pixels (not colour alone), and point `aria-describedby` at the error message. WHEN the value is fixed THE Interface SHALL remove `aria-invalid` and the describing link. This SHALL cover at least a register amount ("abc"), a day out of range (45), an empty description and the starting balance. (The describing message wording is the real per-field error, see 6.38; it no longer reads the generic "Check the red box".)
26. THE Interface SHALL place the "The sample month did not load" warning, with its RETRY button, at the top of the Timeline panel (before the register and the chart), visible without scrolling at 1024x768 after the boot screen, and SHALL NOT move keyboard focus to it.
27. THE Interface SHALL keep every score amount (`.score b`) on a single line (`white-space: nowrap`) and SHALL reduce the score amount font size so the longest sample amount (-$1,020.00 in the fixed-bills-bigger-than-the-money sample and -$130.00 in the demo month) fits inside its tile. At every width in the width list (320, 360, 375, 390, 768, 1024, 1366) each score amount SHALL be one line tall (its rendered height at most 1.5 times its line height) and SHALL NOT overflow its tile.
28. THE Interface SHALL keep every Ghost Mode delay button inside the Ghost Mode panel's content box at 320 pixels wide (its right edge within the panel), wrapping or shrinking the buttons as needed. THE chart axis labels SHALL NOT overlap at any width in the width list; at narrow widths the axis labels SHALL be thinned or shortened so no two axis text boxes overlap.
29. WHEN there is no safe replay THE Interface SHALL word the replay balance caption to name where the shortfall is rather than printing "still short" over on-time balances that are all at or above zero. WHEN the on-time replay balances (the balances shown in the column) are all at or above zero but another timeline on screen goes short, the caption SHALL read "Replay balance: the closest option, on time. It goes short in the late-paycheck timeline (lowest -$X on day N)." with the lowest balance and its day taken from the engine's short timeline. WHEN the on-time replay itself goes short the caption SHALL say that instead, with the on-time lowest and its day. The wording SHALL come from a pure function in `docs/rules.js`, unit tested without a browser.
30. WHEN Ghost Mode is set to a delay above 0 and nothing dips below zero THE Interface SHALL say "Nothing dips below zero, even with the paycheck N days late. The ghost is bored." (N the current delay). WHEN the delay is 0 it SHALL keep "Nothing dips below zero. The ghost is bored. Try Ghost Mode to see a late paycheck." The wording SHALL come from a pure function in `docs/rules.js`, unit tested without a browser.
31. THE Interface SHALL show the stress-tile SAFE and SHORT words at 12 pixels or larger at every width (including 320 pixels), SHALL write the stress-tile move count in words ("N move", "N moves" or "no moves") rather than "N mv", and SHALL give each stress tile an accessible name that reads the delay, the verdict and the move count in words.
32. THE Interface SHALL stamp every version-controlled asset with one shared build number (the `BUILD` constant in `docs/app.js`): every static import and every fetch in every `docs/*.js` file, every local `src`/`href` in `docs/index.html`, every `url()` in `docs/style.css`, the `<meta name="build">` tag and the footer build text SHALL carry the same build (`?v=<BUILD>` for imports, fetches and local references; the number itself for the meta tag and footer). A missing stamp, a mismatched stamp, or a `BUILD` that differs across files SHALL fail a test. `docs/judges.html` is generated by another script and is out of scope.
33. WHEN the app is opened through a deep link THE Interface SHALL NOT show the "Skip to Ghost Mode and Replay" link over the title: the skip link SHALL stay hidden (off-screen, zero size) and SHALL NOT overlap the `h1` title, because a deep link had no keyboard gesture. The auto-advanced boot SHALL leave `state.startedByKeyboard` false and move focus to the title (or nowhere visible), not to the skip link.
34. THE Interface SHALL scroll the REPLAY result (`#result`) into view after pressing REPLAY and after a `replay=1` deep link at every width, not only below 700 pixels, so the verdict, the moves and the REPLAY LOW tile are inside the viewport at 1024x768, 1280x720, 1366x768, 1440x900 and 1536x864. It SHALL use `scrollIntoView({block: "center"})`, or `"nearest"` and no smooth animation when `prefers-reduced-motion` is set.
35. THE Interface SHALL NOT overwrite a kept save slot with a deep-link demo. WHILE a deep link is active and the user has not edited the month, the Interface SHALL NOT call `saveSlot()`; it SHALL save only after a real user edit or action. WHEN a deep link loads over a kept save slot THE Interface SHALL show a one-line notice "Opened a shared link. Your saved month is still kept." and SHALL leave the stored slot unchanged, so reloading with no query restores the saved month unchanged.
36. THE Interface SHALL keep every score amount inside its `.score` tile for every SAMPLE menu entry (the demo month and the six scenarios), before and after REPLAY where a replay is possible, at widths 320, 360, 375, 390, 768, 1024 and 1366 pixels, with each `.score b` on one line (`white-space: nowrap`) and its `scrollWidth` within the tile's content box, including the -$1,020.00 amount in the fixed-bills sample.
37. THE Interface SHALL keep every chart axis `<text>` label inside the chart SVG's box at every width in the width list, so the last day label ("D30") is not clipped at 320 or 360 pixels. The last day label SHALL use `text-anchor="end"` (or otherwise be kept inside the plot) so its bounding box stays within the SVG viewBox and rendered box.
38. WHEN a field is flagged invalid and has focus THE Interface SHALL keep the gold focus ring as well as the red invalid outline, using two visible cues (for example a gold outline plus a red box-shadow) so focus is never lost on an invalid field. THE Interface SHALL replace the generic "Check the red box" field description and summary line with the real error for that field (for example "Amount needs at most 2 decimals, like 12.34"), announced through `aria-describedby`.
39. THE Interface SHALL open the HOW KIRO WAS USED evidence dialog scrolled to its top (its `scrollTop` is 0 after opening at 1024x768 and 390x844) and SHALL move focus to the dialog heading, so it never opens scrolled past the heading.
40. THE Interface SHALL order the DOM so the Timeline section comes before the register section, so keyboard tab order follows reading order (header, Timeline, then register) at 1259 pixels wide and below; the first focusable control inside the Timeline section SHALL come before the first register input in tab order at 1024 and 390 pixels. The visual two-column layout SHALL be preserved with CSS grid order or areas.
41. THE Interface SHALL place the ignored-link notice (for invalid deep-link values) near the top of the first screen, SHALL give the RETRY warning `role="alert"`, SHALL stamp the footer `judges.html` link with `?v=<BUILD>`, and SHALL use field borders with a contrast ratio of at least 3:1 against the panel background.
42. THE Interface SHALL offer an optional "Month starts on" date input (default empty, type `date`). WHEN it is set to a calendar date THE Interface SHALL show the calendar date beside each day number in the daily balance table, in the SHORTFALL/worst-point message and in the REPLAY LOW caption, in the form "day 9 (Dec 12)", computed in local time with no time-zone drift (day 1 is the start date itself). WHEN it is empty every day reads as "day N" exactly as before, so every existing number and caption is unchanged. The day-to-label mapping SHALL come from a pure function `dayLabel(day, startIso)` in `docs/rules.js`, unit tested without a browser, including month boundaries and a leap day (Feb 29 2028). The start date SHALL be carried in the deep link as `start=YYYY-MM-DD` (see 10.14); money math is never affected by the calendar date.
43. THE generated judges page (`docs/judges.html`, built by `scripts/make_judges_page.py`) SHALL make every scrollable table wrapper (`div.tw`) a focusable region, so a keyboard user can reach and scroll it and axe-core reports no serious "scrollable region must have keyboard access" violation: each `div.tw` SHALL carry `tabindex="0"`, `role="region"`, an accessible name (`aria-label`) taken from the nearest preceding heading, or "Table N" when there is none, and a visible focus ring (a `:focus-visible` outline, not colour alone). A `div.tw` with no `tabindex` or no accessible name SHALL fail `tests/test_judges_page.py`.
44. THE generated judges page SHALL contain no empty table header cell: `scripts/make_judges_page.py` SHALL give every empty `<th>` real text, or turn a header row whose cells are all empty into a plain body row, so axe-core reports no "table header must have text" violation. Any empty `<th>` in `docs/judges.html` SHALL fail `tests/test_judges_page.py`.
45. THE generated judges page SHALL stamp every local asset and font it loads with the shared build stamp `?v=16` (every local `src`, `href` and CSS `url()` that points inside `docs/`, including the favicon, the two web fonts, the storyboard images and the PLAY link), and SHALL pin every GitHub repository link to the submission tag held in a single `TAG` constant in `scripts/make_judges_page.py`, set to `kiroween-submission-2026-12-04-b16`. A local reference without `?v=16`, or a `github.com/.../payday-replay/(blob|tree)/<ref>/` link whose `<ref>` is not the b16 tag, SHALL fail `tests/test_judges_page.py`. (`docs/judges.html` stays out of scope for the `docs/app.js` `BUILD` stamp test in 6.32; this rule covers it instead.)
46. THE judges page SHALL pass an axe-core WCAG 2 A/AA scan with zero violations at a phone viewport (390x844) and a laptop viewport (1366x768); the saved result lines SHALL be kept under `evidence/`.
47. THE screenshot tool (`scripts/make_screenshots.py`) SHALL, before capturing `3-replay.png` and `4-no-safe-replay.png`, bring the REPLAY result into the captured area (scroll `#result` into view or capture a clip that contains it), SHALL assert that both the verdict (`#verdict`) and the REPLAY LOW tile (`#s-replay`) lie inside the captured area, and SHALL exit non-zero when either is outside it. The refreshed PNGs SHALL replace the existing files without adding new large files.
48. THE controls row SHALL keep REWIND and REPLAY side by side on one row and COPY SHARE LINK on its own row below them, inside the same sticky bar, at every supported width (320, 360, 375, 390, 414, 768, 1024, 1280, 1366, 1440, 1536 and 1920 px) and at 200% zoom. At each of those widths `#btn-rewind` and `#btn-replay` SHALL have `white-space: nowrap`, SHALL satisfy `scrollWidth <= clientWidth`, SHALL NOT overlap each other, and every image and text box inside each of them SHALL lie inside that button's border box; `#btn-share` SHALL start at or below the bottom edge of `#btn-replay`; and the sticky bar SHALL be no taller than 140 px.
49. THE repository SHALL hold a fast layout check, `scripts/layout_check.py`, that serves `docs/` from a local port, opens `index.html` in headless Chromium, waits for `document.fonts.ready`, measures criterion 48 at each listed width without starting Python, prints one line per width, and exits non-zero on any failure. THE browser smoke test SHALL make the same assertions after PRESS START at 320, 375, 390, 1024, 1366 and 1440 px.
50. WHEN a REPLAY result is shown (the REPLAY button, a stress tile, or a `replay=1` deep link) THE Interface SHALL leave the whole verdict headline (`#verdict`) inside the viewport. WHEN the result box is taller than the viewport height minus 24 px THE Interface SHALL scroll the verdict headline to the top of the viewport with a 12 px margin instead of centring the box; otherwise it SHALL centre the box as it does today. This SHALL hold at 320x568, 320x640, 360x640, 375x553, 390x664, 390x844, 1024x768 and 1366x768, for REPLAY CLEAR and for NO SAFE REPLAY.
51. THE generated judges page SHALL give every table region a unique accessible name. WHEN more than one table follows the same heading THE generator SHALL keep the heading text for the first region and append the table's position to each later one (for example "Resurrection, table 2"), so an axe-core scan with every rule enabled reports no `landmark-unique` violation at 390x844 and 1366x768.
52. THE Kiro write-up (`KIRO.md`) SHALL agree with the repository: its Custom agents section SHALL name every agent file under `.kiro/agents`, and every count of automatic hook runs it states SHALL add up, SHALL agree with the same figure on the judges page and in the app's evidence dialog, and SHALL NOT exceed the matching entries in `evidence/hook-runs.log`. `tests/test_kiro_docs.py` SHALL fail otherwise.
53. THE Interface SHALL NOT place in any button label a character outside the glyph set the bundled Press Start 2P font (`docs/fonts/PressStart2P-Regular.ttf`) can draw, so no button shows a browser fallback box or a stray dot before its text. This covers every `<button>` label in `docs/index.html` and every button label built in `docs/*.js` (including the EXTRA LIFE and HAUNT ALL buttons in `docs/extra-life.js`). Any decorative icon on a button SHALL be an original inline pixel-grid SVG, `aria-hidden="true"`, sized to the button text, using only palette or shade colours from `.kiro/steering/visual-design.md`, so it draws identically on every machine; a button MAY instead carry no icon. A button label character that the font's cmap does not map SHALL fail `tests/test_glyphs.py`.
54. THE Interface SHALL keep the first-use three-steps card's GOT IT button (`#steps-x`) fully usable above the sticky controls bar (`.play .controls`) on a phone: at viewport sizes 320x640, 360x740, 390x844 and 1366x768 the GOT IT button SHALL either sit entirely above the sticky bar without scrolling, or SHALL never be left under the bar when scrolled into view, and tabbing focus to it SHALL bring it fully above the bar (its bottom edge above the bar's top edge). The fix SHALL not redesign the bar or the card and SHALL not change any result, verdict, proof sentence or sample number. `scripts/smoke_session20.py` SHALL check it at those four viewports.

## Requirement 7: Bill import (built outside Kiro)

Added late on Dec 3 2026 after the Kiro free plan ran out. No Kiro session wrote or reviewed this requirement or its code. It sits in this spec so the whole project is described in one place.

**User story.** As a person with a bank export, I want my recurring bills read from it so I do not retype my month.

### Acceptance Criteria

1. THE Interface SHALL offer an IMPORT BILLS button, reachable by keyboard and labelled for screen readers, that accepts CSV, PDF, JPG, PNG and WEBP files.
2. THE Interface SHALL read the file entirely in the browser, SHALL NOT send its contents anywhere, and SHALL say so with the words "Your file stays in your browser."
3. THE Importer SHALL read the date, description and amount of each row from a CSV, using the header names when there are any and guessing from the data when there are not, and SHALL give each column at most one job.
4. THE Importer SHALL read an amount marked CR or DR as marked and never reverse it, SHALL let the user say whether money out is written as a minus number or a plain number, SHALL otherwise try both readings and keep the one that finds real bills (a suggestion that the screen states and the user can change), SHALL treat payroll, deposits, refunds, card payment credits and incoming transfers as money in, and SHALL read text lines from a PDF or picture with the same rules, including lines with no minus sign.
5. THE Importer SHALL suggest a bill WHEN a payee is charged in at least two different months about a month apart, or in one month when its description names a bill (rent, hydro, phone, internet, insurance, loan, card and similar), and SHALL mark it with one of three confidence levels.
6. THE Importer SHALL give each suggested bill the due day and an amount that was actually charged in the file, never an average that was not.
7. THE Importer SHALL number the months of lines that have no year in file order, so that a file running November, December, January counts three months.
8. THE Interface SHALL show the suggestions in a review table with a tick box and editable name, amount and day, SHALL leave low confidence rows unticked, and SHALL merge only ticked rows as fixed expenses WHEN the user presses ADD TO SCENARIO.
9. THE Importer SHALL send the merged month through the same validation as a save file, SHALL skip a bill already in the register (same name, amount and due day, and an expense), SHALL move a day past the end of the month to the last day, and SHALL leave the register unchanged on any error.
10. THE Interface SHALL give a clear message and change nothing WHEN the file is empty, too large, of an unsupported type, unreadable or contains no bills.
11. THE Interface SHALL offer TRY A SAMPLE STATEMENT, a made up statement paired with a made up month, so a visitor can try the import with one click.
12. THE Importer SHALL NOT guess when slash dates could be read month first or day first and the two readings find different bills. It SHALL say what each reading would find, show no bills, and wait for the user to choose month/day/year or day/month/year.
13. THE Importer SHALL NOT merge two different bills. WHEN one payee name has several charges in the same month it SHALL split them by unit or account number if that separates them cleanly, and otherwise report the payee once marked CHECK with the number of charges. No two suggested rows SHALL share a name.
14. THE Importer SHALL mark a monthly transfer without a bill word as CHECK, never as high confidence.
15. THE Interface SHALL call the suggested day an estimate (the day the payment usually went out, not a due date) and label the top confidence level HIGH CONFIDENCE.
16. THE Interface SHALL ignore the result of a file read that was overtaken by a newer read, and SHALL disable the import controls while a file is being read.
17. THE Interface SHALL ask before it replaces a month the user has changed or played (edited it, changed the Ghost Mode delay or pressed REPLAY), whether the replacement is the SAMPLE, the STARTER MONTH, a loaded save or the sample statement's own month, and SHALL NOT ask when nothing has changed or the month was just saved.
18. THE Importer SHALL read a comma before one or two final digits as the decimal point (-950,00 is $950.00, 1.234,56 is $1,234.56) and a comma before three digits as a thousands separator. (Made outside Kiro.)
19. THE Importer SHALL use one amount grammar for CSV cells, statement text, picture text and a single invoice, SHALL read a comma amount in statement and picture text (-950,00) the same way as in a CSV, and SHALL refuse a malformed amount (12,3456, 1,23,456, 1.234,5678, 1,2345.00) instead of guessing, counting it in a visible note that says how many lines were skipped. (Made outside Kiro.)
20. THE Importer SHALL treat two bills with the same name and amount on different due days as two bills, and SHALL skip and name a bill that matches an existing expense on name, amount and due day. A $1,500 start with two $950 rents on different days ends at -$400.00. (Made outside Kiro.)
21. THE Interface SHALL refuse a PDF of more than 30 pages with a message that gives its page count, and SHALL never read only part of a file without saying so. (Made outside Kiro.)
22. THE Importer SHALL treat two payee names that differ only by common photo reading mix-ups (0 and O, 1, l and I, 5 and S, 8 and B, a dropped space) as one payee only WHEN the two never post in the same month. (Made outside Kiro.)
23. THE Importer SHALL accept a Quicken Interchange Format (`.qif`) export. IT SHALL parse `!Type:Bank` records in `docs/bills.js` (the D date, T amount, P payee, and `^` record terminator), reading both `M/D'YY` and `M/D/YYYY` dates and amounts with thousands commas, and SHALL turn each record into the same row shape the CSV path hands to the Python importer: a date, a payee description and the amount as written (money out negative, a positive T treated as income). The rows SHALL go through the existing Python validation (`bills.extract`) and the same review table and merge as the CSV path, so no amount is converted to cents in JavaScript. A `qifToRows(text)` helper in `docs/bills.js` SHALL be unit tested in `tests/test_rules_js.py`, and a property-style test SHALL confirm that random valid records round trip to the same cents through the Python amount parser (`tests/test_bills.py`). `.qif` SHALL be added to the IMPORT BILLS file accept list, the import dialog SHALL say QIF files from old money programs work too and are read in the browser, and no unparsed format (there is no OFX support) SHALL be claimed.
24. THE QIF reader SHALL ignore spaces inside the date field and SHALL read a one-digit year after an apostrophe as 2000 plus that digit, so the dates Quicken writes with padding (`D6/ 1/94`, `D12/ 5'03`, `D3/ 1' 8`, `D1/ 1' 0`) are read as 1994-06-01, 2003-12-05, 2008-03-01 and 2000-01-01. Two-digit and four-digit years SHALL keep their current meaning.
25. WHEN a QIF file has records that produce no row (no readable date, no amount, or no payee or memo) THE Importer SHALL count them and add one sentence to the status line once the bills are found: "Read N QIF records, skipped M that had no readable date, amount or payee.", where N is every record in the file and M is the number skipped. WHEN nothing is skipped THE status line SHALL stay as it is today. THE counts SHALL come from a pure exported function `qifScan(text)` in `docs/bills.js` that returns `{ rows, skipped }`; `qifToRows(text)` SHALL keep returning the rows.

## Requirement 8: Payday stress test

**User Story:** As a user, I want to see at a glance how late my paycheck can be before my month breaks, so that I know how much slack I have.

### Acceptance Criteria

1. THE Engine SHALL evaluate ghost delays 0, 1, 2, 3, 4 and 5 in a single call and SHALL report one row per delay.
2. WHEN it reports a delay's row THE Engine SHALL include: the delay in days; safe (true WHEN an authorized schedule keeps every timeline at or above the buffer); the number of authorized changes the replay chose; the worst achievable balance in cents; and the labels of the moves the replay chose.
3. THE Engine SHALL report max_survivable_delay as the largest d such that every delay from 0 through d is safe, and SHALL report null WHEN delay 0 is not safe.
4. WHEN the delay is 0 THE Engine SHALL evaluate only the on time timeline; WHEN the delay is greater than 0 it SHALL also evaluate the ghost timeline shifted by that delay.
5. THE Engine SHALL never move an income marked not delayable, in any delay row.
6. WHEN a delayed deposit lands past the last day THE Engine SHALL leave it out exactly as Ghost Mode already does, and THE row for that delay SHALL list the deposits left out.
7. THE stress test SHALL never change the user's scenario; it reads the scenario and returns a new result.

## Requirement 9: Minimum cash buffer

**User Story:** As a user, I want to keep a small cushion instead of landing exactly on zero, so that a surprise does not push me negative.

### Acceptance Criteria

1. THE Scenario SHALL accept min_buffer in dollars, parsed with the same strict amount grammar as start_balance, between 0 and 1000.00, defaulting to 0 so that every current result stays identical.
2. A timeline SHALL be safe WHEN its lowest balance is at or above the buffer.
3. WHEN the buffer is 0 every existing test and reported number SHALL be unchanged.
4. WHEN there is no safe replay THE API SHALL include a shortfall explanation for the closest option, giving: the lowest achievable balance; the first day the closest option's balance falls below the buffer on any timeline on screen; the number of days below the buffer on its worst timeline; and the additional cash needed at the start of the month to meet the buffer under the modeled assumptions (the buffer minus the lowest achievable balance, in cents).
5. THE shortfall explanation SHALL be informational only and SHALL NOT recommend loans, credit, overdraft or any borrowing product.
6. THE API SHALL include the shortfall explanation on every NO SAFE REPLAY result, including the default buffer of 0 (the bar is then "at or above zero"), with every other key and value unchanged at buffer 0. WHEN nothing is below the cushion the shortfall branch cannot run, so the first day below the cushion SHALL be asserted, never defaulted to day 1.
7. WHEN the safety cushion is above $0 THE Interface SHALL draw a dashed horizontal line on the chart at the cushion, labelled "CUSHION $N" with the amount in use, in addition to the ZERO line. WHEN the cushion is $0 the cushion line SHALL be absent.
8. THE Interface SHALL colour the REPLAY LOW score and the replay line by the cushion: WHEN the replay low is below the cushion it SHALL use the warning colour, not the success colour, even when the replay low is at or above zero (at a $100 cushion with Ghost +2 the verdict is NO SAFE REPLAY while REPLAY LOW $65.00 is shown in the warning colour). Text contrast SHALL stay at or above WCAG AA.
9. BEFORE REPLAY, WHEN a cushion above $0 is set THE Interface SHALL compare each on-screen timeline's lowest balance (`worst_before` and the ghost worst) with the cushion: WHEN the lowest is below the cushion it SHALL show the under-cushion wording (naming the shortfall against the cushion) and the warning colour, not the success "LOOKING SAFE" verdict and green, even when the lowest is at or above zero. The wording SHALL come from a pure function in `docs/rules.js`, unit tested without a browser.
10. WHEN there is no safe replay and the under-cushion caption names the timeline that holds the lowest achievable balance, the caption SHALL name the timeline that actually holds that low (either "on time" or "the late-paycheck timeline, N days late") with the lowest balance and its day taken from that timeline, never calling a late-paycheck low "on time". The wording SHALL come from `replayBalanceNote` in `docs/rules.js`, unit tested without a browser.

## Requirement 10: Deep links

**User Story:** As a judge, I want a link that drops me straight into a state, so that I see the point of the app without clicking through the interface first.

### Acceptance Criteria

1. THE Interface SHALL read URL query parameters on load and SHALL parse them in one pure function, `parseDeepLink(search)` in `docs/rules.js`, that takes the query string and returns `{sample, delay, buffer, replay, evidence, ignored: [...]}` so it can be unit tested without a browser.
2. THE `sample` parameter SHALL accept `demo` or one of the scenario ids in `docs/scenarios.json` (student, hourly-worker, freelancer, multiple-paychecks, bills-exceed-funds, deposit-outside-window). WHEN any recognised deep-link parameter is present and `sample` is absent THE Interface SHALL default the sample to `demo`.
3. THE `delay` parameter SHALL accept an integer 0 to 5 and set Ghost Mode to that delay.
4. THE `buffer` parameter SHALL accept only 0, 25, 50 or 100 (the values in the select) and set the safety cushion to that value.
5. THE `replay` parameter SHALL accept `1` and press REPLAY once the month is analysed.
6. THE `evidence` parameter SHALL accept `1` and open the HOW KIRO WAS USED dialog.
7. WHEN at least one recognised deep-link parameter is present THE Interface SHALL advance the boot screen on its own once Python is ready, with no click, and SHALL keep sound off until the person presses a key or clicks (browsers block audio before a gesture).
8. THE Interface SHALL ignore unknown parameters (including `v=14`). WHEN a known parameter has an invalid value (delay=9, buffer=33, sample=nope, replay=yes) THE Interface SHALL ignore that value, list it in `ignored`, and show one short notice in the result area naming the ignored parameter, for example "Link setting delay=9 was ignored. Delay must be 0 to 5."
9. WHEN a parameter is repeated THE parser SHALL use the first occurrence.
10. The examples `?delay=3&replay=1` (demo month, Ghost +3, NO SAFE REPLAY explanation on screen), `?delay=2&replay=1` (REPLAY CLEAR), `?delay=2&buffer=100&replay=1` (NO SAFE REPLAY with the cushion explanation), `?sample=bills-exceed-funds` and `?evidence=1` SHALL all work.
11. WHEN the boot screen auto-advances for a deep link THE Interface SHALL leave `state.startedByKeyboard` false, so the "Skip to Ghost Mode and Replay" link stays hidden and does not overlap the title (see 6.33).
12. WHILE a deep link is active and the user has not edited the loaded month THE Interface SHALL NOT write the browser save slot, so a shared link never overwrites a kept saved month; it SHALL save only after a real user edit or action when no saved month exists (see 10.15 for the case where one does), and SHALL show the notice when a save slot exists (see 6.35).
13. THE Interface SHALL offer a "COPY SHARE LINK" button near REPLAY that builds a deep link for the current state with a pure function `buildDeepLink(state)` in `docs/rules.js` and copies it. The built link SHALL point at `https://alenza.dev/payday-replay/` and SHALL carry only the parameters `parseDeepLink` accepts (`sample`, `delay`, `buffer`, `replay`, `start`); it SHALL round-trip through `parseDeepLink` so `buildDeepLink` followed by `parseDeepLink` returns the same settings. The button SHALL copy with `navigator.clipboard` and fall back to a selectable read-only text field when the clipboard is unavailable, then announce "Link copied" in a polite live region. WHEN the month on screen is a hand-edited month (not one of the sample ids) THE Interface SHALL still copy the settings but SHALL say "Share links cover the sample months and settings, not your own rows." `buildDeepLink(state)` SHALL be unit tested in `tests/test_rules_js.py` for round trips through `parseDeepLink`.
14. THE `start` parameter SHALL accept a calendar date `YYYY-MM-DD` and set the "Month starts on" input (see 6.42); `parseDeepLink` SHALL validate it (a real date, the ISO form), return it as `start`, and name an invalid value in `ignored` in the existing notice. An invalid `start` (for example `2026-13-40` or `not-a-date`) SHALL be ignored, listed in `ignored`, and SHALL NOT set the input.
15. WHEN a deep link opens and the browser save slot already holds a valid saved month THE Interface SHALL hold that slot for the whole visit: no later action on the linked month (Ghost Mode, cushion, REPLAY, a stress tile, an edit, SAMPLE, STARTER MONTH, LOAD SAVE or IMPORT BILLS) SHALL write or remove the slot. THE save-slot checkbox SHALL show unticked and the notice SHALL read "Opened a shared link. Your saved month is still kept. Tick the box to replace it with this month." This replaces the "save only after a real user edit or action" clause of criterion 12 whenever a saved month exists.
16. WHILE the slot is held, WHEN the person ticks the save-slot checkbox THE Interface SHALL ask before replacing ("Replace your saved month with the month on screen?") in the existing confirm dialog, and SHALL ask even when the month on screen is unedited. IF the person keeps the saved month THEN THE Interface SHALL untick the box and leave the stored slot byte for byte unchanged. IF the person replaces it THEN THE Interface SHALL write the month on screen to the slot, end the hold, and from then on behave as it does with no deep link. THE decision whether a write is allowed SHALL be a pure function `slotWriteAllowed({ checked, deepActive, held })` in `docs/rules.js`.
17. THE share link SHALL name the sample on screen whenever that month's rows (starting balance, number of days and every entry) are unchanged from the sample as loaded, whatever the Ghost Mode delay, cushion, start date or REPLAY state. THE sentence "Share links cover the sample months and settings, not your own rows." SHALL appear only WHEN the rows differ from the loaded sample or the month is not a sample. THE comparison SHALL use a pure function `rowsKey(scenario)` in `docs/rules.js` that ignores `ghost_delay_days`, `min_buffer` and `name`.

