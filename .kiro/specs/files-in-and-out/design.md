# Design: Files in and out

`docs/exports.js` holds only pure functions (`encodeMonth`, `decodeMonth`, `scenarioToQif`, `fat12Image`) so they run in Node from pytest. `docs/files.js` is the interface: it creates the EXPORT button, one `<dialog>` in the pattern of the existing dialogs, and a hidden print sheet, and it handles the `m=` part of the address after the app is ready. It never writes the browser save slot.

Base64url: UTF-8 encode with `TextEncoder`, then base64 with `-` and `_` and no `=`. `decodeMonth` must reject bad alphabet, bad length and non-JSON without throwing.

Dates for QIF: split `startIso` into numbers and build a local `Date(y, m - 1, d + day - 1)`, as `dayLabel` in `docs/rules.js` does.

FAT12 layout: sector 0 boot sector with the BIOS parameter block; sectors 1 to 9 and 10 to 18 the two FATs (entries 0 and 1 are 0xFF0 and 0xFFF; 12-bit entries packed three bytes per pair); sectors 19 to 32 the root directory (first entry the volume label with attribute 0x08); data from sector 33, cluster 2. Files are laid out one after another.

Print: the sheet is built on `beforeprint` (and when PRINT REGISTER is pressed, before `window.print()`), and the module's stylesheet hides everything except the sheet under `@media print`.

Build a month: `build_month` reuses the rows and the bill detection `extract` already computes, then groups the money-in rows by `payee_key`. It adds nothing to the detection of bills. A JSON wrapper `run_build_month(...) -> str` that never raises sits beside it, and the browser calls it through `state.py.pyimport("bills")`. `docs/bills.js` keeps the text it read private, so `docs/files.js` listens for `change` on `#bills-file` itself to get the same File, reads CSV text directly and turns QIF into CSV rows with the exported `qifToRows`, and adds its button to the import dialog's own DOM.

## Correctness properties
- F-1 (link round trip): for any valid month, `decodeMonth(encodeMonth(m))` validated by `api.run_save` gives a scenario equal to `m`. Validates 2.1, 2.5.
- F-2 (hostile links): for any string, `decodeMonth` returns null or an object and never throws; and no decoded object reaches the register unless `api.run_save` accepts it. Validates 2.6.
- F-3 (QIF round trip): requirement 3.2, for any valid month and any start date from 1990 to 2099 including leap days.
- F-4 (floppy round trip): requirement 5.5, for file sets from one empty file to files that fill the disk.
- F-5 (the importer does not move): `scripts/benchmark_importer.py` equals `evidence/importer-benchmark.json` after part C.

## Design notes (session 17)

### Module build stamp
Each new ES module reads its own version from its own URL (`const BUILD = new URL(import.meta.url).searchParams.get("v") || ""`) and stamps its injected stylesheet and any local fetch with `?v=${BUILD}`, so every `?v=16` stamp stays intact and `tests/test_build_version.py` keeps passing. `docs/app.js` imports `./files.js?v=16`; `files.js` imports pure helpers from `./exports.js?v=16`, `./rules.js?v=16` and `qifToRows` from `./bills.js?v=16`.

### exports.js is Node-safe
`docs/exports.js` uses only `TextEncoder`/`TextDecoder`, `btoa`/`atob` (both present in Node 18+ globally) and `Uint8Array`, so pytest can import it in Node with no DOM. `fat12Image` returns a `Uint8Array` of exactly 1,474,560 bytes. The 12-bit FAT entries are packed two per three bytes: for even cluster `n`, byte0 = low 8 bits of `e0`, low nibble of byte1 = high 4 bits of `e0`; high nibble of byte1 = low 4 bits of `e1`, byte2 = high 8 bits of `e1`.

### build_month purity
`build_month` calls the same `_read` path `extract` uses, so `extract` is untouched and `scripts/benchmark_importer.py` still equals `evidence/importer-benchmark.json`. Bills come straight from `detect_recurring` filtered to high/medium confidence. Deposits are the money-in rows whose `payee_key` appears in two or more distinct calendar months; the paychecks are that payer's deposits in the most recent `(year, month)` of the file, each placed on its day-of-month (clamped to 1..30) as a delayable income entry. The result dict is a plain scenario the browser passes through `api.run_save`/`model.parse_scenario`. No flexible entry is ever added; the on-screen start balance is kept verbatim.

### files.js and the import dialog
`docs/bills.js` holds the read text privately, so `docs/files.js` attaches its own `change` listener to `#bills-file`, reads the chosen File again, decides CSV vs QIF with the file name, turns QIF into CSV rows with the exported `qifToRows`, and only then shows BUILD A MONTH FROM THIS FILE when the file carries deposits from one payer in two or more calendar months. PDF and picture files never show the button. The builder result is loaded with `window.__payday.load(scenario, { touched: true })` after the existing confirm dialog says yes.
