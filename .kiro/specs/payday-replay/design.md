# Design Document

## Overview

Payday Replay is a static site in `docs/` served by GitHub Pages. Python modules in `docs/py/` hold all financial logic. The browser loads a pinned Pyodide release, copies the Python modules into the Pyodide file system and calls one JSON function. JavaScript only draws the interface and never does money math.

## Architecture

```mermaid
flowchart LR
  UI[index.html + app.js] -->|scenario JSON| API[api.py run]
  API --> M[model.py validate]
  M --> E[engine.py simulate]
  M --> O[optimizer.py replay]
  O --> E
  API -->|result JSON| UI
  UI --> S[Save file / browser slot]
```

## Components

| Module | Responsibility |
| --- | --- |
| `model.py` | Frozen dataclasses, dollar to cent parsing, validation |
| `engine.py` | Day by day simulation, outflows before inflows, ghost delay, and the running balance after each entry (outside Kiro) |
| `optimizer.py` | Exhaustive search over authorized schedules and ranking |
| `api.py` | JSON in, JSON out, error list on invalid input |
| `app.js` | Register editor, chart, controls, save files |
| `audio.js` | Web Audio sound effects and a quiet loop (built outside Kiro) |
| `bills.js` | IMPORT BILLS dialog: reads CSV, PDF and pictures in the browser (built outside Kiro) |
| `bills.py` | Finds recurring bills in CSV text or statement text lines, with a sign choice, a date format choice and no merging of different bills (built outside Kiro) |

## Data contract

Input scenario:

```json
{
  "name": "Student month",
  "start_balance": "540.00",
  "horizon_days": 30,
  "ghost_delay_days": 2,
  "transactions": [
    {"id": "pay", "label": "Paycheck", "amount": "600.00", "day": 8, "kind": "income", "delayable": true},
    {"id": "phones", "label": "Headphones", "amount": "-95.00", "day": 3, "kind": "flexible", "alt_day": 11}
  ]
}
```

Output: `ok`, `errors`, `baseline` (on time and ghost timelines), `replay` (feasible flag, schedules checked, moves, replayed timelines, ending balances).

## Algorithms

**Simulation.** Bucket transactions by day. For each day d from 1 to the horizon: balance plus outflows of d gives the daily low, then plus inflows of d gives the end of day balance. Worst balance is the minimum of the start balance and all daily lows.

**Ghost.** Copy the register, add the delay to every delayable deposit. Deposits pushed past the horizon are listed in `outside_window` and do not post.

**Replay.** For k flexible expenses, enumerate all 2^k bitmasks with `itertools.product`. For each, apply moves and simulate every selected timeline. Rank key: `(changes, -min_worst, total_shift, moved_ids)`. Exact, deterministic, at most 1,024 schedules times 2 timelines times 60 days.

## Design decisions

1. Integer cents everywhere. Floats never touch money.
2. Outflows before inflows on the same day. This is the conservative choice; a bill can clear before a deposit.
3. One alternative day per flexible expense. It keeps the search exact and the advice easy to follow.
4. Python in the browser. Judges can run it with a link; there is no server to pay for.
5. Deposits never move in the optimizer. The optimizer enumerates schedules over flexible expenses only. Delayable deposits shift in Ghost Mode (the Engine adds the ghost delay to their posting day), but no replay schedule ever changes a deposit's day.
6. Strict dollar parsing. Only plain amounts are accepted (optional sign, optional leading $, correct thousands grouping, up to two decimal places). Scientific notation, misplaced commas and embedded symbols are rejected. Any single amount above $10,000,000.00 is also rejected to stay within JavaScript's safe integer range.
7. The buffer is one number, `min_buffer`, carried as `buffer_cents` on the scenario. "Safe" means worst balance at or above the buffer, so the whole feasibility test is one comparison changed from `>= 0` to `>= buffer_cents`. With the default buffer of 0 the comparison is identical to before, so every existing result is byte for byte unchanged. The buffer is saved only when it is not 0, so old save files stay byte-identical.
8. The stress test is a read-only loop over delays 0 to 5. It builds a throwaway copy of the scenario with the ghost delay set to each value and calls the same `replay`, so there is one code path for money math and the user's scenario is never mutated.

## Payday stress test

`api.stress_test(data)` validates the scenario once, then for each delay in 0..5 it makes a copy of the scenario with `ghost_delay` set to that delay (delay 0 means the on time timeline only) and runs `optimizer.replay` on the copy. Each row carries `delay`, `safe` (the replay is feasible against the buffer), `changes`, `worst`, `moves` (labels only) and `outside_window_labels` (deposits the delay pushed past the horizon, named). `max_survivable_delay` is the largest `d` such that rows 0..d are all safe, or `null` when delay 0 is not safe. The loop never touches the input scenario; it reads values and constructs new `Scenario` copies. Income marked not delayable never shifts, because the engine already honors the `delayable` flag when it applies a delay.

`api.run_stress(text)` is the browser wrapper: JSON in, JSON text out, never raises, same shape as `api.run`.

Validates: Requirements 8.1 to 8.7.

## Minimum cash buffer

`model.parse_scenario` reads `min_buffer` (dollars) with the same `to_cents` grammar as `start_balance`, requires 0 to 1000.00, defaults to 0, and stores it as `buffer_cents` on the `Scenario`. `optimizer.replay` compares each schedule's worst balance against `sc.buffer_cents` instead of 0 when deciding feasibility and when counting days below the line; with a buffer of 0 the comparison and the day counts are identical to before.

When no schedule is feasible, `api.analyze` adds a `shortfall` dict for the closest option: `lowest` (the closest option's worst balance across the timelines on screen), `first_day` (the first day its balance drops below the buffer on any on-screen timeline), `days` (days below the buffer on its worst timeline), `cash_needed` (`buffer_cents - lowest`, never negative) and `buffer` (the buffer in cents). The message names the buffer. The shortfall text is informational and names no borrowing product.

The save file round-trips `min_buffer`, written only when it is not 0 so files saved before this change stay byte-identical.

Validates: Requirements 9.1 to 9.5.


## Correctness properties

1. **Conservation.** Ending balance equals start plus the sum of all posted amounts.
   Validates: Requirements 1.1, 1.3, 1.5. Test: `tests/test_properties.py::test_conservation_and_ordering` (assert marked `# property 1`).
2. **Ordering.** Every daily low is at most the end of day balance of that day.
   Validates: Requirements 1.3, 1.4. Test: `tests/test_properties.py::test_conservation_and_ordering` (assert marked `# property 2`).
3. **Fixed stays fixed.** No replay moves a fixed expense or any deposit.
   Validates: Requirements 3.1, 3.6, 3.8. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 3`).
4. **Authorized only.** Every move goes to the user's alternative day and nowhere else.
   Validates: Requirements 3.1. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 4`).
5. **Feasible means safe.** A feasible replay has worst balance at or above zero in every timeline.
   Validates: Requirements 3.2, 3.3. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 5`).
6. **Minimality.** No feasible schedule exists with fewer changes than the one returned (checked against an independent brute force oracle).
   Validates: Requirements 3.4, 3.5. Test: `tests/test_properties.py::test_replay_properties and test_optimizer_exact_winning_move_set` (assert marked `# property 6`).
7. **Same money.** Within the horizon, the replay ending balance equals the original ending balance for any timeline where no transactions fall outside the window.
   Validates: Requirements 3.6. Test: `tests/test_properties.py::test_replay_properties` (assert marked `# property 7`).
8. **A planted bill comes back.** A monthly bill planted in a generated export, in any of several real world shapes (header names, sign conventions, date styles), is returned with the amount that was charged and the right day, and a card payment credit is never returned as a bill. Built outside Kiro.
   Validates: Requirements 7.3, 7.4, 7.5, 7.6. Test: `tests/test_bills_properties.py::test_planted_monthly_bill_is_found` (assert marked `# property 8`).
9. **Dates are never silently misread.** With day numbers up to 12 a slash date can be read two ways. The importer either asks which, or returns the planted due day; with the right format chosen it finds the bill.
   Validates: Requirement 7.12. Test: `tests/test_bills_properties.py::test_slash_dates_are_never_silently_misread`.
10. **Money in never hides a bill.** However many credits a statement has, a planted monthly bill is still found with its amount and day, and a credit never becomes a high confidence bill.
   Validates: Requirements 7.4, 7.14. Test: `tests/test_bills_properties.py::test_credits_never_hide_a_real_bill`.
11. **Two bills stay two bills.** Two units under one landlord name come back as two rows with their own amounts.
   Validates: Requirement 7.13. Test: `tests/test_bills_properties.py::test_two_bills_to_one_landlord_stay_two_bills`.
12. **The running balance agrees with the simulation.** For any generated month, the smallest of the starting balance and the per row balances equals the reported on time low, the last row equals the on time ending balance, and each row moves the balance by exactly its own amount in posting order.
13. **The replay balance agrees with the replay schedule.** For any generated month, the replay row balances (computed by `row_balances` with the replay moves applied, in posting order of the moved days) have a minimum, with the starting balance, equal to the proposed schedule's on time low, and the last row equals its on time ending balance.
   Validates: Requirement 6.13. Test: `tests/test_properties.py::test_row_balances_match_the_reported_low_and_ending`.
   (Properties 8 to 13 were added outside Kiro.)

## Error handling

Validation returns all errors at once. The API never raises to JavaScript; it returns `{"ok": false, "errors": [...]}`. On invalid input the interface clears results and disables Replay and Save until the register is valid.

## Testing strategy

Pytest unit tests for each module, Hypothesis property tests for the thirteen properties above (1 to 7 with Kiro, 8 to 13 outside Kiro), a sample scenario test that pins the demo numbers, and a headless browser smoke test against the built site.
