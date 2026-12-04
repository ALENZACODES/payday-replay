# How Payday Replay uses Kiro

**Honest summary.** Everything in this repo that is not credited to a Kiro session below was made outside Kiro, before Kiro CLI was set up or after the free plan ran out. I do not claim it was typed by hand, and the git log shows how fast it landed. Tasks 1 to 12 (the engine, the first 40 tests and the first interface) are 1,119 lines of code and 329 lines of tests in commits at 15:01 and 15:04 on Dec 3 2026 (Toronto time), three minutes apart, after a 14:59 commit of the spec, steering and hooks. The first Kiro session commit is at 15:56. I make no claim that Kiro took part in tasks 1 to 12.

**Kiro's share, counted from git.** Recounted at commit d085063, the last commit that changed code or tests, the five Kiro session commits (sessions 1, 2, 4, 5 and 6) added 828 of 4,980 lines of code (17 percent) and 401 of 2,407 lines of tests (17 percent). These are lines added, not lines that survive, and anyone can recount with `python scripts/kiro_share.py d085063`; [`tests/test_kiro_share.py`](tests/test_kiro_share.py) fails if the numbers in `docs/kiro-share.json`, the README, the judges page or this file stop matching git. Kiro's own lines have not changed since session 6; the total grows because all later work was made outside Kiro. Everything else was made outside Kiro. What Kiro did is the spec review, the Bugfix Spec, the hooks, the steering, the Playwright MCP work, the Crew app and the code in those commits. Seven headless Kiro CLI 3.8.1 sessions ran on Dec 3, inside about three hours. Every prompt and transcript is in [`evidence/kiro-sessions/`](evidence/kiro-sessions/). Session 6 stopped when the Kiro free plan hit its monthly limit, and all later changes (sound, IMPORT BILLS, layout and importer fixes) were made outside Kiro and are listed at the end of this file and of [`tasks.md`](.kiro/specs/payday-replay/tasks.md) with their commit times.

## The moment Kiro surprised me

In session 1 Kiro told me two of my hook trigger names were wrong and rewrote them. I tested it instead of trusting it. A scratch workspace with one probe hook per candidate name showed Kiro 3.8.1 fires `PostFileSave`, `PostFileCreate` and `Stop`, and never fires Kiro's suggested `FileSave` or `AgentStop`. Reading the trigger list in the installed agent showed my own `PostTaskExecution` was wrong too: the real name is `PostTaskExec`. So Kiro was wrong about two names and right that something was off. The probe and the fix are in [`hook-trigger-check.md`](evidence/kiro-sessions/hook-trigger-check.md) and commit [bc4e4a4](https://github.com/ALENZACODES/payday-replay/commit/bc4e4a4b66bd5da552be3f30a363db7ad8105ba9). After the fix, the save hook fired on its own 18 times: 3 in session 2, 11 in session 4 and 4 in session 6, and none in session 5 because that session changed no file the hook matches ([`hook-runs.log`](evidence/hook-runs.log), entries tagged `financial-agent-save`).

## Five gaps Kiro found in my spec

Session 1 ([transcript](evidence/kiro-sessions/session-1-spec-review.md)) read the spec, steering, code and tests and found:

1. Requirement 2.3 promised to report deposits pushed past the last day, but nothing on screen showed them. Kiro added requirement 2.5 and later built it (task 13).
2. The rule for which timelines count toward "safe" was never defined. Kiro tightened requirement 3.2.
3. The code had a tie break for the closest option that the spec never stated. Kiro wrote it into requirement 3.5 and added a test.
4. Property 7 was worded more strongly than the test checks. Kiro corrected it.
5. Requirement 4.3 (no flexible deposits) had no test. Kiro added one.

## Spec driven work compared with plain prompting

The spec mattered most for the money rules. Three questions could have produced quietly wrong answers and the spec answers each: bills post before paychecks on the same day (1.3), only purchases the user marked flexible can move, and only to the one day they allowed (3.1), and a paycheck delayed past the last day is left out and reported (2.3). When the first test run failed three times, all three failures were wrong test expectations that the spec settled ([`development-log.md`](evidence/development-log.md)).

For the later fixes I used both spec styles Kiro offers:

* **Feature spec tasks.** Session 4 turned a review's fix list into requirements and tasks 16 to 25 before touching code, then built the Python ones. Session 6 edited requirement 1.2 (the exact amount grammar) and added 1.6 (the Type column decides the sign) before building tasks 20 to 32.
* **Bugfix Spec.** Session 5 ran with `--mode spec` and Kiro's bugfix workflow subagent wrote [`.kiro/specs/untrusted-save-files/`](.kiro/specs/untrusted-save-files/): `bugfix.md` with current, expected and unchanged behaviour, `design.md` with the root cause by line, and `tasks.md` starting with tests that reproduce the bug. It then fixed HTML injection through descriptions and a wrong save file wiping the register.

An external reviewer's scratch patch for several of these fixes was given to Kiro as a reference answer key in sessions 5 and 6. It was not applied; Kiro wrote its own code, and the session 5 summary lists where it differs (for example it kept its own $10,000,000 cap instead of the patch's).

## Steering that mattered

`.kiro/steering/` has six files. `product.md`, `tech.md` and `structure.md` are always included. `financial-correctness.md` loads for Python and tests (`fileMatch`) and holds the integer cents rule, the posting order and the authorized day rule; it is why every Kiro session checked "money is integer cents" and "optimizer uses only alt_day" in its closing review. `visual-design.md` loads for web files and holds the palette (with every shade used in the code), the fonts and the contrast target. `release-review.md` is a manual checklist.

## Hooks

| Hook | Trigger | Action | Fired by Kiro? |
| --- | --- | --- | --- |
| `financial-regression.json` | `PostFileSave` on `docs/py/*.py` or `tests/*.py` | `scripts/hook-check.sh` | yes: 3 times in session 2, 11 in session 4, 4 in session 6 |
| `requirement-coverage-review.json` | `Stop` | agent checks its changes against `requirements.md` | yes, it closes sessions 2, 4 and 5 |
| `spec-task-verification.json` | `PostTaskExec` | `scripts/hook-check.sh` | never fired in our runs (see below) |

`scripts/hook-check.sh` runs the tests and `scripts/check_sample.py`, and exits 1 if either fails (session 4 fixed a bug where a sample regression passed silently). The first two entries in `hook-runs.log` (15:00 and 15:04) were run by hand before the hooks were wired up, and the later ones are tagged `manual-after-session-6`, `manual-hand-fixes-after-regrade`, `manual-final-regrade2` and `final` (manual runs, not Kiro). The log had no entry for the sound, IMPORT BILLS and importer commits until the last two, which ran on the Dec 3 11 PM tree after those commits.

The task completion hook (`spec-task-verification.json`) never fired in any of our runs. I do not know why: our sessions ran in the CLI, and Kiro's own documentation lists task triggers for the CLI agent too, so I am not claiming it only works in the IDE. I did not get to the bottom of it.

## How the Kiro surfaces differed

I used the Kiro CLI only, in headless mode (`kiro-cli chat --no-interactive`). I did not use the Kiro IDE, so I cannot compare it with the CLI from experience. What I did use, and how each felt:

* **Specs.** The same three files (requirements, design, tasks) as a feature spec, and a Bugfix Spec with its own shape: what is broken now, what must be true after, and what must not change. The Bugfix Spec was the more useful of the two for fixing a defect, because the "must not change" list became tests.
* **Steering.** Plain Markdown that Kiro reads on every run or only for matching files. This was the cheapest surface and the one that most visibly changed Kiro's checks.
* **Hooks.** Useful once the trigger names were right, and the one surface where Kiro's own advice was wrong.
* **MCP.** One browser server. It let Kiro look at the page it was fixing instead of guessing.
* **Crew.** I wrote a Crew app with Kiro. Later I installed it into a local Crew gateway and checked that the manifest and command were served; I never opened a chat with it, so the chat itself is untested.

## Specs compared with vibe coding

I did not build the same feature both ways, so this is not a controlled comparison. What I can say from this project, in plain words: tasks 1 to 12 went fast with no Kiro and no tool loop, and they left gaps. The first thing a Kiro spec session did was read that spec and the code side by side and find five places where they disagreed. Fixing defects through requirements and a Bugfix Spec was slower than just editing, but every fix came with a test that failed first, and the unchanged behaviour list stopped a fix from breaking something next to it. The cost is time spent on documents. For a small one-person project like this one the speed of just typing was real. The paperwork paid off where a mistake would be expensive: the money rules, and files a user can upload.

## MCP

Session 6 used the Playwright MCP server from [`.kiro/settings/mcp.json`](.kiro/settings/mcp.json) to open the app at 390 by 844 and 1440 by 900, take screenshots and click through it while it fixed the phone layout and keyboard focus. That is in the session 6 transcript as `@playwright/browser_*` tool calls.

## Custom agents and powers

Not used. A read-only release reviewer agent was planned for session 7, which did not run because the free plan limit was reached.

## Did the property tests catch anything?

Seven correctness properties (1 to 7, written with Kiro) in [`design.md`](.kiro/specs/payday-replay/design.md) each list the requirements they validate and the test that checks them in [`tests/test_properties.py`](tests/test_properties.py). Hypothesis runs 250 random months per test. Session 4 rebuilt the generator from integer cents (it had used float division) and added an independent oracle that ranks every schedule by the documented rules and must pick the same move set as the optimizer, plus boundary tests for 7 and 60 day months and all 10 flexible purchases. So far they have not caught a bug in the engine itself; the bugs found in this project came from the spec review, the hook probe and the external reviews.

## Sessions

| Session | What Kiro did | Transcript |
| --- | --- | --- |
| 1 | spec review, five gaps, tasks 13 to 15 | [session-1](evidence/kiro-sessions/session-1-spec-review.md) |
| 2 | tasks 13 and 14 | [session-2](evidence/kiro-sessions/session-2-tasks-13-14.md) |
| 3 | the Kiro Crew app, spec first, in its own repo | [crew session 3](https://github.com/ALENZACODES/payday-replay-crew/blob/main/evidence/kiro-session-3.md) |
| 4 | hook exit fix, strict cent parsing, save file loader, oracle, tasks 16 to 25 | [session-4](evidence/kiro-sessions/session-4-python-fixes.md) |
| 5 | Bugfix Spec untrusted-save-files | [session-5](evidence/kiro-sessions/session-5-bugfix-spec.md) |
| crew 2 | Crew repo stands alone, engine re-synced | [crew session 2](https://github.com/ALENZACODES/payday-replay-crew/blob/main/evidence/kiro-session-crew-2.md) |
| 6 | tasks 20 to 32: phone layout, keyboard, axe, no stale results | [session-6](evidence/kiro-sessions/session-6-interface.md) |

## Kiro Crew app

[Payday Replay Crew](https://github.com/ALENZACODES/payday-replay-crew) puts the same check into a Crew chat: an `app.json` manifest, a payday coach agent, a replay skill whose command line tool runs this repo's engine, and a Cmd+K "Check a month" command. Its 52 tests pass when that repo is cloned on its own (46 written with Kiro, 6 added outside Kiro for the verdict line, the ending balance wording and the engine hash check). Install check (Dec 4): the standalone Crew command line installed it, `kirocrew doctor` ran with no sign in, and enabling it reported Agents registered: 1 and Skills registered: 1. The installed skill printed the same numbers as the web app and its engine files have the same SHA-256 as `docs/py`. The chat itself was never opened (that needs a signed in account and credits), so chat is untested.

## Fixes made outside Kiro after the release checks (Dec 3, 7:36 PM)

After the Dec 3 release checks these small fixes were made outside Kiro (no Kiro session; the free plan is exhausted): added Playwright, NumPy and axe-core to `THIRD_PARTY_NOTICES.md`, deleted the unused `docs/assets/player.svg` and its sprite grid in `scripts/make_assets.py`, and added the hand-work caveat to `JUDGES.md`.

## Fixes made outside Kiro after the outside re-grade (Dec 3, commit 8c6c472 at 9:45 PM)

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

## Fixes made outside Kiro after the second outside re-grade (Dec 3, commit a8c7601 at 9:57 PM)

Again no Kiro session and no outside patch:

* **Save import.** The browser used to unwrap a file with `raw.scenario ?? raw`, while the Python check used the `format` field. A valid top-level scenario with a stray nested `scenario` object passed Python and then loaded the nested, unchecked object. Now `load_save` returns the validated scenario rebuilt from parsed values only, and the browser loads exactly that object, for uploads and for the browser save slot. The save version must be the whole number 1: `true`, `1.0`, lists, objects and a missing version are rejected.
* New pytest cases cover the nested scenario, stray keys, ten malformed versions and failed imports returning no scenario. The browser test uploads a nested file, four bad versions and a nested save slot, and checks the register stays as it was.
* The NEW button is now labelled STARTER MONTH, since it opens a starter month and not an empty one.
* README gets a short section on the historical register, using only two sources I read: a Computer History Museum oral history and a Quicken timeline.
* Crew: the manifest no longer says "no data sent anywhere". It says the calculation runs locally and what you type in chat still goes to the model that runs the agent. The Crew engine files were re-synced.

## Made outside Kiro: IMPORT BILLS (Dec 3, commit d9b8126 at 10:16 PM)

No Kiro session (free plan exhausted, no money spent); made outside Kiro, as a second change six minutes after the sound fix (1,042 lines in that commit). The IMPORT BILLS button opens a dialog that reads a CSV, a statement PDF or a picture in the browser (nothing is uploaded, and the dialog says so). PDF text comes from pdf.js and picture text from tesseract.js, each pinned and loaded only when that kind of file is chosen, both listed in `THIRD_PARTY_NOTICES.md`. All the parsing and recurring bill detection is in Python (`docs/py/bills.py`), so it can be tested: header guessing, date and amount formats, payee cleaning, monthly gap and amount checks, bill keywords, confidence levels. The review table has tick boxes and editable name, amount and due day. Guesses are marked CHECK and start unticked. ADD TO SCENARIO calls `api.add_bills`, which merges the rows as fixed expenses and sends the result through `load_save`, the same validation as an imported save. New tests: 42 in `tests/test_bills.py` (made up fixtures in `tests/fixtures`), and the smoke test imports the CSV, PDF and picture fixtures, checks the merge, refuses an empty file, a zip and a bad amount, and runs an accessibility scan with the dialog open. Not tested: statements from real banks, other languages, and pictures that are blurry or small.

## Made outside Kiro: sound (Dec 3, commit c63cbd3 at 10:09 PM)

No Kiro session (free plan exhausted, no money spent); made outside Kiro. John heard no sound. The cause: Web Audio code did exist, but sound started muted by design (a requirement said "start muted") behind a SOUND OFF button nobody pressed, and the audio context was only created lazily inside the first tone, never resumed. Now `docs/audio.js` synthesizes everything with Web Audio (no audio files): blips on buttons, a falling ghost tone when the balance newly goes negative, a rising jingle on REPLAY CLEAR, a low buzz on NO SAFE REPLAY or a rejected file, save and load tones and a quiet looping tune after PRESS START. The audio context is created and resumed on the first click or key press. A SOUND ON/OFF button (`aria-pressed`, keyboard accessible) is on by default, remembers the choice in localStorage and, when Web Audio is missing, shows NO AUDIO and disables itself. Reduced motion only affects visuals. The smoke test checks the toggle, the default, the first click unlock, silence while off, the remembered choice and the no Web Audio case.

## Made outside Kiro after the third outside re-grade (Dec 3, late evening)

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

## Made outside Kiro after the fourth outside review (Dec 4, shortly after midnight Toronto time)

No Kiro session, no outside patch, no money spent (the Kiro free plan is still used up). Done after a review at commit a9fe150, as tasks 37 to 39 in [`tasks.md`](.kiro/specs/payday-replay/tasks.md), requirement 7.4 and 7.12 to 7.17, and design properties 9 to 11. The code is in commit 4222cf2 and the documents in the commit after it.

* **Importer accuracy.** Four defects, each with tests that failed against the old importer first ([`evidence/bill-importer-defects-first-run.txt`](evidence/bill-importer-defects-first-run.txt): 14 of the new example tests and 3 of 4 properties failed before the fix).
  * Credit heavy statements. The importer now scores both readings of the sign (negative means money out, or positive means money out) by how bill like the result is, and an Amounts menu lets you choose. A statement with more credits than charges no longer hides its real bills.
  * Incoming transfers. A transfer from savings or an incoming transfer is never high confidence. A transfer without a bill word in its description is capped at low confidence and left unticked.
  * Ambiguous dates. Slash dates that fit both day first and month first (03/04/2026) stop the import and ask. The Dates menu sets day first or month first, and a date like 25/03 settles it without asking.
  * Merged bills. Two different charges to one payee in a month (Unit 1 and Unit 2) stay two bills when their descriptions differ. When they cannot be told apart, the pair is one row marked low confidence with "2 charges in one month" instead of a silent merge. Names are made unique.
* **First use and phone.** A three step hint above the register (remembered after GOT IT), a sticky REPLAY and REWIND bar on phones so REPLAY is inside the first 844 px, a confirm dialog before NEW, SAMPLE, LOAD SAVE or the sample statement replace a month you changed (KEEP MY MONTH is the default), and chart labels sized in screen pixels so they stay at least 12 px on a phone.
* **Kiro evidence.** The table in [JUDGES.md](JUDGES.md) and in the app (footer, HOW KIRO WAS USED), the share recounted from git (above), `docs/kiro-share.json` and a test that keeps the documents honest, and stale counts fixed (39 tasks, eleven properties, 176 tests).
* **Resurrection.** The README and the judges page now compare the floppy era register with Payday Replay directly.
* **Crew.** The Cmd+K prompt now tells the agent to load the skill, confirm the authorized alternative days, run the tool and report only what it returns. I installed the standalone Crew command line (0.14.1) in a throwaway home folder with no sign in and no credits. `app install` worked, the app enabled after I trusted it in that configuration, and a local gateway served the manifest. The coach agent did not register in that first try (the gateway refuses to write agent specs from a checkout under /tmp); the sixth review section below records the retry that worked. No chat was opened.
* **Not done.** No public video (the demo stays unlisted until John chooses), and no independent user testing: I did not make up results, and `evidence/` has no user test file for that reason.
* **Cache.** Assets were at `?v=8` after this review.

## Made outside Kiro after the fifth outside review (Dec 4, about 1 AM Toronto time)

No Kiro session, no outside patch, no money spent, no attempt to get Kiro credits back (the free plan is still used up). Done after a review at commit 1fcff67 as tasks 40 to 42 in [`tasks.md`](.kiro/specs/payday-replay/tasks.md), requirements 6.13 to 6.16 and 7.18, and design property 12. The code is in commit 3d209b5 and the documents in the commit after it.

* **Running balance column.** The copy said the register keeps a running balance, but it only showed Day, Description, Amount, Type and Move to. `engine.row_balances` now computes the balance after each entry posts (on time, by day, bills before deposits), `api.analyze` returns it, and the register shows it read only, red below zero. Property 12 checks on 250 generated months that the lowest running balance (or the starting balance) equals the reported on time low and the last row equals the ending balance.
* **Phone first screen.** At 390 by 844 the header was about 300 px tall and the verdict landed at y 1,093 after REPLAY. The header is now 150 px (seven buttons in a three column grid, tagline hidden on phones) and REPLAY scrolls the verdict into view. The desktop register was resized so six columns fit at 1280 px and wider.
* **Decimal commas.** A statement with `-950,00` was read as $95,000.00 at high confidence because `parse_amount` stripped every comma. A comma before one or two final digits is now the decimal point, and a comma before three digits is still a thousands separator. The tests failed first ([`evidence/decimal-comma-first-run.txt`](evidence/decimal-comma-first-run.txt)).
* **KEEP MY MONTH after playing.** The judge guide promised a question before replacing the sample after you had played with it, but only edits triggered it. Pressing REPLAY or changing the Ghost Mode delay now counts too, so NEW, SAMPLE, LOAD SAVE and the sample statement ask first.
* **Sizes.** The steering file says body text is at least 20 px, but dialog hints were 19 px and chart labels 16 to 18 px. Hints, the evidence table and the chart labels are now 20 px. Button captions and sprite fonts are not body text.
* **1986 VIEW.** A toggle above the register draws the same rows as green text on black. It changes only how it looks. The browser test checks the rows and balances are identical and axe passes in that state.
* **Crew.** `replay.py` now prints the verdict, the message and the schedules checked, and when the verdict is NO SAFE REPLAY it labels the move "Closest option (still short)" so a dead end is never shown as a fix. `SKILL.md` points at the bundled `skills/payday-replay/sample.json` and tells the agent to lead with the verdict, and the coach agent prompt says the same. The engine files were re-synced, the store screenshot was redrawn from the new output and the Crew repo has 50 tests.
* **Contradictions.** The Crew paragraphs here and in the Devpost copy now say the same thing: it installed and a local gateway served the manifest, but no chat was opened. Design property counts say twelve. The Kiro share is recounted above.
* **Not done.** No public video (John chose not to upload it), no independent user testing (nothing made up, no `evidence/user-tests.md`), no Kiro credits, and no Student, Startup or blog entries.
* **Cache.** Assets are at `?v=9`.

## Made outside Kiro after the sixth outside review (Dec 4, about 1 AM Toronto time)

No Kiro session, no outside patch, no money spent, no attempt to get Kiro credits back. Done after a review at commit 92ff86c (83 out of 100) as tasks 43 to 46 in [`tasks.md`](.kiro/specs/payday-replay/tasks.md), requirements 6.17, 7.19 and 7.20 and design property 13. The code is in commit 9336f55 and the documents in the commits after it.

* **Amount grammar.** The earlier decimal comma fix was half done. A statement line with `-950,00` was not detected as text, `-1.234,56` became -$1.23 at high confidence and `-12,3456` became -$123,456.00. CSV cells, statement text, picture text and single invoices now share one grammar. North American and European forms are read (`950.00`, `1,234.56`, `950,00`, `1.234,56`) and malformed ones (`12,3456`, `1,23,456`, `1.234,5678`, `1,2345.00`) are refused and counted in a visible note. The tests failed first: 11 of 101 failed against the old importer ([`evidence/amount-grammar-first-run.txt`](evidence/amount-grammar-first-run.txt)).
* **Duplicate bills.** `add_bills` skipped a bill with the same name and amount as an existing one even on a different day, so two $950 rents were merged and a $1,500 month ended at +$550.00 instead of -$400.00. A duplicate now needs the same name, amount, due day and an expense. A skipped one is named on screen and the message says how to add a second one by hand.
* **Balance column.** It showed the on time balance even after REPLAY. It is now headed Original balance with a visible note, and after REPLAY it becomes Replay balance: the proposed schedule, moved purchases on their proposed day, rows in posting order. After a NO SAFE REPLAY the note says it is the closest option and still short. The numbers come from `engine.row_balances` (now given the moves) through `api.analyze`; JavaScript adds nothing up. Property 13 checks it on 250 generated months, and the browser test pins the $65.00 clear case and the -$30.00 dead end.
* **Crew.** The earlier registration failure was the install location, not the repo: Kiro Crew will not write agent specs from a checkout under /tmp. Moved to /var/tmp, with no sign in and no credits, `kirocrew app enable` reported Agents registered: 1 and Skills registered: 1, the installed skill printed the sample numbers, and the installed engine files have the same SHA-256 as `docs/py` (output in the Crew repo's `evidence/crew-install-check-2026-12-04.txt`). The tool and the coach prompt now say the ending balance is the on time ending balance of the original schedule. No chat was opened.
* **Judges page.** The live app and the headline numbers are now at the top, with a comparison table that says forecasting itself is not new.
* **Not done.** No public video (John said not to upload it), no independent user testing (nothing made up), no Kiro credits, no Crew chat.
* **Cache.** Assets are at `?v=10`.

## Made outside Kiro after the seventh outside review (Dec 4, about 2 to 4 AM Toronto time)

No Kiro session, no outside patch, no money spent. Done after a review of tag kiroween-submission-2026-12-04 (82 out of 100) as tasks 47 to 55 in [`tasks.md`](.kiro/specs/payday-replay/tasks.md) and requirements 1.7, 2.6, 6.18, 7.21 and 7.22. The code is in commits 26bd27e, 4baca6f and d085063, and the documents in the commits after them, tagged kiroween-submission-2026-12-04-b12.

* **CI.** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs pytest, the sample check, the Kiro share recount, the importer benchmark and the browser smoke test on every push, and [`crew.yml`](.github/workflows/crew.yml) checks the Crew repo against this engine.
* **Shortfall days.** The Replay proof line added the on time and late paycheck shortfall days together, so one calendar day could count twice. It now lists each timeline's count.
* **CAN BE LATE.** Every paycheck row has a tick box. Unticked, Ghost Mode leaves that paycheck on time. The model already had the field; the screen now shows it.
* **Long PDFs.** The reader stopped at page 30 without saying so. A PDF over 30 pages is now refused with its page count, checked with a real 31 page and 30 page PDF in the browser.
* **Daily balance table.** A text version of the chart: each day's low for every timeline on screen, from the Python timelines.
* **Scenarios.** Six synthetic months with hand worked numbers in `tests/fixtures/scenarios`. One expectation was wrong on the first try (bills bigger than the money: I expected no move, but the closest option does move Streaming because that raises the worst day from -$1,020.00 to -$1,000.00); the fixture now says so.
* **Importer benchmark.** 120 labeled synthetic statements in six layouts ([results and limits](evidence/importer-benchmark.md)). It found a real weakness: a letter misread in one month made a duplicate one-off bill. `bills.ocr_fold` now joins those, only when the two names never post in the same month. Precision on the noisy layout went from 0.776 to 0.978.
* **Privacy evidence.** [`scripts/import_checks.py`](scripts/import_checks.py) logged every request while a CSV, PDF and picture were imported: GET requests for the reader code and its language data only, none with a body ([log](evidence/privacy-network-log.json)).
* **Crew.** The coach used a fixed `/tmp/payday_scenario.json`. It now pipes the month to the tool on standard input, or uses a private `mktemp` file it deletes. A [verification bundle](https://github.com/ALENZACODES/payday-replay-crew/tree/main/verification) checks exact outputs and engine hashes; 57 Crew tests. Chat is still untested.
* **Comparison.** The generic comparison table is replaced by one that names PocketSmith and Cash Flow Calendar and uses only what their own pages say ([comparison](evidence/competitor-comparison.md)).
* **Consistency.** README said 46 tasks and the judges page said 42; both now say 55. Judges page links are pinned to the new tag, the footer shows Build 12, and the Kiro share is recounted at d085063 (Kiro's lines are unchanged; the total grew because this round was made outside Kiro).
* **Not done.** No public video, no independent user testing, no Crew chat, no consented real bank imports. Nothing here was made up to stand in for them.
* **Contrast.** The browser test now runs axe with the daily table open after REPLAY. That found the dimmed chart legend at 4.45 to 1, just under the 4.5 to 1 rule; it is fixed.
* **Cache.** Assets are at `?v=12`.
