# Requirements Document: Extra Life and Haunt All

## Introduction
Replay only moves purchases the person marked flexible. When that is not enough it says NO SAFE REPLAY and stops. Extra Life answers the next question, which single bill to ask about, and Haunt All measures how many late-payday combinations a month with several paychecks survives. Both are advisory: neither changes the month by itself.

## Glossary
- Fixed bill: an entry of kind `fixed` with a negative amount.
- Bar: the safety cushion when one is set, otherwise zero.
- Rescue: one fixed bill moved to a later day that makes Replay feasible.

## Requirement 1: Extra Life
### Acceptance Criteria
1. WHEN the result on screen is a REPLAY result whose verdict is NO SAFE REPLAY THE Interface SHALL show an EXTRA LIFE button inside the result box; for every other verdict, and before REPLAY is pressed, it SHALL NOT show it.
2. WHEN the person presses EXTRA LIFE THE Rescue search SHALL consider every fixed bill moved 1 to 14 days later, never past the last day of the month, one bill at a time, and for each candidate SHALL run the existing Replay search unchanged (every flexible purchase, every timeline, the chosen bar).
3. THE Rescue search SHALL return the candidate that makes Replay feasible with the fewest days moved. Ties SHALL go to the higher worst balance after Replay, then the smaller bill amount, then the earlier original day, then the earlier position in the register.
4. THE Rescue search SHALL try shifts in increasing order and stop at the first shift with a feasible candidate. IT SHALL count schedule simulations (the Replay search's own `checked` count, summed over candidates) and, once 20,000 have run, SHALL stop before the next candidate and report `stopped_early` with no suggestion.
5. WHEN a rescue exists THE Interface SHALL say "EXTRA LIFE: one bill you marked fixed would save this month. <label>: day A to day B (N days later). Lowest balance would be <amount>. Replay did not move it because you did not allow it." and SHALL offer a TRY IT button. WHEN "Month starts on" is set THE day numbers SHALL carry calendar dates through the existing `dayLabel` helper.
6. WHEN the person presses TRY IT THE Interface SHALL mark that bill flexible with that alternative day in the register, run REPLAY, and the verdict SHALL be REPLAY CLEAR. IF the month already holds the maximum number of flexible purchases THEN THE Interface SHALL NOT offer TRY IT and SHALL end the sentence with "Change that date in the register to try it."
7. IF no single fixed bill saves the month THEN THE Interface SHALL say "NO EXTRA LIFE: no single fixed bill, moved up to 14 days later, saves this month." IF the search stopped early THEN THE Interface SHALL say "EXTRA LIFE stopped: this month has too many combinations to search here."
8. THE Rescue search SHALL NOT change its input, SHALL keep all money in integer cents, SHALL return every amount both as cents and as text formatted by `model.fmt`, and SHALL live in `docs/py/rescue.py`. `model.py`, `engine.py`, `optimizer.py` and `api.py` SHALL NOT change.
9. WHEN the month is edited, the Ghost Mode delay or cushion changes, or REWIND is pressed THE Interface SHALL remove the Extra Life sentence, so it never describes a month that is no longer on screen.

## Requirement 2: Haunt All
### Acceptance Criteria
1. WHEN the month has two, three or four paychecks that can be late THE Interface SHALL show a HAUNT ALL button under the payday stress test; with fewer or more it SHALL NOT.
2. WHEN the person presses HAUNT ALL THE Odds count SHALL delay each such paycheck independently by 0 to 5 days, simulate every combination (36, 216 or 1,296), and count the combinations in which the lowest balance stays at or above the bar, once for the month as entered and once with the moves of the current Replay result when it has any.
3. THE Interface SHALL say "HAUNT ALL: N late-payday combinations. As entered the month holds in X of N. With the Replay moves it holds in Y of N." (the last sentence only when Replay has moves) and SHALL name the worst combination and its lowest balance.
4. THE Odds count SHALL be exact (no sampling, no randomness), SHALL treat a paycheck pushed past the last day exactly as the engine does, SHALL NOT change its input, and SHALL live in `docs/py/odds.py`.

## Design notes added this session
- The rescue tie-break order in 1.3 is implemented as a lexicographic sort key `(days_later, -worst_after, bill_amount_cents_abs, original_day, register_index)`. Because `days_later` is the primary key and the search stops at the first feasible shift, only candidates that share the minimum shift ever compete on the later keys.
- "Fewest days moved" counts calendar days later, so a bill due on day 9 moved to day 12 has `days_later = 3`.
- The 20,000 simulation budget is checked after each candidate's Replay run by accumulating `schedules_checked`; the search stops before starting a candidate once the running total has reached 20,000.
- Haunt All counts paychecks that "can be late" with the same rule the Ghost chart label uses: kind `income` and `delayable` not false.
