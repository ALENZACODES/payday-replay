# Bugfix Requirements Document

## Introduction

An external security review identified two categories of defect in `docs/app.js`.

**Defect A — HTML injection via unescaped innerHTML**: Four injection points exist where user-controlled strings (transaction labels, error messages) are interpolated directly into `innerHTML` without escaping `<`, `>`, or `&`. A crafted label such as `<img src=x onerror=alert(1)>` executes as script in the browser. A related gap: the Description input in the register lacks a `maxlength` attribute, so the browser does not enforce the 40-character limit that `model.py` imposes, creating UI/model inconsistency.

**Defect B — Wrong or corrupt save file corrupts the register**: `upload()` and the localStorage slot loader pass untrusted JSON directly to `load()` without Python validation. An empty or structurally invalid file silently replaces the user's register. After an upload the file input's value is not reset, so selecting the same file a second time fires no event. And `markMoves()` accesses `state.result.replay` unconditionally, throwing when `state.result` is null (which is reachable if validation fails during startup slot loading).

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN a transaction label contains unescaped HTML characters (`<`, `>`, `&`) THEN the system inserts them verbatim into the DOM via `rowHtml()`'s `innerHTML` assignment, allowing injected markup or script to execute.

1.2 WHEN the replay result contains a move whose label contains unescaped HTML characters THEN the system inserts the label verbatim into the move list via `innerHTML`, allowing injected markup or script to execute.

1.3 WHEN Python validation returns an error message that echoes back user-supplied text (such as a transaction label) THEN the system inserts that error string verbatim into the error panel via `showErrors()`'s `innerHTML` assignment, allowing injected markup or script to execute.

1.4 WHEN a user types a transaction description in the register THEN the system does not enforce a character limit in the browser, allowing more than 40 characters to be entered and creating a discrepancy with the 40-character truncation applied by `model.py`.

1.5 WHEN a user uploads a save file that is structurally empty or missing required fields THEN the system calls `load()` with the parsed object directly after a bare `JSON.parse`, bypassing Python validation, and silently replaces the current register with the invalid data.

1.6 WHEN a user uploads the same save file a second time without selecting a different file THEN the system does not fire the `change` event because the input's value was not reset after the first upload, blocking re-selection of the same file.

1.7 WHEN the application starts and a localStorage slot is present THEN the system calls `load()` with the parsed slot data directly without passing it through Python validation, so a corrupt or tampered slot silently replaces the initial register.

1.8 WHEN `markMoves()` is called while `state.result` is null THEN the system throws a TypeError accessing `state.result.replay`, crashing the UI.

### Expected Behavior (Correct)

2.1 WHEN a transaction label contains HTML special characters THEN the system SHALL escape `<`, `>`, `&`, `"`, and `'` before inserting the label into any `innerHTML` context, so that the characters render as text and no markup or script executes.

2.2 WHEN the replay result contains a move whose label contains HTML special characters THEN the system SHALL escape the label through the same escaping helper before inserting it into the move list, so no markup or script executes.

2.3 WHEN Python validation returns an error message THEN the system SHALL escape the message through the same escaping helper before inserting it into the error panel, so no markup or script executes.

2.4 WHEN the register renders a Description input for a transaction THEN the system SHALL set `maxlength="40"` on that input, enforcing the same limit as `model.py` in the browser.

2.5 WHEN a user uploads a save file THEN the system SHALL read the raw file text, pass it to `api.run_save()` for full Python validation, and call `load()` only when the returned result has `ok: true`; if validation fails, the system SHALL call `showErrors()` with the returned errors and leave the current register unchanged.

2.6 WHEN a user uploads a save file THEN the system SHALL reset `e.target.value` to `""` after processing, so that selecting the same file a second time fires the `change` event.

2.7 WHEN the application starts and a localStorage slot is present THEN the system SHALL pass the raw slot text to `api.run_save()` for Python validation and call `load()` only when the result has `ok: true`; if validation fails, the system SHALL discard the corrupt slot, remove it from localStorage, and fall back to the sample scenario.

2.8 WHEN `markMoves()` is called while `state.result` is null THEN the system SHALL treat the moves list as empty and return without accessing `state.result.replay`, preventing a TypeError.

### Unchanged Behavior (Regression Prevention)

3.1 WHEN a transaction label contains only plain text characters THEN the system SHALL CONTINUE TO render that label correctly in the register rows, the move list, and error messages without alteration.

3.2 WHEN a user uploads a valid Payday Replay save file THEN the system SHALL CONTINUE TO load the scenario, re-run the engine via Python, and display the results exactly as before.

3.3 WHEN a user uploads a raw scenario JSON file (without the save envelope) THEN the system SHALL CONTINUE TO accept it, validate it via `api.run_save()`, and load it successfully.

3.4 WHEN the application starts and the localStorage slot contains a valid saved scenario THEN the system SHALL CONTINUE TO restore that scenario and display the register without requiring any user action.

3.5 WHEN `state.result` is non-null and the mode is `"replay"` THEN the system SHALL CONTINUE TO highlight moved rows correctly by reading `state.result.replay.moves`.

3.6 WHEN a transaction description is 40 characters or fewer THEN the system SHALL CONTINUE TO accept and store the full value without truncation.

3.7 WHEN Python validation rejects a scenario with errors THEN the system SHALL CONTINUE TO display those errors in the error panel and leave the register in its previous state.
