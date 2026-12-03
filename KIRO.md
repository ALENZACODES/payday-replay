# How Payday Replay uses Kiro

Payday Replay was built spec first. The `.kiro` folder at the root of this repo is the plan the code follows, and the commit history shows the order: the spec, steering and hooks were committed before any application code. After the first release I ran Kiro CLI 3.8.1 (free tier, headless `kiro-cli chat --no-interactive`) on the repo to review the spec against the code and to build the next open tasks. The full prompts and transcripts are in [`evidence/kiro-sessions/`](evidence/kiro-sessions/).

## Specs

`.kiro/specs/payday-replay/` holds the three spec files.

* `requirements.md` has six requirement groups with EARS style acceptance criteria: exact accounting, Ghost Mode, the Replay optimizer, validation, save files and the retro interface.
* `design.md` fixes the architecture, the JSON contract, the algorithms and seven correctness properties.
* `tasks.md` breaks the build into twelve tasks, each tied to the requirements it covers.

Settling the money rules in the spec before writing code mattered most. Three questions could have produced quietly wrong answers, and the spec answers each one:

1. **Same day order.** If rent and a paycheck land on the same day, which posts first? Requirement 1.3 says bills first. It is the cautious choice, and it is why the sample month shows day 8 as a short day.
2. **What can move.** Requirement 3.1 limits the optimizer to purchases the user marked flexible, and only to the one day they allowed. That keeps advice honest and keeps the search exact.
3. **Late deposits at the end of the month.** Requirement 2.3 says a paycheck pushed past the last day is left out and reported, not silently counted.

## Property based tests

The seven correctness properties in `design.md` map one to one onto `tests/test_properties.py`. Hypothesis generates 250 random months per property test and checks:

1. money is conserved,
2. each daily low is at or below that day's closing balance,
3. fixed bills and paychecks never move,
4. flexible purchases only move to their allowed day,
5. a plan marked safe stays at or above zero in every timeline,
6. no safe plan with fewer changes exists, checked against a separate brute force oracle,
7. the ending balance does not change when nothing leaves the window.

## Steering

`.kiro/steering/` keeps the rules in front of every change.

* `product.md`, `tech.md` and `structure.md` are always included.
* `financial-correctness.md` loads only for Python files and tests (`fileMatch`). It holds the integer cents rule, the posting order and the authorized day rule.
* `visual-design.md` loads only for the web files. It holds the exact palette, the font sizes, the contrast target and the original art rule.
* `release-review.md` is a manual checklist for release.

## Hooks

`.kiro/hooks/` has three hooks in the v1 JSON format.

| Hook | Trigger | Action |
| --- | --- | --- |
| `financial-regression.json` | `PostFileSave` on `docs/py/*.py` or `tests/*.py` | runs `scripts/hook-check.sh` |
| `spec-task-verification.json` | `PostTaskExec` | runs `scripts/hook-check.sh` |
| `requirement-coverage-review.json` | `Stop` | asks the agent to check its changes against `requirements.md` |

`scripts/hook-check.sh` runs the full test suite and `scripts/check_sample.py`, which fails unless the sample month still shows -$85.00, -$130.00, $65.00 and $470.00. Each run appends its real output with a timestamp to `evidence/hook-runs.log`.

## What the workflow caught

The first full test run had three failures. All three were wrong expectations in the tests, and each one came straight from a rule in the spec. The details are in `evidence/development-log.md`. The short version: the bills first rule makes day 8 a short day, moving a purchase that only shifts the low does not count as an improvement, and when two plans tie the id order decides. The tests were corrected to state those rules directly.

## Kiro sessions on this repo

**Session 1: spec review** ([transcript](evidence/kiro-sessions/session-1-spec-review.md)). Kiro read the spec, steering, code and tests and listed the gaps between them. It found that requirement 2.3 promised to report deposits pushed past the last day, but nothing in the interface showed them; that the rule for which timelines count was never defined; that the code had a tie break for the closest option that the spec never stated; that property 7 was worded more strongly than the test actually checks; and that requirement 4.3 (no flexible deposits) had no test. It tightened requirements 1.3, 3.2 and 3.5, added requirement 2.5, corrected property 7, added two tests and opened tasks 13, 14 and 15.

**Hook check** ([notes](evidence/kiro-sessions/hook-trigger-check.md)). In session 1 Kiro also claimed `PostFileSave` and `Stop` were invalid trigger names and changed them. I tested that instead of trusting it: a scratch workspace with one probe hook per candidate name showed Kiro fires `PostFileSave`, `PostFileCreate` and `Stop`, and never fires `FileSave` or `AgentStop`. The task trigger name comes from the trigger list inside the installed Kiro agent, which has `PostTaskExec` and not `PostTaskExecution`. So two of Kiro's edits were reverted and my own original `PostTaskExecution` was wrong and is now `PostTaskExec`.

**Session 2: tasks 13 and 14** ([transcript](evidence/kiro-sessions/session-2-tasks-13-14.md)). With the corrected hooks in place, Kiro built task 13: `api.py` now returns the labels of deposits a ghost delay pushes past the last day, and the result panel names them. It built task 14: a test that a save file with a wrong stored replay still produces fresh numbers, and a browser step in `scripts/smoke_test.py` that loads a save file through the file input. It also fixed a wrong comment in one of its own session 1 tests. The `PostFileSave` hook fired on its own after each Python save and logged real runs to [`evidence/hook-runs.log`](evidence/hook-runs.log) (entries tagged `financial-agent-save`), and the `Stop` hook made Kiro finish with a requirement coverage review, which pointed out that the new interface note still has no browser assertion. That is task 15, left open.

The suite went from 40 to 45 tests, all passing, and the browser smoke test passes with the new save file step.

**Session 3: a Kiro Crew app** ([repo](https://github.com/ALENZACODES/payday-replay-crew), [transcript](https://github.com/ALENZACODES/payday-replay-crew/blob/main/evidence/kiro-session-3.md)). In a new, separate repo Kiro wrote its own spec and steering first, then built Payday Replay Crew: an `app.json` manifest, a payday coach agent, a replay skill with a standard library command line tool that runs this repo's engine (the four modules are byte for byte copies of `docs/py`), and a Cmd+K command that opens a chat to check a month. It wrote 46 tests, including checks of `app.json` against the documented Crew manifest rules. I have not installed it into a running Crew gateway; the manifest is checked by those tests only.
