# Implementation Plan

- [ ] 1. Set up the project structure
  - Create `docs/py`, `tests`, `scripts`, pinned dev requirements
  - _Requirements: 6.1_

- [ ] 2. Build the scenario model
  - [ ] 2.1 Frozen `Transaction` and `Scenario` dataclasses with integer cents
  - [ ] 2.2 Decimal dollar parsing that rejects fractions of a cent
  - [ ] 2.3 Validation rules with readable messages
  - _Requirements: 1.1, 1.2, 4.1, 4.2, 4.3_

- [ ] 3. Build the simulation engine
  - [ ] 3.1 Day buckets with outflows before inflows
  - [ ] 3.2 Timeline summary: worst balance, worst day, shortfall days, ending
  - _Requirements: 1.3, 1.4, 1.5_

- [ ] 4. Add Ghost Mode
  - Delay delayable deposits, report deposits outside the window
  - _Requirements: 2.2, 2.3_

- [ ] 5. Build the replay optimizer
  - [ ] 5.1 Enumerate all authorized schedules
  - [ ] 5.2 Rank by changes, worst balance, total shift, id order
  - [ ] 5.3 Closest option when nothing is feasible
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7_

- [ ] 6. JSON API with error list
  - _Requirements: 4.4_

- [ ] 7. Write unit tests and pin the sample scenario numbers
  - _Requirements: 1, 2, 3, 4_

- [ ] 8. Write property tests for the seven correctness properties
  - _Requirements: 3.6, design properties 1 to 7_

- [ ] 9. Build the retro interface
  - [ ] 9.1 Boot screen, register editor, ghost delay control
  - [ ] 9.2 Stepped pixel chart for on time, ghost and replay timelines
  - [ ] 9.3 Score panel and plain language move list
  - [ ] 9.4 Muted by default chiptune sound effects
  - _Requirements: 2.1, 2.4, 6.1, 6.2, 6.3, 6.4, 6.5_

- [ ] 10. Connect the Pyodide runtime
  - Load pinned Pyodide, mount `docs/py`, call `api.run`
  - _Requirements: 5.4_

- [ ] 11. Save files and the browser save slot
  - _Requirements: 5.1, 5.2, 5.3_

- [ ] 12. Release checks
  - Headless browser smoke test, link check, GitHub Pages deploy
  - _Requirements: all_
