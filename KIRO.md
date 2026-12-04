# How Payday Replay uses Kiro

**Honest summary.** Tasks 1 to 12 (the engine, the first 40 tests and the first interface) were not made with Kiro. They were written by hand before Kiro CLI was set up on this machine, and the commit times show how fast that was: spec, steering and hooks at 14:59, engine and 40 tests at 15:01, first interface at 15:04 (Dec 3 2026, Toronto time), about five minutes in all. The first Kiro session commit is at 15:56. Those commit times are the only timing record I have for tasks 1 to 12, and I make no claim that Kiro took part in them. After that, seven headless Kiro CLI 3.8.1 sessions reviewed the spec, wrote a Bugfix Spec and built most of tasks 13 to 32, about 750 changed lines of app, engine and script code and 46 new tests, plus the separate [Kiro Crew app](https://github.com/ALENZACODES/payday-replay-crew). All seven sessions ran on Dec 3, inside about three hours. Every prompt and transcript is in [`evidence/kiro-sessions/`](evidence/kiro-sessions/). Session 6 stopped when the Kiro free plan hit its monthly limit; what was finished by hand after that, and the later hand fixes, are listed at the end of this file and of [`tasks.md`](.kiro/specs/payday-replay/tasks.md).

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

`scripts/hook-check.sh` runs the tests and `scripts/check_sample.py`, and exits 1 if either fails (session 4 fixed a bug where a sample regression passed silently). The first two entries in `hook-runs.log` (15:00 and 15:04) were run by hand before the hooks were wired up, and the two last ones are tagged `manual-after-session-6` and `manual-hand-fixes-after-regrade` (hand runs, not Kiro).

The task completion hook (`spec-task-verification.json`) never fired in any of our runs. I do not know why: our sessions ran in the CLI, and Kiro's own documentation lists task triggers for the CLI agent too, so I am not claiming it only works in the IDE. I did not get to the bottom of it.

## How the Kiro surfaces differed

I used the Kiro CLI only, in headless mode (`kiro-cli chat --no-interactive`). I did not use the Kiro IDE, so I cannot compare it with the CLI from experience. What I did use, and how each felt:

* **Specs.** The same three files (requirements, design, tasks) as a feature spec, and a Bugfix Spec with its own shape: what is broken now, what must be true after, and what must not change. The Bugfix Spec was the more useful of the two for fixing a defect, because the "must not change" list became tests.
* **Steering.** Plain Markdown that Kiro reads on every run or only for matching files. This was the cheapest surface and the one that most visibly changed Kiro's checks.
* **Hooks.** Useful once the trigger names were right, and the one surface where Kiro's own advice was wrong.
* **MCP.** One browser server. It let Kiro look at the page it was fixing instead of guessing.
* **Crew.** I wrote a Crew app with Kiro, but I have not run it in a Crew gateway.

## Specs compared with vibe coding

I did not build the same feature both ways, so this is not a controlled comparison. What I can say from this project, in plain words: tasks 1 to 12 went fast with no Kiro and no tool loop, and they left gaps. The first thing a Kiro spec session did was read that spec and the code side by side and find five places where they disagreed. Fixing defects through requirements and a Bugfix Spec was slower than just editing, but every fix came with a test that failed first, and the unchanged behaviour list stopped a fix from breaking something next to it. The cost is time spent on documents. For a small one-person project like this one the speed of just typing was real. The paperwork paid off where a mistake would be expensive: the money rules, and files a user can upload.

## MCP

Session 6 used the Playwright MCP server from [`.kiro/settings/mcp.json`](.kiro/settings/mcp.json) to open the app at 390 by 844 and 1440 by 900, take screenshots and click through it while it fixed the phone layout and keyboard focus. That is in the session 6 transcript as `@playwright/browser_*` tool calls.

## Custom agents and powers

Not used. A read-only release reviewer agent was planned for session 7, which did not run because the free plan limit was reached.

## Did the property tests catch anything?

Seven correctness properties in [`design.md`](.kiro/specs/payday-replay/design.md) each list the requirements they validate and the test that checks them in [`tests/test_properties.py`](tests/test_properties.py). Hypothesis runs 250 random months per test. Session 4 rebuilt the generator from integer cents (it had used float division) and added an independent oracle that ranks every schedule by the documented rules and must pick the same move set as the optimizer, plus boundary tests for 7 and 60 day months and all 10 flexible purchases. So far they have not caught a bug in the engine itself; the bugs found in this project came from the spec review, the hook probe and the external reviews.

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

[Payday Replay Crew](https://github.com/ALENZACODES/payday-replay-crew) puts the same check into a Crew chat: an `app.json` manifest, a payday coach agent, a replay skill whose command line tool runs this repo's engine, and a Cmd+K "Check a month" command. Its 46 tests pass when that repo is cloned on its own. It has not been installed in a running Crew gateway; the manifest is checked by its tests only.

## Hand fixes after the release checks

After the Dec 3 release checks, John made these small fixes by hand (no Kiro session; the free plan is exhausted): added Playwright, NumPy and axe-core to `THIRD_PARTY_NOTICES.md`, deleted the unused `docs/assets/player.svg` and its sprite grid in `scripts/make_assets.py`, and added the hand-work caveat to `JUDGES.md`.

## Hand fixes after the outside re-grade (Dec 3, about 9:40 PM)

No Kiro session was run (the free plan is exhausted and we spend no money). I made these changes by hand, writing them myself; no outside patch was applied:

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

## Hand fixes after the second outside re-grade (Dec 3, about 10 PM)

Again no Kiro session and no outside patch; I wrote these myself:

* **Save import.** The browser used to unwrap a file with `raw.scenario ?? raw`, while the Python check used the `format` field. A valid top-level scenario with a stray nested `scenario` object passed Python and then loaded the nested, unchecked object. Now `load_save` returns the validated scenario rebuilt from parsed values only, and the browser loads exactly that object, for uploads and for the browser save slot. The save version must be the whole number 1: `true`, `1.0`, lists, objects and a missing version are rejected.
* New pytest cases cover the nested scenario, stray keys, ten malformed versions and failed imports returning no scenario. The browser test uploads a nested file, four bad versions and a nested save slot, and checks the register stays as it was.
* The NEW button is now labelled STARTER MONTH, since it opens a starter month and not an empty one.
* README gets a short section on the historical register, using only two sources I read: a Computer History Museum oral history and a Quicken timeline.
* Crew: the manifest no longer says "no data sent anywhere". It says the calculation runs locally and what you type in chat still goes to the model that runs the agent. The Crew engine files were re-synced.

## Hand fix: IMPORT BILLS (Dec 3, about 11 PM)

No Kiro session (free plan exhausted, no money spent); written by hand, as a second change after the sound fix. The IMPORT BILLS button opens a dialog that reads a CSV, a statement PDF or a picture in the browser (nothing is uploaded, and the dialog says so). PDF text comes from pdf.js and picture text from tesseract.js, each pinned and loaded only when that kind of file is chosen, both listed in `THIRD_PARTY_NOTICES.md`. All the parsing and recurring bill detection is in Python (`docs/py/bills.py`), so it can be tested: header guessing, date and amount formats, payee cleaning, monthly gap and amount checks, bill keywords, confidence levels. The review table has tick boxes and editable name, amount and due day. Guesses are marked CHECK and start unticked. ADD TO SCENARIO calls `api.add_bills`, which merges the rows as fixed expenses and sends the result through `load_save`, the same validation as an imported save. New tests: 42 in `tests/test_bills.py` (made up fixtures in `tests/fixtures`), and the smoke test imports the CSV, PDF and picture fixtures, checks the merge, refuses an empty file, a zip and a bad amount, and runs an accessibility scan with the dialog open. Not tested: statements from real banks, other languages, and pictures that are blurry or small.

## Hand fix: sound (Dec 3, about 10:10 PM)

No Kiro session (free plan exhausted, no money spent); written by hand. John heard no sound. The cause: Web Audio code did exist, but sound started muted by design (a requirement said "start muted") behind a SOUND OFF button nobody pressed, and the audio context was only created lazily inside the first tone, never resumed. Now `docs/audio.js` synthesizes everything with Web Audio (no audio files): blips on buttons, a falling ghost tone when the balance newly goes negative, a rising jingle on REPLAY CLEAR, a low buzz on NO SAFE REPLAY or a rejected file, save and load tones and a quiet looping tune after PRESS START. The audio context is created and resumed on the first click or key press. A SOUND ON/OFF button (`aria-pressed`, keyboard accessible) is on by default, remembers the choice in localStorage and, when Web Audio is missing, shows NO AUDIO and disables itself. Reduced motion only affects visuals. The smoke test checks the toggle, the default, the first click unlock, silence while off, the remembered choice and the no Web Audio case.
