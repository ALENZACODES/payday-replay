"""The importer benchmark (scripts/benchmark_importer.py) and the OCR name folding it led to."""
import json
import pathlib
import sys

import bills

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import benchmark_importer as bench  # noqa: E402


def csv_of(rows):
    return "Date,Description,Amount\n" + "\n".join(f"{d},{desc},{amt}" for d, desc, amt in rows)


def test_ocr_fold_maps_common_photo_mix_ups():
    assert bills.ocr_fold("N0RTHLIGHT HYDR0") == bills.ocr_fold("NORTHLIGHT HYDRO")
    assert bills.ocr_fold("Ironworks Gym Membershlp") == bills.ocr_fold("IRONWORKS GYM MEMBERSHIP")
    assert bills.ocr_fold("FA5TLANE INTERNET") == bills.ocr_fold("FASTLANE INTERNET")
    assert bills.ocr_fold("NORTHLIGHT HYDRO") != bills.ocr_fold("FASTLANE INTERNET")


def test_ocr_variant_in_another_month_joins_the_same_bill():
    text = csv_of([("2026-08-08", "NORTHLIGHT HYDRO", "-110.00"),
                   ("2026-09-08", "N0RTHLIGHT HYDR0", "-110.00"),
                   ("2026-10-08", "NORTHLIGHT HYDRO", "-110.00")])
    out = bills.extract(text, "csv")
    assert out["ok"] and len(out["bills"]) == 1, out
    assert out["bills"][0]["confidence"] == "high" and out["bills"][0]["count"] == 3


def test_look_alike_names_in_the_same_month_are_never_joined():
    # Both names post in August and September, so they may be two real bills: keep them apart.
    text = csv_of([("2026-08-08", "NORTHLIGHT HYDRO", "-110.00"),
                   ("2026-08-20", "N0RTHLIGHT HYDR0", "-45.00"),
                   ("2026-09-08", "NORTHLIGHT HYDRO", "-110.00"),
                   ("2026-09-20", "N0RTHLIGHT HYDR0", "-45.00")])
    out = bills.extract(text, "csv")
    assert out["ok"] and len(out["bills"]) == 2, out


def test_benchmark_is_reproducible_and_matches_the_published_numbers():
    published = json.loads((ROOT / "evidence" / "importer-benchmark.json").read_text())
    assert bench.run() == published


def test_benchmark_held_out_seed_stays_accurate():
    res = bench.run(per_layout=10, seed=7)
    assert res["overall"]["recall"] >= 0.95 and res["overall"]["precision"] >= 0.95, res["overall"]
