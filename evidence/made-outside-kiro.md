# Work made outside Kiro

Everything here was made outside Kiro, after Kiro's free plan hit its monthly limit in session 6 or before Kiro CLI was set up. It is kept apart from [`KIRO.md`](../KIRO.md) so that file only describes what Kiro did. Each item is also dated by commit in [`tasks.md`](../.kiro/specs/payday-replay/tasks.md). Times are Toronto time.

### Fixes made outside Kiro after the release checks (Dec 3, 7:36 PM)

After the Dec 3 release checks these small fixes were made outside Kiro (no Kiro session; the free plan is exhausted): added Playwright, NumPy and axe-core to `THIRD_PARTY_NOTICES.md`, deleted the unused `docs/assets/player.svg` and its sprite grid in `scripts/make_assets.py`, and added the hand-work caveat to `JUDGES.md`.

### Fixes made outside Kiro after the outside re-grade (Dec 3, commit 8c6c472 at 9:45 PM)

No Kiro session was run (the free plan is exhausted and we spend no money). These changes were made outside Kiro, and no outside patch was applied:

* Score cards no longer overflow the Timeline panel at 1280, 1366 and 1440 px (two by two below 1560 px wide), and the smoke test now checks 1280, 1366, 1440 and 1600 px after Replay and after NO SAFE REPLAY.
* Changing a row's Type from the keyboard keeps focus on that Type menu (an operator precedence bug in `saveFocus`).
* "1 authorized change lifts" for a single move.
* A flexible row with no alternative day now says why the timeline is paused instead of showing a blank chart.
* NEW opens a starter month that is not in the red.
* A skip link, first in the tab order, jumps to Ghost Mode and Replay. The keyboard check now takes 3 Tab presses from it to the +2 button.
* The assumptions note is 20 px at every width.
* The ranking oracle in `tests/test_properties.py` now builds its own list of schedules instead of importing the optimizer's.
* `og:image` added (`docs/assets/og.png`, the thumbnail art).
* Requirement 6.12 now says 390 px, the width the browser test checks; the duplicate requirement 1.6 was removed and the Type sign rule is now 1.6.
* The save hook counts per session and the task completion hook wording above were corrected against `evidence/hook-runs.log`.

### Fixes made outside Kiro after the second outside re-grade (Dec 3, commit a8c7601 at 9:57 PM)

Again no Kiro session and no outside patch:

* **Save import.** The browser used to unwrap a file with `raw.scenario ?? raw`, while the Python check used the `format` field. A valid top-level scenario with a stray nested `scenario` object passed Python and then loaded the nested, unchecked object. Now `load_save` returns the validated scenario rebuilt from parsed values only, and the browser loads exactly that object, for uploads and for the browser save slot. The save version must be the whole number 1: `true`, `1.0`, lists, objects and a missing version are rejected.
* New pytest cases cover the nested scenario, stray keys, ten malformed versions and failed imports returning no scenario. The browser test uploads a nested file, four bad versions and a nested save slot, and checks the register stays as it was.
* The NEW button is now labelled STARTER MONTH, since it opens a starter month and not an empty one.
* README gets a short section on the historical register, using only two sources I read: a Computer History Museum oral history and a Quicken timeline.
* Crew: the manifest no longer says "no data sent anywhere". It says the calculation runs locally and what you type in chat still goes to the model that runs the agent. The Crew engine files were re-synced.

### Made outside Kiro: IMPORT BILLS (Dec 3, commit d9b8126 at 10:16 PM)

No Kiro session (free plan exhausted, no money spent); made outside Kiro, as a second change six minutes after the sound fix (1,042 lines in that commit). The IMPORT BILLS button opens a dialog that reads a CSV, a statement PDF or a picture in the browser (nothing is uploaded, and the dialog says so). PDF text comes from pdf.js and picture text from tesseract.js, each pinned and loaded only when that kind of file is chosen, both listed in `THIRD_PARTY_NOTICES.md`. All the parsing and recurring bill detection is in Python (`docs/py/bills.py`), so it can be tested: header guessing, date and amount formats, payee cleaning, monthly gap and amount checks, bill keywords, confidence levels. The review table has tick boxes and editable name, amount and due day. Guesses are marked CHECK and start unticked. ADD TO SCENARIO calls `api.add_bills`, which merges the rows as fixed expenses and sends the result through `load_save`, the same validation as an imported save. New tests: 42 in `tests/test_bills.py` (made up fixtures in `tests/fixtures`), and the smoke test imports the CSV, PDF and picture fixtures, checks the merge, refuses an empty file, a zip and a bad amount, and runs an accessibility scan with the dialog open. Not tested: statements from real banks, other languages, and pictures that are blurry or small.

### Made outside Kiro: sound (Dec 3, commit c63cbd3 at 10:09 PM)

No Kiro session (free plan exhausted, no money spent); made outside Kiro. John heard no sound. The cause: Web Audio code did exist, but sound started muted by design (a requirement said "start muted") behind a SOUND OFF button nobody pressed, and the audio context was only created lazily inside the first tone, never resumed. Now `docs/audio.js` synthesizes everything with Web Audio (no audio files): blips on buttons, a falling ghost tone when the balance newly goes negative, a rising jingle on REPLAY CLEAR, a low buzz on NO SAFE REPLAY or a rejected file, save and load tones and a quiet looping tune after PRESS START. The audio context is created and resumed on the first click or key press. A SOUND ON/OFF button (`aria-pressed`, keyboard accessible) is on by default, remembers the choice in localStorage and, when Web Audio is missing, shows NO AUDIO and disables itself. Reduced motion only affects visuals. The smoke test checks the toggle, the default, the first click unlock, silence while off, the remembered choice and the no Web Audio case.

### Made outside Kiro after the third outside re-grade (Dec 3, late evening)

No Kiro session, no outside patch, no money spent. Done after a review at commit d9b8126:

* **Authorship wording.** This file, the README, the judges page and the Devpost copy no longer say "by hand". They say "made outside Kiro", give the commit times and give Kiro's share counted from git (828 of 3,246 code lines, 401 of 1,095 test lines, as of d9b8126; recount with `scripts/kiro_share.py`). The IMPORT BILLS time above was corrected to the commit time, 10:16 PM.
* **Placeholders and numbers.** The video placeholder is gone from the judges page and README; they say the demo video is not public yet. Test counts are the current passing count.
* **Skip link.** After PRESS START by mouse or touch, focus goes to the title and the skip link stays hidden. Keyboard starts still land on it.
* **Importer on real export shapes.** A "Transaction Date" header no longer doubles as the description. A majority sign rule reads card exports that list charges as positive. Payroll, deposits, refunds and "Received Thank You" payments are never bills. Statement text with no minus signs finds charges. Lines with no year are numbered in file order so Nov, Dec, Jan counts as three months. Suggested amounts are the lower middle of the amounts actually charged, not an average. A Hypothesis property test (a planted monthly bill must come back) was written before the fix and failed first; the output is in `evidence/bill-importer-property-test-first-run.txt`.
* **TRY A SAMPLE STATEMENT** in the import dialog, with a made up month. Adding it loads that month plus four bills: low of -$564.02 with the paycheck two days late, Replay lifts it to $40.98 with 7 moves after 256 permitted schedules (2 feasible), and +3 is a dead end.
* **Phone layout.** Under 700 px the Timeline comes before the register, and score cards are two across. REPLAY is about 970 px down at 390 by 844, instead of about 2,685 px.
* **A day is defined** in the interface (a day of your month, day 1 to Days). Row polish: day inputs line up, the Move to heading stays on one line, phone captions are 11 px.
* **Spec.** IMPORT BILLS is requirement 7, design property 8, and tasks 33 to 36, all labelled as made outside Kiro. `tech.md` now says a few small ES modules.
* **Crew.** A 512 by 512 opaque icon, a store screenshot (a picture of the command line tool's output, labelled as such) and local install notes. No install was run at that time (see the last section for the later install check).

### Made outside Kiro after the fourth outside review (Dec 4, shortly after midnight Toronto time)

No Kiro session, no outside patch, no money spent (the Kiro free plan is still used up). Done after a review at commit a9fe150, as tasks 37 to 39 in [`tasks.md`](../.kiro/specs/payday-replay/tasks.md), requirement 7.4 and 7.12 to 7.17, and design properties 9 to 11. The code is in commit 4222cf2 and the documents in the commit after it.

* **Importer accuracy.** Four defects, each with tests that failed against the old importer first ([`evidence/bill-importer-defects-first-run.txt`](bill-importer-defects-first-run.txt): 14 of the new example tests and 3 of 4 properties failed before the fix).
  * Credit heavy statements. The importer now scores both readings of the sign (negative means money out, or positive means money out) by how bill like the result is, and an Amounts menu lets you choose. A statement with more credits than charges no longer hides its real bills.
  * Incoming transfers. A transfer from savings or an incoming transfer is never high confidence. A transfer without a bill word in its description is capped at low confidence and left unticked.
  * Ambiguous dates. Slash dates that fit both day first and month first (03/04/2026) stop the import and ask. The Dates menu sets day first or month first, and a date like 25/03 settles it without asking.
  * Merged bills. Two different charges to one payee in a month (Unit 1 and Unit 2) stay two bills when their descriptions differ. When they cannot be told apart, the pair is one row marked low confidence with "2 charges in one month" instead of a silent merge. Names are made unique.
* **First use and phone.** A three step hint above the register (remembered after GOT IT), a sticky REPLAY and REWIND bar on phones so REPLAY is inside the first 844 px, a confirm dialog before NEW, SAMPLE, LOAD SAVE or the sample statement replace a month you changed (KEEP MY MONTH is the default), and chart labels sized in screen pixels so they stay at least 12 px on a phone.
* **Kiro evidence.** The table in [JUDGES.md](../JUDGES.md) and in the app (footer, HOW KIRO WAS USED), the share recounted from git (above), `docs/kiro-share.json` and a test that keeps the documents honest, and stale counts fixed (39 tasks, eleven properties, 176 tests).
* **Resurrection.** The README and the judges page now compare the floppy era register with Payday Replay directly.
* **Crew.** The Cmd+K prompt now tells the agent to load the skill, confirm the authorized alternative days, run the tool and report only what it returns. I installed the standalone Crew command line (0.14.1) in a throwaway home folder with no sign in and no credits. `app install` worked, the app enabled after I trusted it in that configuration, and a local gateway served the manifest. The coach agent did not register in that first try (the gateway refuses to write agent specs from a checkout under /tmp); the sixth review section below records the retry that worked. No chat was opened.
* **Not done.** No public video (the demo stays unlisted until John chooses), and no independent user testing: I did not make up results, and `evidence/` has no user test file for that reason.
* **Cache.** Assets were at `?v=8` after this review.

### Made outside Kiro after the fifth outside review (Dec 4, about 1 AM Toronto time)

No Kiro session, no outside patch, no money spent, no attempt to get Kiro credits back (the free plan is still used up). Done after a review at commit 1fcff67 as tasks 40 to 42 in [`tasks.md`](../.kiro/specs/payday-replay/tasks.md), requirements 6.13 to 6.16 and 7.18, and design property 12. The code is in commit 3d209b5 and the documents in the commit after it.

* **Running balance column.** The copy said the register keeps a running balance, but it only showed Day, Description, Amount, Type and Move to. `engine.row_balances` now computes the balance after each entry posts (on time, by day, bills before deposits), `api.analyze` returns it, and the register shows it read only, red below zero. Property 12 checks on 250 generated months that the lowest running balance (or the starting balance) equals the reported on time low and the last row equals the ending balance.
* **Phone first screen.** At 390 by 844 the header was about 300 px tall and the verdict landed at y 1,093 after REPLAY. The header is now 150 px (seven buttons in a three column grid, tagline hidden on phones) and REPLAY scrolls the verdict into view. The desktop register was resized so six columns fit at 1280 px and wider.
* **Decimal commas.** A statement with `-950,00` was read as $95,000.00 at high confidence because `parse_amount` stripped every comma. A comma before one or two final digits is now the decimal point, and a comma before three digits is still a thousands separator. The tests failed first ([`evidence/decimal-comma-first-run.txt`](decimal-comma-first-run.txt)).
* **KEEP MY MONTH after playing.** The judge guide promised a question before replacing the sample after you had played with it, but only edits triggered it. Pressing REPLAY or changing the Ghost Mode delay now counts too, so NEW, SAMPLE, LOAD SAVE and the sample statement ask first.
* **Sizes.** The steering file says body text is at least 20 px, but dialog hints were 19 px and chart labels 16 to 18 px. Hints, the evidence table and the chart labels are now 20 px. Button captions and sprite fonts are not body text.
* **1986 VIEW.** A toggle above the register draws the same rows as green text on black. It changes only how it looks. The browser test checks the rows and balances are identical and axe passes in that state.
* **Crew.** `replay.py` now prints the verdict, the message and the schedules checked, and when the verdict is NO SAFE REPLAY it labels the move "Closest option (still short)" so a dead end is never shown as a fix. `SKILL.md` points at the bundled `skills/payday-replay/sample.json` and tells the agent to lead with the verdict, and the coach agent prompt says the same. The engine files were re-synced, the store screenshot was redrawn from the new output and the Crew repo has 50 tests.
* **Contradictions.** The Crew paragraphs here and in the Devpost copy now say the same thing: it installed and a local gateway served the manifest, but no chat was opened. Design property counts say twelve. The Kiro share is recounted above.
* **Not done.** No public video (John chose not to upload it), no independent user testing (nothing made up, no `evidence/user-tests.md`), no Kiro credits, and no Student, Startup or blog entries.
* **Cache.** Assets are at `?v=9`.

### Made outside Kiro after the sixth outside review (Dec 4, about 1 AM Toronto time)

No Kiro session, no outside patch, no money spent, no attempt to get Kiro credits back. Done after a review at commit 92ff86c as tasks 43 to 46 in [`tasks.md`](../.kiro/specs/payday-replay/tasks.md), requirements 6.17, 7.19 and 7.20 and design property 13. The code is in commit 9336f55 and the documents in the commits after it.

* **Amount grammar.** The earlier decimal comma fix was half done. A statement line with `-950,00` was not detected as text, `-1.234,56` became -$1.23 at high confidence and `-12,3456` became -$123,456.00. CSV cells, statement text, picture text and single invoices now share one grammar. North American and European forms are read (`950.00`, `1,234.56`, `950,00`, `1.234,56`) and malformed ones (`12,3456`, `1,23,456`, `1.234,5678`, `1,2345.00`) are refused and counted in a visible note. The tests failed first: 11 of 101 failed against the old importer ([`evidence/amount-grammar-first-run.txt`](amount-grammar-first-run.txt)).
* **Duplicate bills.** `add_bills` skipped a bill with the same name and amount as an existing one even on a different day, so two $950 rents were merged and a $1,500 month ended at +$550.00 instead of -$400.00. A duplicate now needs the same name, amount, due day and an expense. A skipped one is named on screen and the message says how to add a second one by hand.
* **Balance column.** It showed the on time balance even after REPLAY. It is now headed Original balance with a visible note, and after REPLAY it becomes Replay balance: the proposed schedule, moved purchases on their proposed day, rows in posting order. After a NO SAFE REPLAY the note says it is the closest option and still short. The numbers come from `engine.row_balances` (now given the moves) through `api.analyze`; JavaScript adds nothing up. Property 13 checks it on 250 generated months, and the browser test pins the $65.00 clear case and the -$30.00 dead end.
* **Crew.** The earlier registration failure was the install location, not the repo: Kiro Crew will not write agent specs from a checkout under /tmp. Moved to /var/tmp, with no sign in and no credits, `kirocrew app enable` reported Agents registered: 1 and Skills registered: 1, the installed skill printed the sample numbers, and the installed engine files have the same SHA-256 as `docs/py` (output in the Crew repo's `evidence/crew-install-check-2026-12-04.txt`). The tool and the coach prompt now say the ending balance is the on time ending balance of the original schedule. No chat was opened.
* **Judges page.** The live app and the headline numbers are now at the top, with a comparison table that says forecasting itself is not new.
* **Not done.** No public video (John said not to upload it), no independent user testing (nothing made up), no Kiro credits, no Crew chat.
* **Cache.** Assets are at `?v=10`.

### Made outside Kiro after the seventh outside review (Dec 4, about 2 to 4 AM Toronto time)

No Kiro session, no outside patch, no money spent. Done after a review of tag kiroween-submission-2026-12-04 as tasks 47 to 55 in [`tasks.md`](../.kiro/specs/payday-replay/tasks.md) and requirements 1.7, 2.6, 6.18, 7.21 and 7.22. The code is in commits 26bd27e, 4baca6f and d085063, and the documents in the commits after them, tagged kiroween-submission-2026-12-04-b12.

* **CI.** [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) runs pytest, the sample check, the Kiro share recount, the importer benchmark and the browser smoke test on every push, and [`crew.yml`](../.github/workflows/crew.yml) checks the Crew repo against this engine.
* **Shortfall days.** The Replay proof line added the on time and late paycheck shortfall days together, so one calendar day could count twice. It now lists each timeline's count.
* **CAN BE LATE.** Every paycheck row has a tick box. Unticked, Ghost Mode leaves that paycheck on time. The model already had the field; the screen now shows it.
* **Long PDFs.** The reader stopped at page 30 without saying so. A PDF over 30 pages is now refused with its page count, checked with a real 31 page and 30 page PDF in the browser.
* **Daily balance table.** A text version of the chart: each day's low for every timeline on screen, from the Python timelines.
* **Scenarios.** Six synthetic months with hand worked numbers in `tests/fixtures/scenarios`. One expectation was wrong on the first try (bills bigger than the money: I expected no move, but the closest option does move Streaming because that raises the worst day from -$1,020.00 to -$1,000.00); the fixture now says so.
* **Importer benchmark.** 120 labeled synthetic statements in six layouts ([results and limits](importer-benchmark.md)). It found a real weakness: a letter misread in one month made a duplicate one-off bill. `bills.ocr_fold` now joins those, only when the two names never post in the same month. Precision on the noisy layout went from 0.776 to 0.978.
* **Privacy evidence.** [`scripts/import_checks.py`](../scripts/import_checks.py) logged every request while a CSV, PDF and picture were imported: GET requests for the reader code and its language data only, none with a body ([log](privacy-network-log.json)).
* **Crew.** The coach used a fixed `/tmp/payday_scenario.json`. It now pipes the month to the tool on standard input, or uses a private `mktemp` file it deletes. A [verification bundle](https://github.com/ALENZACODES/payday-replay-crew/tree/kiroween-submission-2026-12-04-b13/verification) checks exact outputs and engine hashes; 57 Crew tests. Chat is still untested.
* **Comparison.** The generic comparison table is replaced by one that names PocketSmith and Cash Flow Calendar and uses only what their own pages say ([comparison](competitor-comparison.md)).
* **Consistency.** README said 46 tasks and the judges page said 42; both now say 55. Judges page links are pinned to the new tag, the footer shows Build 12, and the Kiro share is recounted at d085063 (Kiro's lines are unchanged; the total grew because this round was made outside Kiro).
* **Not done.** No public video, no independent user testing, no Crew chat, no consented real bank imports. Nothing here was made up to stand in for them.
* **Contrast.** The browser test now runs axe with the daily table open after REPLAY. That found the dimmed chart legend at 4.45 to 1, just under the 4.5 to 1 rule; it is fixed.
* **Cache.** Assets are at `?v=12`.

### Build 13 (Dec 4, early morning)

No Kiro session, no outside patch, no money spent. Task 56 in [`tasks.md`](../.kiro/specs/payday-replay/tasks.md).

* **REPLAY on the first screen of a laptop.** The REPLAY and REWIND bar now sticks to the bottom of the screen at every width while the Timeline is in view, and the Timeline comes before the register up to 1,259 px. Before, REPLAY started at y 825 at 1366 by 768 and at y 1,704 at 1024 by 768. The browser test now checks 1366 by 768, 1024 by 768, 1440 by 900 and 390 by 844.
* **Stale warning.** "Enter one alternative day" stayed on screen after the day was typed. The register hint is now refreshed on every edit, and the browser test types the day and checks that it goes away.
* **The dead end recommended a worse option.** With the paycheck three days late, moving only Equipment and moving both purchases both reach -$30.00, but moving only Equipment is below zero for 3 days and moving both for 1. The closest option now breaks ties by fewest days below zero (most on any one timeline, then the total) before fewest changes. Requirement 3.5, the optimizer, the independent oracle in `test_properties.py`, a new test and the Crew expected output were changed together.
* **Phone fixes.** The ghost no longer sits on the day labels at 390 px (the chart keeps room under the lowest point), the Type menu has room for "Flexible", a fixed bill's empty MOVE TO box is hidden, and "Day 03 to Day 11" no longer wraps.
* **Wording.** With no paycheck marked CAN BE LATE the ghost legend says so instead of "paycheck 3 days late". Before REPLAY the message gives the days below zero for the on time and late timelines separately. A bad save file has its own heading. Row labels for screen readers follow the order on screen.
* **SAMPLE is a menu.** It offers the demo month and the six worked scenarios from [`tests/fixtures/scenarios`](../tests/fixtures/scenarios/), copied into `docs/scenarios.json` by [`make_scenarios.py`](../scripts/make_scenarios.py); a test fails if the two drift apart.
* **Links.** The Crew links and the two links in the app now point at tagged commits instead of `main`.

### Build 14 write-up, share recount and Crew pin (Dec 4, made outside Kiro)

Sessions 7 and 8 themselves were Kiro sessions (commits d88ac7b and 38ccd21). After those sessions, these pieces were made outside Kiro:

* A plainer NO SAFE REPLAY explanation when the cushion is $0 (it now says "below zero" instead of "your $0.00 cushion").
* The in-app HOW KIRO WAS USED dialog lists sessions 7 and 8 and says the financial hook ran by itself 40 times.
* `scripts/make_storyboard.py` and five pictures in `docs/assets/storyboard/`, taken from this build.
* `scripts/release_report.py`, the judges page generator updated for Build 14, and this file, the README, KIRO.md and the judges page updated for 290 tests and the new share count.
* The Kiro share script now counts sessions 7 and 8 and leaves `tests/fixtures/` out for every commit (0434cb2). Recounted: 1,492 of 6,059 code lines (25 percent) and 886 of 2,409 test lines (37 percent).
* This repo's Crew companion workflow now checks out payday-replay-crew at efceab8. The Crew repo, also updated outside Kiro, copied the Build 14 engine (output of every existing fixture unchanged) and pins this repo at 38ccd21.

### Build 15 release work made outside Kiro (Dec 4, about 5:40 AM)

Sessions 9 and 10 made the Build 15 fixes in Kiro. These pieces around them were made outside Kiro:

* `scripts/kiro_share.py` no longer credits the mixed session 6 commit to Kiro. It counts sessions 1, 2, 4, 5, 7, 8, 9 and 10 as Kiro and reports session 6 apart (527 code lines, 16 test lines). Recounted at 04be0c5: 1,544 of 6,671 code lines (23 percent) and 1,118 of 2,664 test lines (42 percent). A new test checks that the mixed commit is never counted as Kiro.
* The in-app HOW KIRO WAS USED dialog lists sessions 9 and 10, says the financial hook ran by itself 43 times, and its share sentence names the mixed session 6 commit.
* The judges page generator is pinned to the b15 tag, and its fonts carry the build stamp.
* The judges page, KIRO.md, the README, the evidence matrix and this file were updated for 317 tests, 89 tasks, the deep links and the new share count. The storyboard and screenshots were retaken from Build 15.

## Build 16 write-up (Dec 4, after session 13)

* `scripts/kiro_share.py` now counts sessions 11, 12 and 13 as Kiro (commits 229e1b3, f107cfd and bcbb4a6) along with sessions 1, 2, 4, 5, 7, 8, 9 and 10. Session 6 stays mixed and is not credited to Kiro (527 code lines, 16 test lines). Recounted at bcbb4a6: 2,563 of 7,690 code lines (33 percent) and 1,695 of 3,241 test lines (52 percent).
* The judges page was cut from about 3,200 words to about 2,500, hook wording and the evidence dialog were updated for 54 automatic hook runs and sessions 11 to 13, and links, the share file, KIRO.md, the README and the evidence matrix were pinned to Build 16 and the b16 tag. The storyboard was retaken from this build.

## Build 17 merges and write-up (Dec 4, after sessions 14 to 18)

* Sessions 15 to 18 ran at the same time as session 14, each in its own git worktree. I merged them into main by hand (merge commits a7edd99, 9de98ea, d880bc0 and 019ef32); git merged every file on its own, and `evidence/hook-runs.log` is merged with the union driver (`.gitattributes`, commit 2d995f9) so no hook entry is lost.
* After the merge, session 14's new KIRO.md test failed because session 18 had added a second agent. I named `payday-auditor` in the Custom agents section of KIRO.md (commit c485961).
* `scripts/kiro_share.py` now counts sessions 14 to 18 as Kiro (commits c35c091, 860efdc, 10a0ade, 84b3f5b and 006494e), and its code count now includes every stylesheet and script under `docs/` and `tools/*.py` for every commit, Kiro or not. Recounted at 019ef32: 6,062 of 11,201 code lines (54 percent) and 3,447 of 4,993 test lines (69 percent). The count at bcbb4a6 is unchanged by the wider file list.
* Every `?v=16` stamp and b16 link moved to `?v=17` and b17, the evidence dialog and KIRO.md list sessions 14 to 18 and 73 automatic financial hook runs, the README and the judges page describe the new features, the transcripts of sessions 14 to 18 were saved to `evidence/kiro-sessions/`, and the judges page, screenshots and storyboard were regenerated from Build 17.

## Build 18 merges and write-up (Dec 4, after sessions 19 and 20)

* Sessions 19 and 20 ran side by side in their own worktrees. I merged them by hand (merge commits 187c917 and 16a987e): one block of imports at the top of `docs/app.js` clashed and I kept session 19's version; session 20 had numbered its criteria 6.53 and 6.54 and its tasks 123 to 126, the same numbers session 19 used, so I renumbered session 20's to 6.55, 6.56 and 129 to 132 in the spec, the dev log, its smoke script, its test and two code comments. Session 19 ran on the ?v=16 tree, so its new import lines were moved to the current stamp.
* `scripts/kiro_share.py` now counts sessions 19 and 20 (commits 2a23200 and 03917ca). Recounted at 16a987e: 6,786 of 11,978 code lines (57 percent) and 3,825 of 5,384 test lines (71 percent).
* Every stamp moved to `?v=18` and links to the b18 tag; KIRO.md, the evidence dialog and the judges page list sessions 19 and 20 and 82 automatic financial hook runs; the README and the judges page describe the custom cushion, SAVE PLAN and 1986 DEMO; the transcripts of sessions 19 and 20 were saved; the judges page, screenshots and storyboard were regenerated from Build 18.

## Build 19 (Dec 4, made outside Kiro)

* A Kiro session (session 21) was started for three items (the register hint's warning sign, offline use and a small headline reveal). It was still setting up its browser checks when the feature freeze moved earlier, so I stopped it before it changed any file. It has no commit and is not counted.
* The register hint began with a warning sign (U+26A0) that VT323 has no glyph for, so browsers drew it from another font or as a box. I replaced it with the word NOTE: (commit 93f010c).
* CI now also runs `scripts/layout_check.py`, `smoke_extra_life.py`, `smoke_transport.py`, `smoke_files.py`, `smoke_session19.py` and `smoke_session20.py` on every push, not only `smoke_test.py` (commit 93f010c).
* The judges page gained an "Engineering proof in one table" section: each claim, the test or file that proves it, and the command to check it.
* Recounted at 93f010c: 6,786 of 12,037 code lines (56 percent) and 3,825 of 5,397 test lines (71 percent). Stamps moved to `?v=19` and links to the b19 tag; the judges page, screenshots and storyboard were regenerated from Build 19.
