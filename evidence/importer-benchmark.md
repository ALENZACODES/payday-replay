# Importer benchmark

Measured on Dec 4 2026 with [`scripts/benchmark_importer.py`](../scripts/benchmark_importer.py). Raw numbers: [`importer-benchmark.json`](importer-benchmark.json). [`tests/test_importer_benchmark.py`](../tests/test_importer_benchmark.py) reruns it and fails if the result stops matching that file, and CI runs it on every push.

## What was measured

120 synthetic statements, 20 for each of six layouts, made from seed 20261204. Each one has three months of activity: 3 to 5 real bills picked from 8 (rent, hydro that moves up to 15 percent a month, phone, insurance, internet, gym, storage, a loan), two paychecks a month, 6 to 12 everyday purchases a month at 9 shops, bill days that drift 0 to 2 days, and in about one statement in four a posting exported twice. The labels are the bills the generator put in.

A found bill is correct when it matches one labeled bill one to one: due day within 3 days and amount within 20 percent of the usual charge. Precision is correct over found. Recall is correct over labeled.

## Results

| Layout | Statements | Labeled bills | Found | Correct | Precision before the fix | Precision now | Recall now | Lines refused | Statements with a duplicate posting |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| csv-debit-credit-iso | 20 | 84 | 84 | 84 | 1.000 | 1.000 | 1.000 | 0 | 6 |
| csv-signed-mdy | 20 | 75 | 75 | 75 | 1.000 | 1.000 | 1.000 | 0 | 4 |
| csv-positive-out-dmy-eu | 20 | 82 | 82 | 82 | 1.000 | 1.000 | 1.000 | 0 | 2 |
| pdf-text-lines | 20 | 75 | 75 | 75 | 1.000 | 1.000 | 1.000 | 0 | 8 |
| pdf-text-eu-decimal-comma | 20 | 81 | 82 | 81 | 0.988 | 0.988 | 1.000 | 0 | 4 |
| ocr-like-noisy-text | 20 | 90 | 92 | 90 | 0.776 | 0.978 | 1.000 | 7 | 5 |
| **All** | 120 | 487 | 490 | 487 | 0.947 | **0.994** | **1.000** | 7 | |

Every bill that was found correct also carried an amount that was really charged in one of the months, never an average. The 7 refused lines are smudged amounts in the noisy layout; the importer skips them and says how many it skipped instead of guessing.

## What the benchmark found, and the fix

The first run (the "before" column) found every labeled bill, but on the noisy text layout precision was only 0.776: when a letter was misread in one month (N0RTHLIGHT, Membershlp, a 5 for an S), that month became a separate one-off bill marked CHECK. The importer now folds those common mix-ups when it compares payee names (`ocr_fold` in [`bills.py`](../docs/py/bills.py)) and joins two name groups only when the folded names match exactly and the two groups never post in the same month, so two real bills that both post every month are never merged. Tests cover both sides of that rule.

To check that the fix was not tuned to this one seed, three other seeds were run after the change (`python scripts/benchmark_importer.py --seed N`):

| Seed | Labeled | Found | Precision | Recall |
| --- | --- | --- | --- | --- |
| 7 | 484 | 485 | 0.998 | 1.000 |
| 99 | 476 | 477 | 0.998 | 1.000 |
| 2027 | 480 | 479 | 1.000 | 0.998 |

## Limits

These are synthetic statements written by the same person who wrote the importer, so they are easier than real ones. The noisy layout imitates OCR mistakes in text; it is not output from a real photo. No real bank statement was used, and no consented real-world import test has been done yet. Treat these numbers as a regression check, not as a measure of accuracy on real banks.
