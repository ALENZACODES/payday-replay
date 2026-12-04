"""Find recurring bills in a bank or card export. Standard library only.

Input is CSV text, or plain text lines pulled from a PDF or a photo by the browser.
Output is a short list of likely bills, each with a name, an amount, a due day and a
confidence. Nothing here changes a scenario. The browser shows the list for review,
and api.add_bills sends the chosen rows through the same validation as a save file.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import date
from statistics import median, median_low

from model import to_cents

MAX_CHARS = 2_000_000
MAX_ROWS = 5000
KEYWORDS = (
    "rent", "mortgage", "hydro", "electric", "utilit", "water", "gas bill", "phone", "wireless", "mobile",
    "internet", "cable", "insurance", "loan", "lease", "credit card", "visa", "mastercard", "amex",
    "tuition", "subscription", "gym", "storage", "line of credit",
)
# Money coming in, or a payment on the card itself. Never a bill, whatever the sign says.
INCOME_WORDS = ("payroll", "deposit", "payment received", "payment thank", "thank you", "refund", "reversal",
                "cashback", "cash back", "interest paid", "salary", "direct dep", "e-transfer received")
SKIP_WORDS = ("balance", "total", "subtotal", "opening", "closing", "payment received", "payment - thank",
              "interest charged", "statement")
MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}

_MONEY = re.compile(r"\(?-?\$?\s?\d{1,3}(?:,\d{3})*\.\d{2}\)?-?(?:\s?(?:CR|DR))?|\(?-?\$?\s?\d+\.\d{2}\)?-?(?:\s?(?:CR|DR))?", re.I)
_DATE_PATTERNS = [
    re.compile(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b"),                       # 2026-01-05
    re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b"),                 # 01/05/2026
    re.compile(r"\b([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?(?:\s+(\d{4}))?\b"),   # Jan 5, 2026
    re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3})[a-z]*\.?(?:,?\s+(\d{4}))?\b"),   # 5 Jan 2026
]


# ---------- amounts and dates ----------

def parse_amount(text: str):
    """Return signed cents, or None. Brackets, trailing minus and DR mean money out."""
    t = str(text).strip()
    if not t:
        return None
    neg = t.startswith("(") and t.endswith(")") or t.endswith("-") or t.startswith("-") or bool(re.search(r"\bDR$", t, re.I))
    clean = re.sub(r"[()$\s,]|CR$|DR$|^-|-$", "", t, flags=re.I)
    if not re.fullmatch(r"\d+(?:\.\d{1,2})?", clean):
        return None
    try:
        cents = to_cents(clean)
    except ValueError:
        return None
    return -cents if neg else cents


def _valid(y, m, d):
    try:
        date(y, m, d)
        return True
    except ValueError:
        return False


def find_dates(text: str, prefer_dmy: bool = False):
    """Return (month, day, year or None, span) for the first date in text, or None."""
    for pat_i, pat in enumerate(_DATE_PATTERNS):
        m = pat.search(text)
        if not m:
            continue
        g = m.groups()
        try:
            if pat_i == 0:
                y, mo, d = int(g[0]), int(g[1]), int(g[2])
            elif pat_i == 1:
                a, b, y = int(g[0]), int(g[1]), int(g[2])
                y = y + 2000 if y < 100 else y
                if a > 12:
                    d, mo = a, b
                elif b > 12:
                    mo, d = a, b
                else:
                    mo, d = (b, a) if prefer_dmy else (a, b)
            elif pat_i == 2:
                mo = MONTHS.get(g[0].lower()); d = int(g[1]); y = int(g[2]) if g[2] else None
                if not mo:
                    continue
            else:
                d = int(g[0]); mo = MONTHS.get(g[1].lower()); y = int(g[2]) if g[2] else None
                if not mo:
                    continue
        except ValueError:
            continue
        if not (1 <= mo <= 12 and 1 <= d <= 31):
            continue
        if y is not None and not _valid(y, mo, d):
            continue
        return mo, d, y, m.span()
    return None


def _dmy_evidence(texts) -> bool:
    """True when the file has a day first date that can only be day first (13/05/2026)."""
    for t in texts:
        m = re.search(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b", t)
        if m and int(m.group(1)) > 12:
            return True
    return False


# ---------- payees ----------

def payee_key(desc: str) -> str:
    s = desc.upper()
    s = re.sub(r"\b(POS|PURCHASE|PAYMENT|PREAUTHORIZED|PRE-AUTH|DEBIT|ONLINE|BILL PAYMENT|E-TRANSFER|INTERAC|VISA|DEBIT CARD)\b", " ", s)
    s = re.sub(r"[#*]\s?\d+|\b\d[\d-]*\b|[^A-Z ]", " ", s)
    words = [w for w in s.split() if len(w) > 1]
    return " ".join(words[:3])


def _nice_name(desc: str) -> str:
    key = payee_key(desc) or desc.strip().upper()
    return key.title()[:40] or "Bill"


def _keyword(desc: str):
    low = desc.lower()
    for k in KEYWORDS:
        if k in low:
            return k
    return None


# ---------- rows ----------

def _split_text_line(line: str, prefer_dmy: bool):
    """A date, a description and the first money amount on one line of statement text."""
    low = line.lower()
    if any(w in low for w in SKIP_WORDS):
        return None
    d = find_dates(line, prefer_dmy)
    if not d:
        return None
    money = list(_MONEY.finditer(line))
    money = [m for m in money if not (d[3][0] <= m.start() < d[3][1])]
    if not money:
        return None
    first = money[0]
    cents = parse_amount(first.group(0))
    if cents is None or cents == 0:
        return None
    desc = (line[: d[3][0]] + " " + line[d[3][1]: first.start()]).strip(" -:|\t")
    desc = re.sub(r"\s+", " ", desc)
    if not desc:
        return None
    return {"month": d[0], "day": d[1], "year": d[2], "desc": desc, "cents": cents}


def _orient(rows, notes):
    """Bank files write money out as negative; card exports write charges as positive.
    Count the signs: if positives outnumber negatives, flip them so outflows are negative."""
    pos = sum(1 for r in rows if r["cents"] > 0)
    neg = sum(1 for r in rows if r["cents"] < 0)
    if pos > neg:
        notes.append("Most amounts were positive, so positive amounts were treated as money out.")
        for r in rows:
            r["cents"] = -r["cents"]


def _assign_years(rows):
    """Give every row a year so Nov, Dec, Jan lines count as three months in a row.

    Rows keep a real year when the file has one. Otherwise the year steps forward when the
    month wraps from Dec to Jan going down the file, or back when it wraps the other way
    (newest first files). Only differences between rows matter, so the starting year is arbitrary.
    """
    cur, prev = None, None
    for r in rows:
        if r["year"]:
            cur = r["year"]
        else:
            if cur is None:
                cur = 2000
            elif prev is not None and r["month"] < prev - 6:
                cur += 1
            elif prev is not None and r["month"] > prev + 6:
                cur -= 1
            r["year"] = cur
        prev = r["month"]
    return rows


def rows_from_text(text: str):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    dmy = _dmy_evidence(lines)
    rows = []
    for ln in lines[:MAX_ROWS]:
        r = _split_text_line(ln, dmy)
        if r:
            rows.append(r)
    if rows:
        _orient(rows, [])     # statement text often has no minus signs at all
    return rows


_DATE_HEADS = ("transaction date", "trans date", "post date", "posted", "posting", "date")
_DESC_HEADS = ("description", "payee", "merchant", "details", "name", "memo", "narrative", "particulars", "transaction")
_AMT_HEADS = ("amount", "cad", "usd", "value", "sum")
_DEBIT_HEADS = ("debit", "withdrawal", "money out", "paid out", "charge")
_CREDIT_HEADS = ("credit", "deposit", "money in", "paid in")


def _find_col(header, names, taken=()):
    """Index of the column whose header matches a name, trying names in priority order.
    A column that already has another job (taken) is never reused."""
    for exact in (True, False):
        for n in names:
            for i, h in enumerate(header):
                if i in taken:
                    continue
                hl = h.strip().lower()
                if (exact and (hl == n or hl.startswith(n))) or (not exact and n in hl):
                    return i
    return None


def rows_from_csv(text: str):
    sample = text[:4000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    table = [r for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)]
    if not table:
        return [], ["The file has no rows."]
    notes = []
    header = table[0]
    has_header = sum(_find_col(header, names) is not None for names in (_DATE_HEADS, _DESC_HEADS, _AMT_HEADS, _DEBIT_HEADS)) >= 2 \
        and not any(find_dates(c) and parse_amount(c) is not None for c in header)
    body = table[1:] if has_header else table
    ncol = max(len(r) for r in table)
    if has_header:
        di = _find_col(header, _DATE_HEADS)
        taken = {di}
        si = _find_col(header, _DESC_HEADS, taken); taken.add(si)
        ai = _find_col(header, _AMT_HEADS, taken); taken.add(ai)
        dbi = _find_col(header, _DEBIT_HEADS, taken); taken.add(dbi)
        cri = _find_col(header, _CREDIT_HEADS, taken)
    else:
        di = si = ai = dbi = cri = None
        notes.append("No header row found, so columns were guessed from the data.")
    probe = body[:50]
    # Guess whatever the header did not name.
    if di is None:
        for c in range(ncol):
            vals = [r[c] for r in probe if c < len(r) and r[c].strip()]
            if vals and sum(1 for v in vals if find_dates(v)) >= 0.8 * len(vals):
                di = c; break
    if ai is None and dbi is None:
        for c in range(ncol):
            if c == di:
                continue
            vals = [r[c] for r in probe if c < len(r) and r[c].strip()]
            if vals and sum(1 for v in vals if parse_amount(v) is not None) >= 0.8 * len(vals) \
                    and any("." in v for v in vals):
                ai = c; break
    if si is None:
        best, best_c = 0, None
        for c in range(ncol):
            if c in (di, ai, dbi, cri):
                continue
            vals = [r[c] for r in probe if c < len(r)]
            score = sum(len(v) for v in vals if re.search(r"[A-Za-z]{3}", v))
            if score > best:
                best, best_c = score, c
        si = best_c
    if di is None or si is None or (ai is None and dbi is None):
        return [], notes + ["Could not find a date, a description and an amount column."]
    dmy = _dmy_evidence([r[di] for r in body if di < len(r)])
    out, signs = [], []
    for r in body[:MAX_ROWS]:
        if max(di, si) >= len(r):
            continue
        d = find_dates(r[di], dmy)
        if not d:
            continue
        if ai is not None and ai < len(r):
            cents = parse_amount(r[ai])
        else:
            deb = parse_amount(r[dbi]) if dbi is not None and dbi < len(r) else None
            cre = parse_amount(r[cri]) if cri is not None and cri < len(r) else None
            cents = -abs(deb) if deb else (abs(cre) if cre else None)
        if not cents:
            continue
        desc = re.sub(r"\s+", " ", r[si]).strip()
        if not desc:
            continue
        out.append({"month": d[0], "day": d[1], "year": d[2], "desc": desc, "cents": cents})
        signs.append(cents < 0)
    # One amount column: whichever sign is in the majority is money out.
    if ai is not None:
        _orient(out, notes)
    return out, notes


# ---------- recurring bills ----------

def _month_index(r):
    return (r["year"] or 0) * 12 + r["month"]


def _gap_days(a, b):
    """Rough days between two rows. Without a year, fall back on month and day only."""
    if a["year"] and b["year"]:
        try:
            return (date(b["year"], b["month"], min(b["day"], 28)) - date(a["year"], a["month"], min(a["day"], 28))).days
        except ValueError:
            return None
    return (b["month"] - a["month"]) % 12 * 30 + (b["day"] - a["day"])


def detect_recurring(rows):
    """Group outflows by payee and keep the ones that look like monthly bills."""
    groups: dict[str, list] = {}
    rows = _assign_years([dict(r) for r in rows])
    for r in rows:
        if r["cents"] >= 0 or any(w in r["desc"].lower() for w in INCOME_WORDS):
            continue
        key = payee_key(r["desc"])
        if not key:
            continue
        groups.setdefault(key, []).append(r)
    bills = []
    for key, rs in groups.items():
        rs.sort(key=lambda r: (r["year"] or 0, r["month"], r["day"]))
        months = {(r["year"], r["month"]) for r in rs}
        kw = _keyword(" ".join(r["desc"] for r in rs))
        amounts = [-r["cents"] for r in rs]
        mid = median_low(amounts)
        stable = all(abs(a - mid) <= max(100, 0.02 * mid) for a in amounts)
        near = all(abs(a - mid) <= 0.35 * mid for a in amounts)
        gaps = [g for g in (_gap_days(a, b) for a, b in zip(rs, rs[1:])) if g is not None and g > 3]
        monthly = bool(gaps) and 24 <= median(gaps) <= 38
        if len(months) >= 2 and monthly:
            if len(months) >= 3 and stable:
                conf, why = "high", f"{len(months)} months, same amount"
            elif stable or (kw and near):
                conf, why = "medium", f"{len(months)} months" + (", same amount" if stable else ", amount changes a little")
            elif kw:
                conf, why = "low", f"{len(months)} months, amount changes a lot"
            else:
                continue  # spending that happens monthly but is not a fixed bill
        elif kw:
            conf, why = "low", f"looks like a bill ({kw}) but seen once"
        else:
            continue
        day = median_low([r["day"] for r in rs])
        amt = median_low(amounts) if len(months) >= 2 else amounts[-1]   # an amount that was really charged
        bills.append({
            "name": _nice_name(rs[-1]["desc"]),
            "amount": f"{amt // 100}.{amt % 100:02d}",
            "day": max(1, min(31, day)),
            "confidence": conf,
            "why": why,
            "count": len(rs),
        })
    order = {"high": 0, "medium": 1, "low": 2}
    bills.sort(key=lambda b: (order[b["confidence"]], b["day"], b["name"]))
    return bills


def _invoice(text: str):
    """A single invoice or bill: look for an amount due and a due date."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    amt = due = None
    for ln in lines:
        low = ln.lower()
        if amt is None and any(k in low for k in ("amount due", "total due", "balance due", "minimum payment", "total amount")):
            m = _MONEY.search(ln)
            if m:
                amt = parse_amount(m.group(0))
        if due is None and "due" in low:
            d = find_dates(ln)
            if d:
                due = d[1]
    if not amt or amt <= 0 or due is None:
        return []
    name = next((ln for ln in lines if re.search(r"[A-Za-z]{3}", ln) and not _MONEY.search(ln)), "Bill")
    return [{"name": re.sub(r"\s+", " ", name).title()[:40], "amount": f"{amt // 100}.{amt % 100:02d}",
             "day": due, "confidence": "low", "why": "one invoice, check the name and day", "count": 1}]


def extract(text: str, kind: str = "csv") -> dict:
    """kind is 'csv' for spreadsheet exports and 'text' for lines read from a PDF or a photo."""
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "errors": ["The file is empty."]}
    if len(text) > MAX_CHARS:
        return {"ok": False, "errors": ["The file is too large to read here."]}
    notes = []
    if kind == "csv":
        rows, notes = rows_from_csv(text)
        if not rows and not notes:
            notes = ["No dated rows were found."]
    else:
        rows = rows_from_text(text)
    bills = detect_recurring(rows)
    if not bills and kind != "csv":
        bills = _invoice(text)
        if bills:
            notes.append("This looks like a single bill, not a statement.")
    if not bills:
        why = notes[-1] if notes and not rows else "No recurring bills were found."
        return {"ok": False, "errors": [why if why.endswith(".") else why + "."], "rows": len(rows)}
    return {"ok": True, "bills": bills[:60], "rows": len(rows), "notes": notes}
