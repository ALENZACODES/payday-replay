# Design: Extra Life and Haunt All

Two new pure-Python modules beside the engine, each with a JSON wrapper that never raises, like `api.run`.

`rescue.rescue(data: dict) -> dict` parses with `model.parse_scenario`, runs `optimizer.replay`, and when it is infeasible builds candidates with `dataclasses.replace` (the bill's `day` changed), calling `optimizer.replay` on each. Result keys: `ok`, `needed`, `found`, `stopped_early`, `simulations`, `max_shift` (14), and when found `suggestion` with `id`, `label`, `amount`, `amount_text`, `from_day`, `to_day`, `days_later`, `worst_after`, `worst_after_text`, `can_try`. `rescue.run_rescue(text: str) -> str` wraps it.

`odds.haunt(data: dict) -> dict` returns `ok`, `offered`, `paychecks`, `combinations`, `as_entered_safe`, `replay_safe` (null when Replay has no moves), `bar_text`, and `worst` with `delays` (label and days for each paycheck), `worst` and `worst_text`. It shifts each delayable paycheck's day itself and calls `engine.simulate` with delay 0, so the engine's own rule for deposits past the horizon applies. `odds.run_haunt(text: str) -> str` wraps it.

The browser module `docs/extra-life.js` listens for `payday:refresh` on `document`, reads `window.__payday.state`, gets the Python modules with `state.py.pyimport("rescue")` and `state.py.pyimport("odds")`, and draws two blocks it creates itself: one appended inside `#result`, one after `#stress-max`. It counts paychecks that can be late with the rule `renderChart()` in `docs/app.js` already uses for the Ghost label (kind `income` and `delayable` not false), so the button and the chart never disagree. It does no money arithmetic; every amount it shows is text from Python. TRY IT makes the same edits a person would, through the register's own handlers, so no new code path writes the month: in the row `#rows tr[data-id="<id>"]` it sets the Type select (`[data-f="kind"]`) to `flexible` and fires `change`, finds the row again (the register may redraw it), types the day into the Move to field (`[data-f="alt_day"]`) and fires `input` and `change`, then clicks `#btn-replay`. It never calls `window.__payday.load`, which would reset the month.

## Correctness properties
- EL-1 (oracle): for any valid month, `rescue` returns exactly the candidate a brute-force oracle picks by enumerating every (bill, shift) pair and applying criterion 1.3. Validates 1.2, 1.3.
- EL-2 (the suggestion works): whenever `rescue` finds a suggestion with `can_try`, marking that bill flexible with that alternative day and calling `api.analyze` gives the verdict REPLAY CLEAR. Validates 1.6.
- EL-3 (purity): the input dictionary is unchanged after `rescue` and after `haunt`. Validates 1.8, 2.4.
- HA-1 (counting): `combinations == 6 ** paychecks`, `0 <= as_entered_safe <= combinations`, and both safe counts never rise when the cushion rises. Validates 2.2.
- HA-2 (agreement with the engine): for a month with exactly two delayable paychecks, the count equals a brute-force loop over the 36 pairs using `engine.simulate`. Validates 2.2, 2.4.

## Notes added this session
- `rescue` never mutates the input dict or the parsed `Scenario`: candidate scenarios are built with `dataclasses.replace`, which returns a new frozen `Scenario` and a new transactions tuple, leaving the original untouched. `haunt` likewise builds a fresh transactions tuple per combination with `dataclasses.replace` on the delayed paychecks.
- The suggestion's `worst_after` is the Replay worst balance of the winning candidate (the same `rep.worst` the optimizer reports), so it already respects the bar: when a cushion is set the candidate is only feasible if `worst_after >= buffer`.
- `can_try` is false when the month already has `model.MAX_FLEXIBLE` flexible purchases, because TRY IT would add one more flexible entry and the register would reject it.
- For Haunt All the "bar" is the scenario buffer in cents (zero when unset); `bar_text` is `model.fmt(buffer)`. The worst combination is the one with the lowest `min` balance across its single on-time timeline (each combination fixes the paycheck days, so there is no separate ghost timeline inside a combination).
- `offered` is true only for 2, 3 or 4 delayable paychecks; with 0, 1, 5 or more it is false and the browser hides the button. `combinations` is still reported as `6 ** paychecks` for the offered range.
- Both modules import `model`, `engine` and `optimizer` from the same `docs/py` directory that the browser puts on `sys.path`; they add no third-party dependency and use only the Python standard library.
