# How Payday Replay uses Kiro

**Honest summary.** Everything in this repo that is not credited to a Kiro session below was made outside Kiro: before Kiro CLI was set up, after the first free plan ran out on Dec 3, or between sessions. I do not claim it was typed by hand, and the git log shows how fast it landed. Tasks 1 to 12 (the engine, the first 40 tests and the first interface) are 1,119 lines of code and 329 lines of tests in commits at 15:01 and 15:04 on Dec 3 2026 (Toronto time), three minutes apart, after a 14:59 commit of the spec, steering and hooks. The first Kiro session commit is at 15:56. I make no claim that Kiro took part in tasks 1 to 12.

**Kiro's share, counted from git.** Recounted at commit 93f010c, the last commit that changed code or tests, the eighteen Kiro session commits (sessions 1, 2, 4 and 5 on Dec 3, sessions 7 to 20 on Dec 4) added 6,786 of 12,037 lines of code (56 percent) and 3,825 of 5,397 lines of tests (71 percent). Session 6 is not in that count. Kiro hit its free plan limit partway through it and I finished that commit outside Kiro, so its 527 lines of code and 16 lines of tests are reported apart as mixed and credited to no one. Earlier builds counted the whole session 6 commit as Kiro's, which over-credited Kiro. These are lines added, not lines that survive, and anyone can recount with `python scripts/kiro_share.py 93f010c`; [`tests/test_kiro_share.py`](tests/test_kiro_share.py) fails if the numbers in `docs/kiro-share.json`, the README, the judges page or this file stop matching git. Test fixtures (sample months, statements and one generated snapshot) are data, so the count leaves them out for every commit, Kiro or not. Counted with them, session 7's 1,739 line snapshot file alone would push the test share to 56 percent, which would say more about a JSON file than about Kiro. Session 6 and the sessions before it ran on Dec 3 until the Kiro free plan hit its monthly limit. Sessions 7 to 20 ran on Dec 4 after Kiro CLI was signed in again, with no paid plan. Sessions 15 to 18 ran at the same time, each in its own git worktree with its own spec folder, and were merged afterwards; for sessions 14 to 18 the acceptance criteria were supplied in the prompt and Kiro wrote them into the spec files, then wrote the tests and the code. The count of code lines now includes every stylesheet and script under docs/ and the MCP server under tools/, for every commit, Kiro or not; before Build 17 it counted only style.css and script names without a hyphen, which left out files sessions 15 to 18 added. Every prompt and transcript is in [`evidence/kiro-sessions/`](evidence/kiro-sessions/), and everything made outside Kiro is listed in [`made-outside-kiro.md`](evidence/made-outside-kiro.md) and at the end of [`tasks.md`](.kiro/specs/payday-replay/tasks.md) with commit times.

The sections below follow the eight questions in the Kiroween write-up, in the same order. Work made outside Kiro is listed separately in [`evidence/made-outside-kiro.md`](evidence/made-outside-kiro.md), with commit times.

## 1. Kiro IDE, CLI, Web and Crew: how they differed

I used the Kiro CLI only, in headless mode (`kiro-cli chat --no-interactive`). I did not use the Kiro IDE, so I cannot compare it with the CLI from experience. What I did use, and how each felt:

* **Specs.** The same three files (requirements, design, tasks) as a feature spec, and a Bugfix Spec with its own shape: what is broken now, what must be true after, and what must not change. The Bugfix Spec was the more useful of the two for fixing a defect, because the "must not change" list became tests.
* **Steering.** Plain Markdown that Kiro reads on every run or only for matching files. This was the cheapest surface and the one that most visibly changed Kiro's checks.
* **Hooks.** Useful once the trigger names were right, and the one surface where Kiro's own advice was wrong.
* **MCP.** One browser server. It let Kiro look at the page it was fixing instead of guessing.
* **Crew.** Kiro wrote a Crew app in its own repo (session 3, then crew session 2). Later I installed it with the standalone Crew command line and it registered one agent and one skill; I never opened a chat with it, so the chat itself is untested.

### Kiro Crew app

[Payday Replay Crew](https://github.com/ALENZACODES/payday-replay-crew) puts the same check into a Crew chat: an `app.json` manifest, a payday coach agent, a replay skill whose command line tool runs this repo's engine, and a Cmd+K "Check a month" command. It has 58 tests: 46 written with Kiro and 12 added outside Kiro (the verdict line, the ending balance wording, the engine hash check, standard input mode, the temp file rules, the verification bundle and the closest option tie break). 57 pass on their own and 1 more runs when this repo sits next to it, so a lone clone shows 57 passed and 1 skipped. Both CI workflows pin the other repository to a fixed commit: the Crew repo checks out this repo at 38ccd21 (the session 8 commit its engine was copied from), and this repo's Crew companion workflow checks out the Crew repo at efceab8. Install check (Dec 4): the standalone Crew command line installed it, `kirocrew doctor` ran with no sign in, and enabling it reported Agents registered: 1 and Skills registered: 1. The installed skill printed the same numbers as the web app and its engine files have the same SHA-256 as `docs/py`. The chat itself was never opened (that needs a signed in account and credits), so chat is untested.

## 2. Custom agents

Two custom agents, both for the Kiro CLI. Session 11 ran with the default agent and wrote [`.kiro/agents/payday-reviewer.json`](.kiro/agents/payday-reviewer.json), a release reviewer. Its prompt makes the steering files binding, puts acceptance criteria and failing tests before code, keeps money in integer cents, and forbids `git commit`, `git push` and `git tag`. It has the read, shell and write tools and loads every steering file as a resource. Sessions 12 and 13 ran with `--agent payday-reviewer`; the run line is at the top of each transcript. Every session before 12 ran with the default agent. I did not try custom agents in the Kiro IDE.

Session 18 wrote [`.kiro/agents/payday-auditor.json`](.kiro/agents/payday-auditor.json), a read-only release auditor. It can read files and call the four tools of the `payday` MCP server (`tools/payday_mcp.py`, which serves the unchanged engine), and nothing else: no shell, no writes. Its job is to get the sample numbers from the engine and check every number and claim in README.md, KIRO.md, JUDGES.md and the in-app evidence table against the repository. Session 18 validated it with `kiro-cli agent validate` but did not run an audit with it.

## 3. Agent hooks

| Hook | Trigger | Action | Fired by Kiro? |
| --- | --- | --- | --- |
| `financial-regression.json` | `PostFileSave` on `docs/py/*.py` or `tests/*.py` | `scripts/hook-check.sh` | yes, 82 times through session 20: 3 in session 2, 11 in session 4, 4 in session 6, 17 in session 7, 5 in session 8, 1 in session 9, 2 in session 10, 3 in session 11, 7 in session 12, 1 in session 13, 3 in session 14, 4 in session 15, 2 in session 16, 8 in session 17, 2 in session 18, 8 in session 19, 1 in session 20 |
| `layout-regression.json` | `PostFileSave` on a CSS, HTML or JS file directly under `docs/` | `scripts/layout-check.sh` (runs `scripts/layout_check.py`) | yes, 54 times: 21 in session 14 (the session that wrote it), 27 in session 19, 6 in session 20 |
| `requirement-coverage-review.json` | `Stop` | agent checks its changes against `requirements.md` | yes, it closes sessions 2, 4, 5, 7, 8, 9 and 10 |
| `spec-task-verification.json` | `PostTaskExec` | `scripts/hook-check.sh` | never fired in our runs (see below) |

`scripts/hook-check.sh` runs the tests and `scripts/check_sample.py`, appends the real output to [`evidence/hook-runs.log`](evidence/hook-runs.log), and exits 1 if either fails (session 4 fixed a bug where a sample regression passed silently). Each entry carries a label, and the label says who started it:

| Label in `hook-runs.log` | Who started it | Entries |
| --- | --- | --- |
| `financial-agent-save` | the hook, fired by Kiro saving a file (automatic) | 82 through session 20 |
| `kiro-session-4`, `kiro-session-5` | Kiro, running the script as a command during those sessions (manual, inside Kiro) | 2 |
| `engine-tasks-2-to-8`, `spec-task-12`, `manual-after-session-6`, `manual-hand-fixes-after-regrade`, `manual-final-regrade2`, `final`, `manual-build-14` | me, by hand, outside Kiro | 10 |

The entries labelled `final` are historical: the last one (Dec 4, 01:06) reports 218 tests because that was the count then. It is not the current build's result. The newest automatic financial run is the last session 17 entry (Dec 4, 11:23). The hand run labelled `manual-build-14` (290 passed) belongs to Build 14. Build 19 has 452 tests, the count of `python -m pytest -q` on the b19 tag (one skips where mtools is not installed). Several automatic runs in sessions 7 to 20 report failures: those are the new tests failing before the code that satisfies them existed, which is the point of writing them first.

The task completion hook (`spec-task-verification.json`) never fired in any of our runs. I do not know why: our sessions ran in the CLI, and Kiro's own documentation lists task triggers for the CLI agent too, so I am not claiming it only works in the IDE. I did not get to the bottom of it.

### The moment Kiro surprised me

In session 1 Kiro told me two of my hook trigger names were wrong and rewrote them. I tested it instead of trusting it. A scratch workspace with one probe hook per candidate name showed Kiro 3.8.1 fires `PostFileSave`, `PostFileCreate` and `Stop`, and never fires Kiro's suggested `FileSave` or `AgentStop`. Reading the trigger list in the installed agent showed my own `PostTaskExecution` was wrong too: the real name is `PostTaskExec`. So Kiro was wrong about two names and right that something was off. The probe and the fix are in [`hook-trigger-check.md`](evidence/kiro-sessions/hook-trigger-check.md) and commit [bc4e4a4](https://github.com/ALENZACODES/payday-replay/commit/bc4e4a4b66bd5da552be3f30a363db7ad8105ba9). After the fix, the save hook fired on its own 18 times on Dec 3 (3 in session 2, 11 in session 4 and 4 in session 6, none in session 5 because that session changed no file the hook matches) and 36 more times in sessions 7 to 13 on Dec 4 ([`hook-runs.log`](evidence/hook-runs.log), entries tagged `financial-agent-save`).

## 4. Spec-driven development

### Five gaps Kiro found in my spec

Session 1 ([transcript](evidence/kiro-sessions/session-1-spec-review.md)) read the spec, steering, code and tests and found:

1. Requirement 2.3 promised to report deposits pushed past the last day, but nothing on screen showed them. Kiro added requirement 2.5 and later built it (task 13).
2. The rule for which timelines count toward "safe" was never defined. Kiro tightened requirement 3.2.
3. The code had a tie break for the closest option that the spec never stated. Kiro wrote it into requirement 3.5 and added a test.
4. Property 7 was worded more strongly than the test checks. Kiro corrected it.
5. Requirement 4.3 (no flexible deposits) had no test. Kiro added one.

### Spec driven work compared with plain prompting

The spec mattered most for the money rules. Three questions could have produced quietly wrong answers and the spec answers each: bills post before paychecks on the same day (1.3), only purchases the user marked flexible can move, and only to the one day they allowed (3.1), and a paycheck delayed past the last day is left out and reported (2.3). When the first test run failed three times, all three failures were wrong test expectations that the spec settled ([`development-log.md`](evidence/development-log.md)).

For the later fixes I used both spec styles Kiro offers:

* **Feature spec tasks.** Session 4 turned a review's fix list into requirements and tasks 16 to 25 before touching code, then built the Python ones. Session 6 edited requirement 1.2 (the exact amount grammar) and added 1.6 (the Type column decides the sign) before building tasks 20 to 32.
* **Bugfix Spec.** Session 5 ran with `--mode spec` and Kiro's bugfix workflow subagent wrote [`.kiro/specs/untrusted-save-files/`](.kiro/specs/untrusted-save-files/): `bugfix.md` with current, expected and unchanged behaviour, `design.md` with the root cause by line, and `tasks.md` starting with tests that reproduce the bug. It then fixed HTML injection through descriptions and a wrong save file wiping the register.

An external reviewer's scratch patch for several of these fixes was given to Kiro as a reference answer key in sessions 5 and 6. It was not applied; Kiro wrote its own code, and the session 5 summary lists where it differs (for example it kept its own $10,000,000 cap instead of the patch's).

### Specs compared with vibe coding

I did not build the same feature both ways, so this is not a controlled comparison. What I can say from this project, in plain words: tasks 1 to 12 went fast with no Kiro and no tool loop, and they left gaps. The first thing a Kiro spec session did was read that spec and the code side by side and find five places where they disagreed. Fixing defects through requirements and a Bugfix Spec was slower than just editing, but every fix came with a test that failed first, and the unchanged behaviour list stopped a fix from breaking something next to it. The cost is time spent on documents. For a small one-person project like this one the speed of just typing was real. The paperwork paid off where a mistake would be expensive: the money rules, and files a user can upload.

## 5. Steering docs

`.kiro/steering/` has six files. `product.md`, `tech.md` and `structure.md` are always included. `financial-correctness.md` loads for Python and tests (`fileMatch`) and holds the integer cents rule, the posting order and the authorized day rule; it is why every Kiro session checked "money is integer cents" and "optimizer uses only alt_day" in its closing review. `visual-design.md` loads for web files and holds the palette (with every shade used in the code), the fonts and the contrast target. `release-review.md` is a manual checklist.

## 6. MCP

Session 6 used the Playwright MCP server from [`.kiro/settings/mcp.json`](.kiro/settings/mcp.json) to open the app at 390 by 844 and 1440 by 900, take screenshots and click through it while it fixed the phone layout and keyboard focus. That is in the session 6 transcript as `@playwright/browser_*` tool calls.

## 7. Property-based testing

Seven correctness properties (1 to 7, written with Kiro) in [`design.md`](.kiro/specs/payday-replay/design.md) each list the requirements they validate and the test that checks them in [`tests/test_properties.py`](tests/test_properties.py). Hypothesis runs 250 random months per test. Session 4 rebuilt the generator from integer cents (it had used float division) and added an independent oracle that ranks every schedule by the documented rules and must pick the same move set as the optimizer, plus boundary tests for 7 and 60 day months and all 10 flexible purchases. So far they have not caught a bug in the engine itself; the bugs found in this project came from the spec review, the hook probe and the external reviews.

## 8. Kiro powers

Session 18 wrote a Kiro power in [`powers/payday-replay`](powers/payday-replay). It bundles the engine as the `payday` MCP server (the same `python3 tools/payday_mcp.py` command as `.kiro/settings/mcp.json`) and loads the money rules steering, and it installs with `kiro-cli powers install ./powers/payday-replay`. I did not use any other power.

## Sessions

| Session | What Kiro did | Transcript |
| --- | --- | --- |
| 1 | spec review, five gaps, tasks 13 to 15 | [session-1](evidence/kiro-sessions/session-1-spec-review.md) |
| 2 | tasks 13 and 14 | [session-2](evidence/kiro-sessions/session-2-tasks-13-14.md) |
| 3 | the Kiro Crew app, spec first, in its own repo | [crew session 3](https://github.com/ALENZACODES/payday-replay-crew/blob/kiroween-submission-2026-12-04-b19/evidence/kiro-session-3.md) |
| 4 | hook exit fix, strict cent parsing, save file loader, oracle, tasks 16 to 25 | [session-4](evidence/kiro-sessions/session-4-python-fixes.md) |
| 5 | Bugfix Spec untrusted-save-files | [session-5](evidence/kiro-sessions/session-5-bugfix-spec.md) |
| crew 2 | Crew repo stands alone, engine re-synced | [crew session 2](https://github.com/ALENZACODES/payday-replay-crew/blob/kiroween-submission-2026-12-04-b19/evidence/kiro-session-crew-2.md) |
| 6 | tasks 20 to 32: phone layout, keyboard, axe, no stale results | [session-6](evidence/kiro-sessions/session-6-interface.md) |
| 7 | payday stress test and a minimum cash buffer, requirements 8 and 9, tasks 57 to 65 | [session-7](evidence/kiro-sessions/session-7-stress-test-and-cushion.md) |
| 8 | build 14 versioning, sample load warning, ending balances, axe in seven states, widths and zoom, tasks 66 to 73 | [session-8](evidence/kiro-sessions/session-8-interface-checks.md) |
| 9 | deep links (requirement 10), the cushion line on the chart, aria-invalid and a red outline on invalid fields, the RETRY warning at the top, tasks 74 to 82, spec first and tests failing first | [session-9](evidence/kiro-sessions/session-9-deep-links-and-cushion-line.md) |
| 10 | score amounts on one line at 320 and 360 px, Ghost Mode buttons and chart labels at 320 px, the NO SAFE REPLAY caption, Ghost Mode copy, bigger SAFE and SHORT, the build 15 stamp on every file, tasks 83 to 89 | [session-10](evidence/kiro-sessions/session-10-narrow-widths-and-build-15.md) |
| 11 | skip link hidden on deep links, verdict scrolled into view, deep links keep the save slot, four-digit amounts, D30, cushion before REPLAY, cushion caption, invalid-field focus, evidence dialog, tab order, Build 16 stamps, custom agent payday-reviewer, tasks 90 to 102 | [session-11](evidence/kiro-sessions/session-11-reviewer-fixes-and-build-16.md) |
| 12 | COPY SHARE LINK, optional calendar dates, QIF import, tasks 103 to 107, ran with the payday-reviewer agent | [session-12](evidence/kiro-sessions/session-12-share-dates-and-qif.md) |
| 13 | judges page tables are focusable with no empty headers, hero screenshots show the verdict and REPLAY LOW, axe 0 on the judges page, tasks 108 to 113, ran with the payday-reviewer agent | [session-13](evidence/kiro-sessions/session-13-judges-page-and-screenshots.md) |
| 14 | controls row wraps at every width, the verdict stays in view at 320 px, deep links hold the save slot until you choose, share links name the right month, padded Quicken dates in QIF files, unique judges page regions, a layout hook, ran with the payday-reviewer agent | [session-14](evidence/kiro-sessions/session-14-review-fixes.md) |
| 15 | EXTRA LIFE (the smallest fix when no schedule works) and HAUNT ALL (every combination of late paychecks), own spec folder, in parallel | [session-15](evidence/kiro-sessions/session-15-extra-life-and-haunt-all.md) |
| 16 | an answer-first headline and a transport bar that plays the month day by day, own spec folder, in parallel | [session-16](evidence/kiro-sessions/session-16-headline-and-transport.md) |
| 17 | EXPORT dialog: a link that carries your own month, QIF export, a printed register, SAVE TO FLOPPY (a real FAT12 disk image) and a month built from a bank file, own spec folder, in parallel | [session-17](evidence/kiro-sessions/session-17-files-in-and-out.md) |
| 18 | the engine as an MCP server, a read-only auditor agent and a Kiro power, own spec folder, in parallel | [session-18](evidence/kiro-sessions/session-18-mcp-auditor-power.md) |
| 19 | a custom safety cushion up to $1,000, SAVE PLAN (the moves as a text file), 1986 DEMO (an old Quicken file becomes a replayed month in one press), focus never hidden under the sticky bar, tasks 123 to 128 | [session-19](evidence/kiro-sessions/session-19-cushion-plan-1986-demo.md) |
| 20 | pixel icons for EXTRA LIFE and HAUNT ALL where the font had no glyph, GOT IT clear of the sticky bar on phones, tasks 129 to 132, run side by side with session 19 | [session-20](evidence/kiro-sessions/session-20-icons-and-sticky-bar.md) |

A session by session map of requirements, commits, files and the failing-before and passing-after tests is in [`evidence/kiro-evidence-matrix.md`](evidence/kiro-evidence-matrix.md). Session 6 is marked mixed: Kiro reached the free plan limit mid-session, and the last smoke and copy fixes in that commit were finished outside Kiro. Since Build 15 the share count leaves that commit out of Kiro's lines.

## How to verify

Each check is one command, run from the repository root (or the Crew repository where noted). None of them needs a Kiro account.

| What | Command |
| --- | --- |
| pytest (452 tests) | `python -m pytest -q` |
| Sample month numbers | `python scripts/check_sample.py` |
| Kiro share recount | `python scripts/kiro_share.py 93f010c` |
| Browser smoke, widths, zoom and axe | `python scripts/smoke_test.py` |
| Crew tests (58 next to this repo; 57 passed and 1 skipped alone) | `python -m pytest -q` in `payday-replay-crew` |
| Crew verification bundle and engine hashes | `python scripts/verify_bundle.py` in `payday-replay-crew` |
| Release report (commits, CI, live hashes, judges links) | `python scripts/release_report.py kiroween-submission-2026-12-04-b19 --version 18` |
