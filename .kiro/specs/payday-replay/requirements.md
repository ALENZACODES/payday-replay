# Requirements Document

## Introduction

Payday Replay resurrects the electronic check register of the 1980s as a forward looking cash flow planner. The user enters a 30 day register, the app simulates it day by day, a Ghost Mode replays the same month with a late paycheck, and an exact optimizer finds the fewest authorized date changes that keep every modeled timeline at or above zero. Everything runs in the browser through Python on Pyodide. No bank connection, no accounts, no server.

## Glossary

- **Register**: the ordered list of transactions in a scenario.
- **Fixed transaction**: an expense or deposit whose date cannot move.
- **Flexible transaction**: an expense the user marks as movable, with exactly one alternative day.
- **Ghost timeline**: the same register with every delayable deposit moved later by the ghost delay.
- **Daily low**: the balance after that day's outflows post and before that day's inflows post.
- **Worst balance**: the lowest daily low across the horizon, including the starting balance.
- **Schedule**: one choice of original or alternative day for every flexible transaction.

## Requirement 1: Exact accounting

**User Story:** As a student, I want every balance to be exact to the cent, so that I can trust the warning before payday.

### Acceptance Criteria

1. THE Engine SHALL store and compute every amount as an integer number of cents.
2. WHEN an amount is supplied in dollars THE Engine SHALL convert it with decimal arithmetic and SHALL reject amounts with more than two decimal places. THE Validator SHALL accept only plain dollar amounts: an optional leading minus, an optional single leading dollar sign, digits with optional correct thousands grouping (1,234,567 — first group one to three digits, subsequent groups exactly three digits), and an optional decimal point with one or two digits. It SHALL reject scientific notation, misplaced commas, embedded dollar signs and amounts above $10,000,000.00. THE Validator SHALL cap any single transaction amount and the starting balance at $10,000,000.00 and SHALL cap the number of transactions at 200.
3. WHEN outflows and inflows share a day THE Engine SHALL post outflows first and inflows second, so the daily low is always at most the end of day balance for that day.
4. THE Engine SHALL report for each day the daily low and the end of day balance.
5. THE Engine SHALL report the worst balance, the first day it occurs, the number of shortfall days and the ending balance.
6. THE Interface SHALL ensure the Type column decides the sign of every amount: income amounts are always stored positive and expense amounts (fixed and flexible) are always stored negative, regardless of what sign the user types.

## Requirement 2: Ghost Mode

**User Story:** As a young worker, I want to see what happens if my paycheck is late, so that a delay does not surprise me.

### Acceptance Criteria

1. THE User SHALL be able to choose a ghost delay of 0 to 5 days.
2. WHEN the ghost delay is greater than 0 THE Engine SHALL simulate a second timeline where every delayable deposit posts that many days later.
3. IF a delayed deposit would land after the horizon THEN THE Engine SHALL leave it out of the ghost timeline and SHALL report it as outside the window.
4. THE Interface SHALL show the on time and ghost timelines together with clear labels and colors that do not rely on color alone.
5. THE Interface SHALL surface any deposits the ghost delay pushed outside the window so the user knows they were excluded.

## Requirement 3: Replay optimizer

**User Story:** As a user, I want the app to tell me the smallest change that fixes my month, so that I do not have to try every combination by hand.

### Acceptance Criteria

1. THE Optimizer SHALL consider only flexible transactions and only the single alternative day the user authorized for each.
2. THE Optimizer SHALL always evaluate the on time timeline and SHALL additionally evaluate the ghost timeline WHEN the ghost delay is greater than zero.
3. A schedule SHALL be feasible only WHEN its worst balance is at or above zero in every selected timeline.
4. THE Optimizer SHALL rank feasible schedules by fewest changes, then highest worst balance, then smallest total days moved, then a deterministic id order.
5. IF no schedule is feasible THEN THE Optimizer SHALL say so plainly and SHALL show the schedule with the highest worst balance as the closest option, breaking ties by fewest changes, then smallest total days moved, then id order.
6. THE Optimizer SHALL never add, remove or change the amount of any transaction.
7. THE Scenario SHALL allow at most 10 flexible transactions so that the search stays at or below 1,024 schedules.
8. THE Optimizer SHALL never move a deposit (income transaction). Deposits never change day in any replay schedule.
9. WHEN the ghost delay is greater than zero THE Engine SHALL shift every delayable deposit later by the delay, but the Optimizer does not move deposits regardless of their delayable flag.

## Requirement 4: Validation

**User Story:** As a user, I want clear errors when my register has a mistake, so that I never get a silent wrong answer.

### Acceptance Criteria

1. THE Validator SHALL reject days outside 1 to the horizon, horizons outside 7 to 60, duplicate ids, empty labels and zero amounts.
2. THE Validator SHALL reject a flexible transaction without an alternative day, or with an alternative day equal to its original day.
3. THE Validator SHALL reject flexible deposits; only expenses can be flexible.
4. WHEN validation fails THE API SHALL return a list of readable error messages instead of a result.
5. THE Validator SHALL accept the delayable field only as a boolean true or false (or the strings "true" and "false") and SHALL reject any other value with a readable error.

## Requirement 5: Save files

**User Story:** As a user, I want to save a replay like a game save, so that I can come back to my plan later.

### Acceptance Criteria

1. THE Interface SHALL export the scenario and its replay result as a JSON save file.
2. THE Interface SHALL import a save file and SHALL rerun the engine before showing any numbers.
3. THE Interface SHALL store data in the browser only WHEN the user turns on the save slot switch.
4. THE App SHALL send no financial data to any server.
5. THE API SHALL expose a load_save function that accepts either a raw scenario object or a save envelope with format "payday-replay-save" and version 1, and SHALL reject other formats, unsupported versions, non-object roots, a missing or non-list transactions field, and input over 200 KB.
6. THE API SHALL never use a stored replay summary from a save file; it SHALL always recompute results from the scenario data.

## Requirement 6: Retro interface

**User Story:** As someone in my twenties, I want planning money to feel like a game I would actually open, so that I keep doing it.

### Acceptance Criteria

1. THE Interface SHALL use an original pixel art style with an 8 and 16 bit palette and no third party characters, logos or names.
2. THE Interface SHALL keep body text at a readable size with a contrast ratio of at least 4.5 to 1.
3. THE Interface SHALL be fully usable with a keyboard and SHALL announce results to screen readers.
4. THE Interface SHALL play original chiptune sound effects and a quiet looping tune, synthesized with Web Audio, from the first click, with a visible keyboard accessible SOUND ON/OFF toggle whose choice is remembered. _Changed by hand on Dec 3 2026: it used to start muted, so nobody heard anything._
5. THE Interface SHALL load a fictional sample scenario with one click.
6. THE Interface SHALL clear results and disable Replay and Save WHEN the register contains invalid input, and SHALL re-enable them only after all validation errors are resolved.
7. THE Interface SHALL render all user-supplied text (labels, scenario names) as text content, never as HTML, so that no user input can alter the page structure.
8. THE Interface SHALL require the user to explicitly authorize each alternative day before Replay can consider it, and SHALL make clear which day a move goes to before the user confirms.
9. THE Interface SHALL show the replay preview (proposed new days) separately from the editable original days so the user can compare them without confusion.
10. THE Interface SHALL start cleanly with no previous data visible WHEN local storage is empty, missing or corrupt.
11. THE Interface SHALL present the financial assumptions (outflows before inflows on the same day, ghost mode shifts only delayable deposits, optimizer only moves flexible expenses) somewhere visible in the UI so users understand the model.
12. THE Interface SHALL be usable on a mobile viewport of 390 pixels wide (the width the browser test checks) without horizontal scrolling or overlapping controls.
