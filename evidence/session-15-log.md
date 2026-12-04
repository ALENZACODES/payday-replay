# Session 15 (lane 2): Extra Life and Haunt All

Two advisory add-ons that sit beside the engine. Neither changes the month by itself.

- **Extra Life** (Requirement 1): when Replay says NO SAFE REPLAY, it finds the single fixed
  bill that, moved 1 to 14 days later, makes Replay feasible with the fewest days moved, and
  offers TRY IT to apply it.
- **Haunt All** (Requirement 2): for a month with two, three or four paychecks that can be
  late, it counts the late-payday combinations (36, 216 or 1,296) whose lowest balance stays
  at or above the bar.

## Order of work (spec first, tests first)
1. Wrote `.kiro/specs/extra-life/{requirements,design,tasks}.md` (the content given, plus
   design notes) before any code.
2. Wrote `tests/test_rescue.py` and `tests/test_odds.py`, ran `python3 -m pytest -q` with no
   implementation. The run failed at collection (`ModuleNotFoundError: rescue` / `odds`),
   saved to `evidence/session-15-first-run.txt`.
3. Implemented part A (`docs/py/rescue.py`), got its tests green, then the browser side
   (`docs/extra-life.js`, `docs/extra-life.css`, the five app.js edits,
   `scripts/smoke_extra_life.py`). Then part B (`docs/py/odds.py` and the Haunt All block).
4. Verified: `pytest -q`, `scripts/check_sample.py`, `scripts/smoke_test.py` (unchanged) and
   `scripts/smoke_extra_life.py` all pass.

## Money correctness
All money is integer cents. `rescue` and `odds` import `model.fmt` for every text amount and
never touch floats. `rescue` builds candidate scenarios with `dataclasses.replace`, so the
input dict and the parsed `Scenario` are left untouched (checked by `test_input_is_not_changed`
and the EL-3 purity note). The browser does no money math: every amount it shows is text from
Python. TRY IT edits the register through its own handlers (the Type select and Move to field),
so no new code path writes the month.

## Protected files
`docs/py/model.py`, `engine.py`, `optimizer.py` and `api.py` are byte-for-byte unchanged. Their
sha256 before and after this session:

```
f13ef627308c40a0ea5c3968afc2157c1b85414cbcbff4f6042cbab5a7dcfdeb  docs/py/model.py
5df0aeb9bd7ea861096c3b0c0cccab152f44144f2d9da3b2ed3b748fbdec8053  docs/py/engine.py
9a27fb2c9616e1591125456f730f829ae05d966c1df54fa74a53aad6ba0244fc  docs/py/optimizer.py
4e418d948a55a3c71684fa8aa4a8a3a8d85ea2b5c69c21dd7bf1f39e9b7d4431  docs/py/api.py
```

`docs/app.js` changed only in the five places listed under APP.JS EDITS (the PY_FILES array,
the extra-life.js import, `state.py` in loadPython, and two `payday:refresh` dispatches in
refresh). `scripts/smoke_test.py` and every existing test file are unchanged;
`tests/test_build_version.py` still passes. Every `?v=16` stamp and b16 link is intact.
`evidence/hook-runs.log` carries only the automatic entries its hook appended during this
session; I did not hand-edit it.

## What failed first
- pytest: collection error, `No module named 'rescue'` and `No module named 'odds'` (the
  tests-first baseline, in `evidence/session-15-first-run.txt`).
- During smoke build-out: the Extra Life sentence first showed the bill amount `-$45.00` where
  it should show the lowest balance after Replay. Fixed by using `worst_after_text` (not
  `amount_text`) in the "Lowest balance would be ..." clause.
- During smoke build-out: a deep link (`?delay=3&replay=1`) auto-advances the boot screen, so
  `#start` stays hidden and clicking it timed out. Fixed with a `ready()` helper that clicks
  PRESS START only on a plain `#fast` page.

## Final results
- `python3 -m pytest -q`: 377 passed (359 before, 18 new across test_rescue.py and
  test_odds.py, including four Hypothesis properties at 150 examples each).
- `python3 scripts/check_sample.py`: sample numbers unchanged (on -$85.00, ghost -$130.00,
  replay $65.00, ending $470.00, REPLAY CLEAR).
- `python3 scripts/smoke_test.py`: passed unchanged.
- `python3 scripts/smoke_extra_life.py`: all Extra Life and Haunt All checks passed; axe 0
  with both the Extra Life and the Haunt All sentence on screen.

## Hypothesis counterexamples
None. Every property (EL-1 oracle match, EL-2 suggestion makes Replay clear, HA-1 counts never
rise with the cushion) passed on the first green run and every run after.
