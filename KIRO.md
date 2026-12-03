# How Payday Replay uses Kiro

Payday Replay was built spec first. The `.kiro` folder at the root of this repo is the plan the code follows, and the commit history shows the order: the spec, steering and hooks were committed before any application code.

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
| `spec-task-verification.json` | `PostTaskExecution` | runs `scripts/hook-check.sh` |
| `requirement-coverage-review.json` | `Stop` | asks the agent to check its changes against `requirements.md` |

`scripts/hook-check.sh` runs the full test suite and `scripts/check_sample.py`, which fails unless the sample month still shows -$85.00, -$130.00, $65.00 and $470.00. Each run appends its real output with a timestamp to `evidence/hook-runs.log`.

## What the workflow caught

The first full test run had three failures. All three were wrong expectations in the tests, and each one came straight from a rule in the spec. The details are in `evidence/development-log.md`. The short version: the bills first rule makes day 8 a short day, moving a purchase that only shifts the low does not count as an improvement, and when two plans tie the id order decides. The tests were corrected to state those rules directly.
