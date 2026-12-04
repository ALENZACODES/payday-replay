# Session 17 (lane 4): Files in and out

Spec folder: `.kiro/specs/files-in-and-out/` (requirements.md, design.md, tasks.md).
Started from the merged state at HEAD (commit 2d995f9, which merges 2f13fdf / tag
kiroween-submission-2026-12-04-b16). Spec first, tests failing first, then implementation.

## Parts
All three parts finished with every check green. Nothing was left half-built or removed.

- **Part A** EXPORT dialog: a link that carries the month (`encodeMonth`/`decodeMonth`), QIF export
  (`scenarioToQif`) and a printed register sheet.
- **Part B** a FAT12 1.44 MB floppy image (`fat12Image`) and SAVE TO FLOPPY.
- **Part C** build a month from a bank file (`build_month`/`run_build_month` added to
  `docs/py/bills.py`) and the BUILD A MONTH FROM THIS FILE button in the import dialog.

## Constraints honoured
- No money math in JavaScript. Every amount is kept as the exact text the save file stores and
  parsed to cents only by the Python boundary (`model.to_cents`, `decimal.Decimal`).
- `docs/py` stays pure standard library; `build_month`/`run_build_month` add functions only and do
  not change what `extract` returns: `python3 scripts/benchmark_importer.py` still equals
  `evidence/importer-benchmark.json`.
- `docs/py/model.py`, `engine.py`, `optimizer.py`, `api.py` untouched (git confirms).
- `docs/app.js` changed only in the four listed places, with exactly the lines given.
- New code/styles/tests live in new files; `docs/py/bills.py` is the one additive exception.
- `scripts/smoke_test.py` passes unchanged. The lane's own browser checks are in the new
  `scripts/smoke_files.py`, which imports `serve`, `ensure_axe`, `axe_state` from `smoke_test.py`
  and copies its CHROME handling.
- Every `?v=16` stamp kept; each new module reads its own build from `import.meta.url` and stamps
  its stylesheet. `tests/test_build_version.py` unchanged and passing.
- No git commit/push/tag. No pkill/killall. No ports 9222-9230. No network calls. Scratch stayed
  in /tmp and was deleted. mtools was not installable here, so the optional `mdir` listing check
  skips as designed (the independent reader still verifies every byte).

## First failing runs
Saved in `evidence/session-17-first-run.txt`:
- Part A pytest: all 6 fail with `ERR_MODULE_NOT_FOUND docs/exports.js`; smoke_files times out
  waiting for `#btn-export` (not built yet).
- Part B pytest: all fail with `X.fat12Image is not a function`.
- Part C pytest: 5 fail with `module 'bills' has no attribute 'build_month'`; the benchmark test
  was already green (importer untouched).

## Final results
- `python3 -m pytest -q`: 380 passed, 1 skipped (the mtools `mdir` check; mtools not installed).
- `python3 scripts/check_sample.py`: on time low -$85.00, ghost low -$130.00, replay low $65.00,
  ending $470.00, 4 schedules, 2 changes, REPLAY CLEAR.
- `python3 scripts/benchmark_importer.py` equals `evidence/importer-benchmark.json`.
- `python3 scripts/smoke_test.py`: passes unchanged, no page errors.
- `python3 scripts/smoke_files.py`: parts A, B and C all OK (see `evidence/smoke-session-17.txt`).

## First 64 bytes of a generated floppy image (hex)
```
eb 3c 90 4d 53 44 4f 53 35 2e 30 00 02 01 01 00 02 e0 00 40 0b f0 09 00 12 00 02 00 00 00 00 00
00 00 00 00 00 00 29 34 12 00 00 50 41 59 44 41 59 20 20 20 20 20 46 41 54 31 32 20 20 20 00 00
```
That decodes to: 512 bytes/sector, 1 sector/cluster, 1 reserved sector, 2 FATs, 224 root entries,
2,880 sectors, media 0xF0, 9 sectors/FAT, 18 sectors/track, 2 heads, volume label PAYDAY, FS type
FAT12. mtools (`mdir`) was not available, so that optional listing check was skipped.
