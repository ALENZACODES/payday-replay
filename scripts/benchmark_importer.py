"""Measure IMPORT BILLS on a labeled synthetic corpus.

Every statement is generated here from a fixed seed, so the corpus and the numbers can be rebuilt
by anyone: python scripts/benchmark_importer.py [--write]. The labels are the bills the generator
put in on purpose. Nothing here is real bank data, and the noisy text only imitates what a phone
picture read by OCR tends to look like; it is not real OCR output.

A detected bill counts as correct when it matches one labeled bill one to one: due day within
3 days and amount within 20 percent of that bill's typical charge (hydro moves month to month).
Precision = correct / detected, recall = correct / labeled.
"""
from __future__ import annotations

import json
import pathlib
import random
import sys
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "py"))
import bills  # noqa: E402

SEED = 20261204
STATEMENTS_PER_LAYOUT = 20
MONTHS = [(2026, 8), (2026, 9), (2026, 10)]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# name, typical amount in cents, how much it moves (fraction), usual day
BILL_POOL = [
    ("PRE-AUTH ELMWOOD PROPERTY RENT", 145000, 0.0, 1),
    ("NORTHLIGHT HYDRO", 11000, 0.15, 8),
    ("BRIGHTWAVE WIRELESS", 6500, 0.0, 15),
    ("MAPLE MUTUAL INSURANCE", 8850, 0.0, 22),
    ("FASTLANE INTERNET", 7499, 0.0, 12),
    ("IRONWORKS GYM MEMBERSHIP", 4500, 0.0, 5),
    ("CITY STORAGE UNIT 14", 12900, 0.0, 27),
    ("STUDENT LOAN PAYMENT", 21000, 0.0, 18),
]
SHOPS = ["GREENFIELD GROCERS #100", "CORNER COFFEE", "QUICKFUEL GAS #22", "BOOKNOOK", "PIXEL PHARMACY",
         "TACO STAND", "HARDWARE DEPOT", "CINEMA 8", "RIDESHARE TRIP"]


def make_case(rng: random.Random):
    picks = rng.sample(BILL_POOL, rng.randint(3, 5))
    txs, labels = [], []
    for name, cents, move, day in picks:
        charged = []
        for y, m in MONTHS:
            d = min(28, max(1, day + rng.randint(0, 2)))
            c = int(round(cents * (1 + rng.uniform(-move, move)))) if move else cents
            charged.append(c)
            txs.append((date(y, m, d), name, -c))
        labels.append({"desc": name, "cents": cents, "day": day, "charged": charged})
    for y, m in MONTHS:
        for pay_day in (14, 28):
            txs.append((date(y, m, pay_day), "PAYROLL DEPOSIT SAMPLE CO", 190000))
        for _ in range(rng.randint(6, 12)):
            txs.append((date(y, m, rng.randint(1, 28)), rng.choice(SHOPS), -rng.randint(300, 9000)))
    dup = rng.random() < 0.25
    if dup:  # one posting exported twice, as some banks do across statement boundaries
        txs.append(rng.choice([t for t in txs if t[2] < 0]))
    txs.sort(key=lambda t: (t[0], t[1]))
    return txs, labels, dup


def money_us(c):
    a = abs(c)
    return f"{'-' if c < 0 else ''}{a // 100:,}.{a % 100:02d}"


def money_eu(c):
    a = abs(c)
    return f"{'-' if c < 0 else ''}{a // 100:,}".replace(",", ".") + f",{a % 100:02d}"


def layout_csv_debit_credit(txs, rng):
    out = ["Date,Description,Debit,Credit,Balance"]
    for d, desc, c in txs:
        out.append(f"{d.isoformat()},{desc},{money_us(-c).replace(',', '') if c < 0 else ''},{money_us(c).replace(',', '') if c > 0 else ''},")
    return "\n".join(out), "csv"


def layout_csv_signed_mdy(txs, rng):
    out = ["Transaction Date,Payee,Amount"]
    for d, desc, c in txs:
        out.append(f"{d.month:02d}/{d.day:02d}/{d.year},\"{desc}\",{money_us(c).replace(',', '')}")
    return "\n".join(out), "csv"


def layout_csv_positive_out_dmy(txs, rng):
    out = ["Date;Details;Withdrawals;Deposits"]
    for d, desc, c in txs:
        out.append(f"{d.day:02d}/{d.month:02d}/{d.year};{desc};{money_eu(-c) if c < 0 else ''};{money_eu(c) if c > 0 else ''}")
    return "\n".join(out), "csv"


def layout_pdf_lines(txs, rng):
    out, bal = ["SAMPLE BANK  CHEQUING STATEMENT", "Date  Description  Amount  Balance"], 300000
    for d, desc, c in txs:
        bal += c
        out.append(f"{MON[d.month - 1]} {d.day:02d}  {desc}  {money_us(c)}  {money_us(bal)}")
    out.append(f"Closing balance  {money_us(bal)}")
    return "\n".join(out), "text"


def layout_pdf_lines_eu(txs, rng):
    out = ["KONTOAUSZUG / STATEMENT", "Datum  Text  Betrag"]
    for d, desc, c in txs:
        out.append(f"{d.day:02d}.{d.month:02d}.{d.year}  {desc}  {money_eu(c)}")
    return "\n".join(out), "text"


def _ocr_noise(line, rng):
    swaps = {"O": "0", "I": "l", "S": "5", "B": "8"}
    head, _, tail = line.rpartition("  ")    # keep the last column mostly intact
    chars = list(head)
    for i, ch in enumerate(chars):
        if ch in swaps and rng.random() < 0.08:
            chars[i] = swaps[ch]
    head = "".join(chars)
    if rng.random() < 0.05:
        head = head.replace("  ", " ", 1)
    return f"{head}  {tail}"


def layout_ocr_noisy(txs, rng):
    out = ["SAMPLE BANK", "Date  Description  Amount"]
    for d, desc, c in txs:
        ln = _ocr_noise(f"{MON[d.month - 1]} {d.day:02d}  {desc}  {money_us(c)}", rng)
        if rng.random() < 0.04:            # a smudged amount the reader must refuse
            ln = ln[:-3] + "~" + ln[-2:]
        out.append(ln)
        if rng.random() < 0.03:
            out.append("|| ~~ . ,")
    return "\n".join(out), "text"


LAYOUTS = {
    "csv-debit-credit-iso": layout_csv_debit_credit,
    "csv-signed-mdy": layout_csv_signed_mdy,
    "csv-positive-out-dmy-eu": layout_csv_positive_out_dmy,
    "pdf-text-lines": layout_pdf_lines,
    "pdf-text-eu-decimal-comma": layout_pdf_lines_eu,
    "ocr-like-noisy-text": layout_ocr_noisy,
}
DATE_CHOICE = {"csv-signed-mdy": "mdy", "csv-positive-out-dmy-eu": "dmy", "pdf-text-eu-decimal-comma": "dmy"}


def _words(s):
    return {w for w in "".join(ch if ch.isalpha() else " " for ch in s.upper()).split() if len(w) >= 4}


def score(found, labels):
    """One to one matching. Among labeled bills within the day and amount tolerance, prefer one that
    shares a name word, then the closest amount, then the closest day."""
    used, correct, amount_exact, named = set(), 0, 0, 0
    for b in found:
        cents = int(round(float(b["amount"]) * 100))
        cands = []
        for i, lab in enumerate(labels):
            if i in used:
                continue
            if abs(b["day"] - lab["day"]) <= 3 and abs(cents - lab["cents"]) <= 0.2 * lab["cents"]:
                same_name = bool(_words(b["name"]) & _words(lab["desc"]))
                cands.append((not same_name, abs(cents - lab["cents"]), abs(b["day"] - lab["day"]), i, same_name))
        if cands:
            *_, best, same_name = min(cands)
            used.add(best)
            correct += 1
            named += same_name
            amount_exact += cents in labels[best]["charged"]
    return correct, amount_exact, named


def run(per_layout=STATEMENTS_PER_LAYOUT, seed=SEED):
    rng = random.Random(seed)
    results = {}
    for name, fn in LAYOUTS.items():
        tot = {"statements": 0, "labeled": 0, "detected": 0, "correct": 0, "amount_is_a_real_charge": 0,
               "asked_for_date_format": 0, "failed": 0, "rows_refused": 0, "duplicate_postings": 0, "name_matches": 0}
        for _ in range(per_layout):
            txs, labels, dup = make_case(rng)
            text, kind = fn(txs, rng)
            out = bills.extract(text, kind)
            if out.get("needs_date_format"):
                tot["asked_for_date_format"] += 1
                out = bills.extract(text, kind, date_format=DATE_CHOICE.get(name, "auto"))
            found = out.get("bills", []) if out.get("ok") else []
            if not out.get("ok"):
                tot["failed"] += 1
            for n in out.get("notes", []):
                if "skipped" in n.lower() or "could not" in n.lower():
                    digits = [int(w) for w in n.split() if w.isdigit()]
                    tot["rows_refused"] += digits[0] if digits else 1
            c, exact, named = score(found, labels)
            tot["name_matches"] += named
            tot["statements"] += 1
            tot["labeled"] += len(labels)
            tot["detected"] += len(found)
            tot["correct"] += c
            tot["amount_is_a_real_charge"] += exact
            tot["duplicate_postings"] += dup
        tot["precision"] = round(tot["correct"] / tot["detected"], 3) if tot["detected"] else None
        tot["recall"] = round(tot["correct"] / tot["labeled"], 3) if tot["labeled"] else None
        results[name] = tot
    allc = {k: sum(r[k] for r in results.values()) for k in ("statements", "labeled", "detected", "correct",
                                                          "asked_for_date_format", "failed", "rows_refused")}
    allc["precision"] = round(allc["correct"] / allc["detected"], 3)
    allc["recall"] = round(allc["correct"] / allc["labeled"], 3)
    return {"seed": seed, "statements_per_layout": per_layout, "layouts": results, "overall": allc}


def main():
    seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else SEED
    res = run(seed=seed)
    print(json.dumps(res, indent=1))
    if "--write" in sys.argv and seed == SEED:
        (ROOT / "evidence" / "importer-benchmark.json").write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
