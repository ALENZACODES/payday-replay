# Untrusted Save Files Bugfix Design

## Overview

Two independent defect categories exist in `docs/app.js`. Defect A is an HTML injection
vulnerability: four locations interpolate user-controlled strings directly into `innerHTML`
without escaping `<`, `>`, `&`, `"`, or `'`. A crafted transaction label can execute
arbitrary script in the user's browser. Defect B is a data-integrity failure: the upload
path and the localStorage restore path bypass Python validation and call `load()` with raw
parsed data, so an empty or malformed file silently replaces the register; a secondary
issue prevents the same file from being re-selected; and a missing null guard in `onEdit()`
crashes when `state.result` is null.

The fix strategy is minimal: add a single `esc()` helper and apply it to every interpolated
value; route all file input (upload and localStorage) through `api.run_save()` before
calling `load()`; reset the file input after each upload; and guard the one unprotected
`state.result` access.

No Python files are changed. All behavioral changes are confined to `docs/app.js`.

## Glossary

- **Bug_Condition (C)**: The condition that triggers a defect — either an interpolated
  value contains an HTML special character, or untrusted data is passed to `load()` without
  Python validation.
- **Property (P)**: The desired behavior when the bug condition holds — HTML special
  characters render as literal text; `load()` is called only after `run_save()` returns
  `ok: true`.
- **Preservation**: Existing behaviors that must remain unchanged — valid save round-trips,
  plain-text label rendering, engine re-run on load, localStorage restore on startup.
- **`esc(v)`**: The escaping helper to be added at the top of `docs/app.js`. Converts
  `& < > " '` to their HTML entity equivalents.
- **`run_save(text)`**: The Python-side function in `docs/py/api.py` that accepts raw JSON
  text, validates the envelope or bare scenario, runs the engine, and returns a result dict.
- **`load(sc)`**: The JavaScript function that sets `state.scenario` and re-renders the
  register. It must only be called with data that has already passed Python validation.
- **`isBugCondition(input)`**: Pseudocode predicate used in this document to identify
  inputs that trigger each defect.

## Bug Details

### Bug Condition A — HTML Injection

The injection occurs whenever a user-supplied string containing an HTML special character
is interpolated into an `innerHTML` assignment. Four sites are affected.

**Formal Specification:**
```
FUNCTION isBugConditionA(value)
  INPUT: value — any string interpolated into an innerHTML assignment
  OUTPUT: boolean

  RETURN value CONTAINS ANY OF ['&', '<', '>', '"', "'"]
         AND value IS NOT wrapped in esc()
         AND the assignment target IS innerHTML
END FUNCTION
```

**Examples:**

- Label `<img src=x onerror=window.__pwned=1>` → `rowHtml()` injects the tag into
  `$("rows").innerHTML`; the browser executes `onerror`. (A1)
- Label `<b>bold</b>` in a replay move → `moves.innerHTML` renders the `<b>` tag as
  markup, not text. (A2)
- Python validation rejects the label and echoes it back; the error string contains `<`
  → `showErrors()` injects the character into the error panel. (A3)
- Description input has no `maxlength`; user types 60 characters → browser sends 60
  characters to Python, which silently truncates to 40, creating an invisible mismatch. (A4)

### Bug Condition B — Untrusted Data Reaching load()

The register is replaced whenever `load()` is called with data that has not been validated
by Python.

**Formal Specification:**
```
FUNCTION isBugConditionB(input)
  INPUT: input — data passed to load(), or a file/slot being processed
  OUTPUT: boolean

  RETURN (input IS a file uploaded via file-in AND run_save() was NOT called) OR
         (input IS a localStorage slot AND run_save() was NOT called) OR
         (input IS an onEdit call AND state.result IS null AND
          state.result.replay.moves IS accessed without null guard)
END FUNCTION
```

**Examples:**

- Uploading `{}` (empty object) → `JSON.parse` succeeds, `data.scenario` is undefined,
  `load({})` is called, `parse_scenario({})` accepts it and replaces the register with
  zero transactions. (B1)
- Uploading a valid file, then selecting it again → the `change` event does not fire
  because `e.target.value` was never reset; the user cannot re-import. (B2)
- A tampered localStorage slot `{"transactions":[],"start_balance":"bad"}` → loaded
  without validation, `load()` is called, Python later rejects the amount and renders
  an error, but the register has already been replaced. (B3)
- Validation fails during startup slot loading; `refresh()` is called; `onEdit()` runs
  with `state.result === null`; `state.result.replay.moves` throws TypeError. (B4)

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- A valid Payday Replay save file (envelope or bare scenario) still loads, re-runs the
  engine via `run_save()`, and displays correct results.
- A valid localStorage slot still restores the register on startup without user action.
- Plain-text transaction labels (no HTML special characters) render identically before
  and after the fix.
- Mouse interaction with the register, delay buttons, Replay, and Rewind continues
  to work exactly as before.
- The ending balance, worst-day markers, and chart lines are unaffected by the fix.
- Python validation errors continue to appear in the error panel and leave the register
  in its previous state.

**Scope:**
All inputs where `isBugConditionA` is false (no special characters in any interpolated
value) and `isBugConditionB` is false (all data already validated or no untrusted path
reached) must produce identical behavior before and after the fix.

## Hypothesized Root Cause

### A1–A3 — Missing escape helper

`rowHtml()`, the move-list builder, and `showErrors()` were written with direct template
literal interpolation. The original author escaped only `"` in label inputs (to avoid
breaking the HTML attribute) but did not add a general-purpose escape helper. `<`, `>`,
`&`, and `'` were left unescaped in all three locations.

### A4 — Missing maxlength attribute

The Description `<input>` in `rowHtml()` was not given a `maxlength` attribute. The
truncation in `model.py` (`label[:40]`) was added without a corresponding browser-side
constraint, leaving the register free to accept and display longer values before Python
silently shortens them.

### B1 — upload() bypasses Python

`upload()` calls `JSON.parse(await file.text())`, then calls `load(data.scenario || data)`
directly. The intent was likely to handle both save-envelope and bare-scenario formats,
but `api.py`'s `run_save()` already handles both. No `run_save()` call was wired into
`upload()`.

### B2 — File input value not reset

The `change` listener does not reset `e.target.value` after `upload()` completes. The
browser suppresses a `change` event when the selected file path matches the current input
value.

### B3 — localStorage slot bypasses Python

The startup slot-restore path was written as a symmetric counterpart to `load()`, but it
uses `JSON.parse` → `load()` directly, missing the same validation step as B1.

### B4 — Unguarded state.result access in onEdit()

`markMoves()` already guards `state.result` correctly. `onEdit()` has a similar early-
return line:
```js
if (f === "day" && state.mode === "replay" && state.result.replay.moves.some(...))
```
The check tests `state.mode === "replay"` but not `state.result !== null`. If validation
fails during a slot load, `state.result` remains null while `state.mode` could be
`"replay"` from a previous render cycle, triggering the crash.

## Root Cause Analysis

| ID | Site | File | Approx. Line | Root Cause |
|----|------|------|-------------|------------|
| A1 | `rowHtml()` | `docs/app.js` | 98–107 | No `esc()` helper; `t.label`, `t.kind`, `t.id`, `t.amount`, `t.alt_day` interpolated raw |
| A2 | Move list builder | `docs/app.js` | ~247 | `m.label` interpolated into `moves.innerHTML` without escaping |
| A3 | `showErrors()` | `docs/app.js` | ~293 | Error strings interpolated into `$("errors").innerHTML` without escaping |
| A4 | `rowHtml()` Description input | `docs/app.js` | 101 | No `maxlength="40"` on the Description `<input>` |
| B1 | `upload()` | `docs/app.js` | 272–275 | `load()` called before `run_save()`; empty object passes through |
| B2 | `change` listener | `docs/app.js` | ~335 | `e.target.value` never reset; browser suppresses duplicate-file event |
| B3 | `main()` slot restore | `docs/app.js` | ~304–305 | `load(JSON.parse(saved))` called without `run_save()` validation |
| B4 | `onEdit()` | `docs/app.js` | ~139 | `state.result.replay.moves` accessed without `state.result !== null` guard |

## Correctness Properties

Property 1: Bug Condition A — HTML Special Characters Render as Text

_For any_ transaction label, error message, or move label that contains one or more of
`& < > " '`, the fixed code SHALL escape those characters to their HTML entity equivalents
before inserting the string into any `innerHTML` context, so that the characters appear
as literal text in the browser and no injected markup or script executes.

**Validates: Requirements 2.1, 2.2, 2.3**

Property 2: Bug Condition B — Untrusted Data Does Not Reach load()

_For any_ file upload or localStorage slot that fails Python validation (i.e.,
`run_save()` returns `ok: false`), the fixed code SHALL NOT call `load()`, SHALL display
the validation errors via `showErrors()`, and SHALL leave `state.scenario` unchanged.

**Validates: Requirements 2.5, 2.7**

Property 3: Preservation — Plain-Text Labels Render Identically

_For any_ transaction label that contains no HTML special characters, the fixed code SHALL
produce exactly the same rendered output as the original code — the label text appears
unchanged in register rows, the move list, and error messages.

**Validates: Requirements 3.1, 3.6**

Property 4: Preservation — Valid Save Round-Trip

_For any_ well-formed Payday Replay save file or bare scenario JSON, the fixed code SHALL
load the scenario, re-run the engine via Python, and display results identical to those
produced by the original code on the same input.

**Validates: Requirements 3.2, 3.3, 3.4**

## Fix Implementation

### Changes Required

**File:** `docs/app.js`

#### Change 1 — Add `esc()` helper (top of file, after the `$` alias)

```js
const esc = (v) =>
  String(v ?? "").replace(/[&<>"']/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])
  );
```

This is the single source of truth for HTML escaping. All other changes call it.

#### Change 2 — Wrap interpolated values in `rowHtml()` (A1, A4)

Replace every bare interpolation of a user-supplied value with `esc(value)`. Specific
substitutions:
- `${t.kind}` → `${esc(t.kind)}` (class attribute and select value)
- `${t.id}` → `${esc(t.id)}` (data-id attribute)
- `${t.day}` → `${esc(t.day)}` (day input value)
- `${t.label.replace(/"/g, "&quot;")}` → `${esc(t.label)}` (description input value;
  `esc()` already handles `"`)
- `${t.amount}` → `${esc(t.amount)}` (amount input value)
- `${t.alt_day ?? ""}` → `${esc(t.alt_day ?? "")}` (alt day input value)
- `aria-label="Remove ${t.label}"` → `aria-label="Remove ${esc(t.label)}"`
- Add `maxlength="40"` to the Description `<input>` element.

#### Change 3 — Escape move labels in `renderResult()` (A2)

```js
moves.innerHTML = rep.moves
  .map((m) => `<li>${esc(m.label)}: Day ${dd(m.from_day)} to Day ${dd(m.to_day)}</li>`)
  .join("");
```

#### Change 4 — Escape error strings in `showErrors()` (A3)

```js
function showErrors(list) {
  $("errors").innerHTML =
    `<b>CHECK YOUR REGISTER</b><ul>${list.map((e) => `<li>${esc(e)}</li>`).join("")}</ul>`;
  $("errors").classList.remove("hidden");
}
```

#### Change 5 — Route `upload()` through `run_save()` (B1)

```js
async function upload(file) {
  const text = await file.text();
  let out;
  try { out = JSON.parse(state.api.run_save(text)); }
  catch (e) { showErrors(["That file is not a Payday Replay save."]); return; }
  if (!out.ok) { showErrors(out.errors); return; }
  let sc;
  try {
    const raw = JSON.parse(text);
    sc = raw.scenario ?? raw;
  } catch { showErrors(["That file is not a Payday Replay save."]); return; }
  load(sc);
}
```

The raw text is parsed a second time only to extract the scenario object for `load()`.
`run_save()` has already validated it, so this second parse cannot produce an invalid
scenario.

#### Change 6 — Reset file input after upload (B2)

```js
$("file-in").addEventListener("change", async (e) => {
  if (e.target.files[0]) await upload(e.target.files[0]);
  e.target.value = "";
});
```

#### Change 7 — Route localStorage slot through `run_save()` (B3)

```js
const saved = localStorage.getItem(SLOT_KEY);
if (saved) {
  let slotOut;
  try { slotOut = JSON.parse(state.api.run_save(saved)); }
  catch { slotOut = { ok: false }; }
  if (slotOut.ok) {
    const sc = JSON.parse(saved);
    $("slot").checked = true;
    load(sc.scenario ?? sc);
  } else {
    localStorage.removeItem(SLOT_KEY);
    load(sample);
  }
} else {
  load(sample);
}
```

#### Change 8 — Guard `state.result` in `onEdit()` (B4)

Change:
```js
if (f === "day" && state.mode === "replay" && state.result.replay.moves.some((m) => m.id === t.id && m.to_day === val)) return;
```
To:
```js
if (f === "day" && state.mode === "replay" && state.result && state.result.replay.moves.some((m) => m.id === t.id && m.to_day === val)) return;
```

## Fix Approach

The fix is entirely contained in `docs/app.js`. No Python files are modified.

**Principle of least change:** each of the eight changes above is local to the site it
fixes. No existing function signatures change. The `esc()` helper is the only new
top-level declaration.

**Ordering:** Changes 1–4 (injection fixes) are independent of Changes 5–8 (validation
fixes) and can be reviewed separately.

**No behavioral change for clean inputs:** `esc()` is the identity function on strings
that contain none of `& < > " '`. All existing tests with plain-text labels continue to
pass without modification.

## Properties to Test

**P1 — Bug reproduces on unfixed code (Defect A):**
On the unfixed code, setting a transaction label to `<img src=x onerror=window.__pwned=1>`
and calling `renderRegister()` sets `window.__pwned = 1`.

**P2 — Fix eliminates XSS (Defect A):**
On the fixed code, the same label renders as the literal string
`<img src=x onerror=window.__pwned=1>` in the input's value attribute; `window.__pwned`
remains `undefined`.

**P3 — Fix rejects corrupt upload (Defect B1):**
On the fixed code, uploading `{}` leaves register rows unchanged and displays an error
message; `state.scenario` is unmodified.

**P4 — `run_save()` rejects empty object (Defect B1 — Python side):**
`api.run_save("{}")` returns JSON with `ok: false` and an errors list that includes a
message about the missing `transactions` field.

**P5 — Valid save round-trip is preserved (Preservation):**
A well-formed save file or bare scenario JSON still loads correctly, re-runs the engine,
and produces the same `result.verdict` and `result.replay.worst` as before.

**P6 — Plain-text labels render identically (Preservation):**
For any label containing only alphanumeric characters, spaces, and common punctuation
(no `& < > " '`), `esc(label) === label`.

**P7 — Same-file re-select works after fix (Defect B2):**
After uploading a file, the file input's `value` is `""`, so selecting the same file
again triggers a `change` event.

## Testing Strategy

### Validation Approach

Testing follows two phases: first run exploratory tests on the unfixed code to confirm
the root cause analysis and surface concrete counterexamples; then run fix and
preservation tests on the fixed code.

### Exploratory Bug Condition Checking

**Goal:** Confirm each defect is reproducible before the fix and that the counterexamples
match the root cause hypotheses.

**Test Plan:** Exercise each injection point and each unvalidated data path in a jsdom or
browser environment, then assert the defective outcome.

**Test Cases:**

1. **XSS in rowHtml (A1):** Set `t.label = '<img src=x onerror=window.__pwned=1>'`,
   call `rowHtml()`, assign to `innerHTML`, assert `window.__pwned === 1`. (Fails on
   unfixed code — confirms A1.)
2. **XSS in move list (A2):** Set `m.label = '<script>window.__pwned=2</script>'`,
   call the move-list builder, assert `window.__pwned === 2`. (Fails on unfixed code —
   confirms A2.)
3. **XSS in showErrors (A3):** Call `showErrors(['<img src=x onerror=window.__pwned=3>'])`,
   assert `window.__pwned === 3`. (Fails on unfixed code — confirms A3.)
4. **Corrupt upload replaces register (B1):** Upload `{}`, assert `state.scenario` changed
   and no error was shown. (Fails on unfixed code — confirms B1.)
5. **Same-file re-select blocked (B2):** Simulate two uploads of the same file; assert
   the second `change` event does not fire. (Demonstrates B2.)
6. **Corrupt slot replaces register (B3):** Set localStorage to `{"transactions":null}`,
   reload startup path, assert `state.scenario` changed and no error was shown. (Confirms B3.)
7. **Null crash in onEdit (B4):** Set `state.result = null`, `state.mode = "replay"`,
   fire an edit event on a day field, assert TypeError is thrown. (Confirms B4.)

**Expected Counterexamples:**
- Script in label executes in the DOM (A1–A3).
- Empty-object upload silently replaces the register (B1).
- File input does not re-fire for the same file (B2).
- Corrupt slot silently replaces the register (B3).
- TypeError thrown in `onEdit()` (B4).

### Fix Checking

**Goal:** Verify that for all inputs where the bug condition holds, the fixed code produces
the expected behavior.

**Pseudocode:**
```
FOR ALL input WHERE isBugConditionA(input) OR isBugConditionB(input) DO
  result := fixedCode(input)
  ASSERT expectedBehavior(result)   -- no script execution / no unvalidated load
END FOR
```

**Test Cases:**
1. All seven exploratory cases re-run against fixed code — all must now show the correct
   behavior (no script execution, errors displayed, register unchanged).
2. `esc()` unit tests: verify entity substitution for `&`, `<`, `>`, `"`, `'` individually
   and in combination.
3. `run_save("{}")` returns `ok: false` with an error referencing `transactions`.
4. `run_save` with a valid save envelope returns `ok: true` and correct `verdict`.

### Preservation Checking

**Goal:** Verify that for all inputs where neither bug condition holds, the fixed code
produces the same result as the original code.

**Pseudocode:**
```
FOR ALL input WHERE NOT isBugConditionA(input) AND NOT isBugConditionB(input) DO
  ASSERT original(input) = fixed(input)
END FOR
```

**Testing Approach:** Property-based testing is well-suited here because the input space
(labels, amounts, days) is large and the preservation invariant must hold across all
clean inputs.

**Test Cases:**
1. **Plain-text label preservation:** Generate labels from ASCII printable characters
   excluding `& < > " '`; assert `esc(label) === label`.
2. **Valid save round-trip:** Generate valid scenario dicts; upload as JSON; assert the
   loaded register matches the scenario and the engine result is correct.
3. **localStorage restore:** Store a valid scenario in localStorage; run the startup
   path; assert the register is restored without errors.
4. **Existing register unchanged after failed upload:** Load a known scenario; upload
   `{}`; assert `state.scenario` is the same object reference as before.

### Unit Tests

- `esc(v)` returns correct entities for each of the five special characters.
- `esc(v)` on a string with no special characters returns the string unchanged.
- `rowHtml()` output for a label containing `<` does not contain a `<` in the rendered
  `innerHTML` as a tag.
- Description `<input>` in `rowHtml()` output has `maxlength="40"`.
- `upload({})` calls `showErrors()` and does not call `load()`.
- `markMoves()` with `state.result = null` returns without throwing.
- `onEdit()` with `state.result = null` and `state.mode = "replay"` does not throw.

### Property-Based Tests

- For any string `s`, `esc(esc(s))` equals `esc(s)` (idempotent after first escape — the
  entities themselves contain no unescaped special chars).
- For any label string without special characters, the `innerHTML` of a node set via
  `rowHtml()` contains the label verbatim as a text node value.
- For any valid scenario object, `run_save(JSON.stringify(scenario))` returns `ok: true`.
- For any invalid scenario object (missing `transactions`, bad `start_balance`, etc.),
  `run_save(JSON.stringify(scenario))` returns `ok: false`.

### Integration Tests

- Full register render with a label containing all five special characters: the input
  value attribute shows the entities; the visible text shows the original characters.
- Upload a valid save file → engine runs → verdict displayed → download the resulting
  save → re-upload → same verdict.
- Start with a valid localStorage slot → register restored → edit a day → register
  updates correctly.
- Upload a corrupt file → error panel appears → original register rows are intact.
