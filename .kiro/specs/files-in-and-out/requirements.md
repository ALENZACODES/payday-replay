# Requirements Document: Files in and out

## Introduction
The old check register lived in files: a data file on a floppy and a printed page. Payday Replay can read one of those formats already (QIF). This spec lets a month leave the page the same ways: as a link that carries the month itself, as a QIF file an old money program can open, as a printed register, and as a floppy disk image. It also lets a month be built from a bank file instead of typed.

## Requirement 1: Export dialog
### Acceptance Criteria
1. THE Interface SHALL show an EXPORT button in the head of the Check Register panel. WHEN it is pressed THE Interface SHALL open a modal dialog, labelled by its heading, with the actions COPY A LINK WITH THIS MONTH, SAVE AS QIF, SAVE TO FLOPPY (part B) and PRINT REGISTER, and a CLOSE button; closing SHALL return focus to EXPORT.
2. WHILE the register is invalid THE four actions SHALL be disabled and the dialog SHALL say why.
3. THE button and dialog SHALL cause no horizontal scroll at 320, 360, 375, 390, 768, 1024, 1366 and 1440 px, SHALL be fully usable from the keyboard, and SHALL add no axe-core violation.

## Requirement 2: A link that carries the month
### Acceptance Criteria
1. THE link SHALL be `https://alenza.dev/payday-replay/#m=` followed by the month in the save format SAVE writes (`format`, `version` and `scenario` only), as UTF-8 JSON encoded in base64url without padding, built by a pure function `encodeMonth(scenario)` in `docs/exports.js`. `decodeMonth(text)` SHALL reverse it and SHALL return null for anything that is not base64url JSON.
2. IF the link would be longer than 6,000 characters THEN THE Interface SHALL NOT copy it and SHALL say "This month is too big for a link. Use SAVE and send the file."
3. THE dialog SHALL say beside the action: "The month travels inside the link, after the # sign. Browsers do not send that part to any server."
4. THE Interface SHALL copy the link the way COPY SHARE LINK does (clipboard, or a selectable read-only field when the clipboard is unavailable) and SHALL announce "Link copied." in a polite live region.
5. WHEN the page opens with an `m=` part after the `#` (parts are separated by `&`, and `fast` may also be present) THE Interface SHALL, once started, decode it, validate it with `api.run_save` exactly as LOAD SAVE does, load it with `window.__payday.load(scenario, { touched: true })`, and say "Opened a month from a link. It was checked like a save file." in the result box.
6. IF the part does not decode or does not validate THEN THE Interface SHALL keep the month it started with and SHALL say "That link does not hold a valid month."
7. BEFORE loading a month from a link THE Interface SHALL set `state.deepActive = true`, and SHALL set `state.slotHeld = true` when the browser save slot (`payday-replay-slot`) holds anything, so a link never replaces a saved month by itself.

## Requirement 3: QIF export
### Acceptance Criteria
1. `scenarioToQif(scenario, startIso)` in `docs/exports.js` SHALL be pure and SHALL return text that begins `!Type:Bank` and holds one record per entry in register order: `D` month/day/four-digit year for the entry's day counted from `startIso` in local calendar terms (never through UTC), `T` the amount exactly as stored, `P` the label with any line break or `^` replaced by a space, then `^`.
2. FOR ANY valid month, reading the export back with `qifToRows` SHALL give one row per entry with the same label, the same amount text and the right ISO date.
3. THE Interface SHALL use the "Month starts on" date when one is set and the first day of the current month otherwise, SHALL say which it used, and SHALL download the file as `payday-replay.qif`.

## Requirement 4: Printed register
### Acceptance Criteria
1. WHEN PRINT REGISTER is pressed, or the page is printed any other way, THE printout SHALL hold only a register sheet: the title, the month's name, the starting balance, one row per entry with day, description, amount and the balance text the register shows, the verdict and message on screen, and the build stamp. Nothing else on the page SHALL print.
2. THE sheet SHALL look like green-bar paper (alternate rows tinted), in the page's monospace face, dark text on a light page with no dark backgrounds, and SHALL fit Letter and A4 portrait without clipping.
3. Every amount and balance on the sheet SHALL be copied from the register's fields, never computed.

## Requirement 5: Floppy disk image (part B)
### Acceptance Criteria
1. `fat12Image(files)` in `docs/exports.js` SHALL be pure and SHALL return exactly 1,474,560 bytes holding a FAT12 volume: 512 bytes per sector, 1 sector per cluster, 1 reserved sector, 2 FATs of 9 sectors each, 224 root directory entries, 2,880 sectors, media byte 0xF0, 18 sectors per track, 2 heads, the bytes 0x55 0xAA at offset 510, and the volume label `PAYDAY`.
2. Each file SHALL have an upper-case 8.3 name, SHALL be stored in a chain of clusters starting at cluster 2 whose last entry is an end-of-chain mark, and both FAT copies SHALL be identical. Directory dates and times SHALL be a fixed value so the same input always gives the same bytes.
3. IF the files do not fit, a name is not a valid 8.3 name, or two names collide THEN `fat12Image` SHALL throw an error that says which.
4. SAVE TO FLOPPY SHALL download `payday-replay.img` holding `PAYDAY.QIF` (the QIF export), `PAYDAY.JSN` (the save file) and `README.TXT` (what the disk is, the build number, and that it was written in a browser).
5. FOR ANY set of valid files, an independent FAT12 reader SHALL recover every file byte for byte.

## Requirement 6: Build a month from a bank file (part C)
### Acceptance Criteria
1. WHEN the person picks a CSV or QIF file in IMPORT BILLS that holds deposits from one payer in two or more calendar months THE import dialog SHALL offer BUILD A MONTH FROM THIS FILE; for a PDF or a picture it SHALL NOT.
2. THE builder SHALL return a new month of 30 days holding every bill the importer finds with high or medium confidence, as a fixed entry on its usual day, and every deposit such a payer made in the most recent calendar month of the file, as a paycheck that can be late on the day it arrived. IT SHALL add no flexible purchase and SHALL keep the starting balance that is on screen.
3. THE Interface SHALL ask before replacing the month, with the existing confirm dialog, and afterwards SHALL say "Built from your file: N bills and M paychecks. Check the starting balance, then mark what can wait as Flexible."
4. THE builder SHALL be a pure function `build_month(text, kind, sign, date_format, start_balance)` added to `docs/py/bills.py`, whose result passes `model.parse_scenario`, and adding it SHALL NOT change what `extract` returns for any input.
