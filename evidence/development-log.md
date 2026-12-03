# Development log

Real notes from building Payday Replay, in order. Times are Eastern (Toronto).

## Dec 3, 2026

**Spec first.** Wrote `requirements.md`, `design.md` and `tasks.md` under `.kiro/specs/payday-replay/` and the steering files before any code. The key decisions were settled in the spec: integer cents, outflows before inflows on the same day, one authorized alternative day per flexible expense, and an exact search capped at 10 flexible expenses (1,024 schedules).

**Tasks 2 to 8.** Built `model.py`, `engine.py`, `optimizer.py` and `api.py`, then the unit tests and the Hypothesis property tests. The first full run had 3 failures, and all three were wrong expectations in my tests, not engine bugs. Each one taught me something about the rules in the spec:

1. Shortfall days in the sample month are 4, not 2. Under the outflows first rule, day 8 is still short in the morning because the paycheck posts after that day's bills. Days 5, 6 and 7 stay below zero because nothing posts on day 6. The test now says so.
2. In the impossible case, moving the flexible expense does not raise the worst balance because it only shifts the same low to a later day. The closest option is to change nothing, which the ranking rule already picks.
3. In the tie break case, no single move is enough. Two pairs reach the same $10 low with the same 10 days of shifting, so the deterministic id order decides. The test now checks that rule directly.

After those fixes the suite passed: 40 tests, including 250 generated scenarios checked against an independent brute force oracle. The hook script output is in `hook-runs.log`.

**Tasks 9 to 11.** Built the interface in `docs/` with no framework: boot screen, register editor, Ghost Mode delay buttons, a stepped pixel chart drawn as SVG, score cards, Rewind and Replay, save files and the opt in browser save slot. All sprites come from character grids in `scripts/make_assets.py`. Money math stays in Python; `app.js` only formats cents for display.

**Task 12.** `scripts/smoke_test.py` drives a real headless Chrome: it boots Pyodide 0.27.7 (Python 3.12.7), checks the sample scores, presses Replay, checks both moves and the proof line, then Rewind and Ghost off. It passed on the first browser run.

**Kiro sessions, Dec 3 afternoon.** Signed Kiro CLI in with a Builder ID and ran two headless sessions on the repo, then checked the hook trigger names with a live probe. Details and transcripts are in `kiro-sessions/`. After session 2 I bumped the cache key on the Python module fetch in `app.js` from `v=1` to `v=2` so browsers pick up the new `api.py`.
