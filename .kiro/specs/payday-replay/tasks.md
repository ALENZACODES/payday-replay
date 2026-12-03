# Implementation Plan

- [x] 1. Set up the project structure
  - Create `docs/py`, `tests`, `scripts`, pinned dev requirements
  - _Requirements: 6.1_

- [x] 2. Build the scenario model
  - [x] 2.1 Frozen `Transaction` and `Scenario` dataclasses with integer cents
  - [x] 2.2 Decimal dollar parsing that rejects fractions of a cent
  - [x] 2.3 Validation rules with readable messages
  - _Requirements: 1.1, 1.2, 4.1, 4.2, 4.3_

- [x] 3. Build the simulation engine
  - [x] 3.1 Day buckets with outflows before inflows
  - [x] 3.2 Timeline summary: worst balance, worst day, shortfall days, ending
  - _Requirements: 1.3, 1.4, 1.5_

- [x] 4. Add Ghost Mode
  - Delay delayable deposits, report deposits outside the window
  - _Requirements: 2.2, 2.3_

- [x] 5. Build the replay optimizer
  - [x] 5.1 Enumerate all authorized schedules
  - [x] 5.2 Rank by changes, worst balance, total shift, id order
  - [x] 5.3 Closest option when nothing is feasible
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

- [x] 6. JSON API with error list
  - _Requirements: 4.4_

- [x] 7. Write unit tests and pin the sample scenario numbers
  - _Requirements: 1, 2, 3, 4_

- [x] 8. Write property tests for the seven correctness properties
  - _Requirements: 3.6, design properties 1 to 7_

- [x] 9. Build the retro interface
  - [x] 9.1 Boot screen, register editor, ghost delay control
  - [x] 9.2 Stepped pixel chart for on time, ghost and replay timelines
  - [x] 9.3 Score panel and plain language move list
  - [x] 9.4 Muted by default chiptune sound effects
  - _Requirements: 2.1, 2.4, 6.1, 6.2, 6.3, 6.4, 6.5_

- [x] 10. Connect the Pyodide runtime
  - Load pinned Pyodide, mount `docs/py`, call `api.run`
  - _Requirements: 5.4_

- [x] 11. Save files and the browser save slot
  - _Requirements: 5.1, 5.2, 5.3_

- [x] 12. Release checks
  - Headless browser smoke test, link check, GitHub Pages deploy
  - _Requirements: all_

- [x] 13. Surface outside-window deposits in the interface
  - Read `outside_window` from each timeline in the API result and display a warning in the result panel naming any deposit the ghost delay pushed past the horizon.
  - _Requirements: 2.3, 2.5_

- [x] 14. Add a test for Req 5.2 (import re-runs the engine)
  - Add a unit or integration test that loads a save-file JSON, confirms `analyze` is called, and asserts the result numbers match a fresh run rather than the stored replay summary.
  - _Requirements: 5.2_

- [ ] 15. Add an accessibility smoke test for Req 6.3
  - Add a headless check (axe-core or similar CLI tool, or a focused pytest-playwright test) that the register table, delay buttons, Replay button and result region pass basic ARIA and keyboard-focus rules.
  - _Requirements: 6.3_
