# How Payday Replay uses Kiro

**Honest summary.** Tasks 1 to 12 (the engine, the 40 first tests and the first interface) were written by hand against the spec on the afternoon of Dec 3 2026, before Kiro CLI was set up on this machine. From then on Kiro did the work: seven headless Kiro CLI 3.8.1 sessions reviewed the spec, wrote a Bugfix Spec, and built tasks 13 to 32, about 750 changed lines of app, engine and script code and 46 new tests, plus the separate [Kiro Crew app](https://github.com/ALENZACODES/payday-replay-crew). Every prompt and transcript is in [`evidence/kiro-sessions/`](evidence/kiro-sessions/). Session 6 stopped when the Kiro free plan hit its monthly limit; what was finished by hand after that is listed at the end of [`tasks.md`](.kiro/specs/payday-replay/tasks.md).

## The moment Kiro surprised me

In session 1 Kiro told me two of my hook trigger names were wrong and rewrote them. I tested it instead of trusting it. A scratch workspace with one probe hook per candidate name showed Kiro 3.8.1 fires `PostFileSave`, `PostFileCreate` and `Stop`, and never fires Kiro's suggested `FileSave` or `AgentStop`. Reading the trigger list in the installed agent showed my own `PostTaskExecution` was wrong too: the real name is `PostTaskExec`. So Kiro was wrong about two names and right that something was off. The probe and the fix are in [`hook-trigger-check.md`](evidence/kiro-sessions/hook-trigger-check.md) and commit [bc4e4a4](https://github.com/ALENZACODES/payday-replay/commit/bc4e4a4b66bd5da552be3f30a363db7ad8105ba9). After the fix, the save hook fired on its own 18 times across sessions 2, 4, 5 and 6 ([`hook-runs.log`](evidence/hook-runs.log), entries tagged `financial-agent-save`).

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

* **Feature spec tasks.** Session 4 turned a review's fix list into requirements and tasks 16 to 25 before touching code, then built the Python ones. Session 6 edited requirement 1.2 (the exact amount grammar) and added 1.7 (the Type column decides the sign) before building tasks 20 to 32.
* **Bugfix Spec.** Session 5 ran with `--mode spec` and Kiro's bugfix workflow subagent wrote [`.kiro/specs/untrusted-save-files/`](.kiro/specs/untrusted-save-files/): `bugfix.md` with current, expected and unchanged behaviour, `design.md` with the root cause by line, and `tasks.md` starting with tests that reproduce the bug. It then fixed HTML injection through descriptions and a wrong save file wiping the register.

An external reviewer's scratch patch for several of these fixes was given to Kiro as a reference answer key in sessions 5 and 6. It was not applied; Kiro wrote its own code, and the session 5 summary lists where it differs (for example it kept its own $10,000,000 cap instead of the patch's).

## Steering that mattered

`.kiro/steering/` has six files. `product.md`, `tech.md` and `structure.md` are always included. `financial-correctness.md` loads for Python and tests (`fileMatch`) and holds the integer cents rule, the posting order and the authorized day rule; it is why every Kiro session checked "money is integer cents" and "optimizer uses only alt_day" in its closing review. `visual-design.md` loads for web files and holds the palette (with every shade used in the code), the fonts and the contrast target. `release-review.md` is a manual checklist.

## Hooks

| Hook | Trigger | Action | Fired by Kiro? |
| --- | --- | --- | --- |
| `financial-regression.json` | `PostFileSave` on `docs/py/*.py` or `tests/*.py` | `scripts/hook-check.sh` | yes, 18 times |
| `requirement-coverage-review.json` | `Stop` | agent checks its changes against `requirements.md` | yes, it closes sessions 2, 4 and 5 |
| `spec-task-verification.json` | `PostTaskExec` | `scripts/hook-check.sh` | no: this fires from the Kiro IDE task runner, and these sessions ran in the CLI |

`scripts/hook-check.sh` runs the tests and `scripts/check_sample.py`, and exits 1 if either fails (session 4 fixed a bug where a sample regression passed silently). The first two entries in `hook-runs.log` (15:00 and 15:04) were run by hand before the hooks were wired up, and the last one is tagged `manual-after-session-6`.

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
