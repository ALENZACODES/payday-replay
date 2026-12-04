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
                "cashback", "cash back", "interest paid", "salary", "direct dep", "e-transfer received",
                "transfer from", "from savings", "from chequing", "from checking", "incoming", "transfer in", "etransfer from",
                "e-transfer from", "money received")
SKIP_WORDS = ("balance", "total", "subtotal", "opening", "closing", "payment received", "payment - thank",
              "interest charged", "statement")
MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}

# One grammar for amounts, used for CSV cells, PDF text, OCR text and single invoices.
#   North American: 950.00  1,234.56  1,234,567.89      European: 950,00  1.234,56  1.234.567,89
# Anything else (12,3456  1,23,456  1.234,5678) is not an amount and is refused, never guessed.
_US_DEC = r"(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}"
_EU_DEC = r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}"
_MONEY = re.compile(r"(?<![\d.,])\(?-?\$?\s?(?:" + _US_DEC + "|" + _EU_DEC + r")(?![\d]|[.,]\d)\)?-?(?:\s?(?:CR|DR))?", re.I)
_NUMBERISH = re.compile(r"(?<![\d.,])\d[\d.,]*[.,]\d+(?!\d)")
_DATE_PATTERNS = [
    re.compile(r"\b(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})\b"),                       # 2026-01-05
    re.compile(r"\b(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})\b"),                 # 01/05/2026
    re.compile(r"\b([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?(?:\s+(\d{4}))?\b"),   # Jan 5, 2026
    re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3})[a-z]*\.?(?:,?\s+(\d{4}))?\b"),   # 5 Jan 2026
]


# ---------- amounts and dates ----------

def _plain_number(clean: str):
    """Digits with the right separators as a plain 1234.56 string, or None when the grouping is not an amount.

    Accepted: 950, 950.5, 950.00, 1,234, 1,234.56, 950,00, 950,5, 1.234,56. A comma before one or two
    final digits is the decimal point. A comma before three digits is a thousands separator.
    """
    if re.fullmatch(r"\d+(?:\.\d{1,2})?", clean):
        return clean
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?", clean):
        return clean.replace(",", "")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+,\d{1,2}", clean) or re.fullmatch(r"\d+,\d{1,2}", clean):
        return clean.replace(".", "").replace(",", ".")
    return None


def parse_amount(text: str):
    """Return signed cents, or None. Brackets, trailing minus and DR mean money out."""
    t = str(text).strip()
    if not t:
        return None
    neg = t.startswith("(") and t.endswith(")") or t.endswith("-") or t.startswith("-") or bool(re.search(r"\bDR$", t, re.I))
    clean = re.sub(r"[()$\s]|CR$|DR$|^-|-$", "", t, flags=re.I)
    clean = _plain_number(clean)
    if clean is None:
        return None
    try:
        cents = to_cents(clean)
    except ValueError:
        return None
    return -cents if neg else cents


def amount_mark(text: str) -> str:
    """'CR' or 'DR' when the amount carries an explicit credit or debit marker, else ''."""
    m = re.search(r"\b(CR|DR)\s*$", str(text).strip(), re.I)
    return m.group(1).upper() if m else ""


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


def date_order(texts) -> str:
    """How the numeric dates in these cells or lines must be read.

    'dmy' or 'mdy' when some date can only be read one way (25/03/2026 or 03/25/2026),
    'conflict' when both kinds appear, 'ambiguous' when every slash date could be either
    (05/01/2026), and 'none' when there are no slash dates (ISO and month names need no choice).
    """
    dmy = mdy = amb = False
    for t in texts:
        if _DATE_PATTERNS[0].search(t):
            continue
        m = _DATE_PATTERNS[1].search(t)
        if not m:
            continue
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12 and b <= 12:
            dmy = True
        elif b > 12 and a <= 12:
            mdy = True
        elif a <= 12 and b <= 12 and a != b:
            amb = True
    if dmy and mdy:
        return "conflict"
    if dmy:
        return "dmy"
    if mdy:
        return "mdy"
    return "ambiguous" if amb else "none"


def _prefer_dmy(texts, date_format):
    """(prefer_dmy, order) for a file. An explicit choice from the user wins."""
    if date_format in ("dmy", "mdy"):
        return date_format == "dmy", "chosen"
    order = date_order(texts)
    return order == "dmy", order


# ---------- payees ----------

def payee_key(desc: str) -> str:
    s = desc.upper()
    s = re.sub(r"\b(POS|PURCHASE|PAYMENT|PREAUTHORIZED|PRE-AUTH|DEBIT|ONLINE|BILL PAYMENT|E-TRANSFER|INTERAC|VISA|DEBIT CARD)\b", " ", s)
    s = re.sub(r"[#*]\s?\d+|\b\d[\d-]*\b|[^A-Z ]", " ", s)
    words = [w for w in s.split() if len(w) > 1]
    return " ".join(words[:3])


def ident_key(desc: str) -> str:
    """Like payee_key but keeps short numbers (Unit 1, Unit 2) and every word, so two bills to the
    same landlord are told apart. Store numbers after # and long reference numbers are dropped."""
    s = desc.upper()
    s = re.sub(r"\b(POS|PURCHASE|PAYMENT|PREAUTHORIZED|PRE-AUTH|DEBIT|ONLINE|BILL PAYMENT|E-TRANSFER|INTERAC|VISA|DEBIT CARD)\b", " ", s)
    s = re.sub(r"[#*]\s?\d+|\b\d{5,}\b|[^A-Z0-9 ]", " ", s)
    return " ".join(w for w in s.split() if len(w) > 1 or w.isdigit())[:60]


_OCR_FOLD = str.maketrans({"0": "O", "1": "I", "5": "S", "8": "B", "|": "I", "L": "I"})


def ocr_fold(desc: str) -> str:
    """A payee name with the usual photo-reading mix-ups folded away (0/O, 1/l/I, 5/S, 8/B) and
    spaces dropped, so "N0RTHLIGHT HYDRO" and "NORTHLIGHT HYDRO" compare equal. Only used to join
    two name groups that never share a month, never to split or rename anything."""
    s = re.sub(r"[#*]\s?\d+", " ", desc.upper())
    s = re.sub(r"\b(POS|PURCHASE|PAYMENT|PREAUTHORIZED|PRE-AUTH|DEBIT|ONLINE|BILL PAYMENT|E-TRANSFER|INTERAC|VISA|DEBIT CARD)\b", " ", s)
    return re.sub(r"[^A-Z]", "", s.translate(_OCR_FOLD))


def _join_ocr_variants(groups: dict) -> dict:
    """Join name groups that are the same payee read slightly differently (see ocr_fold).
    Two groups are joined only when their folded names match exactly and they have no month in
    common, so two real bills that both post every month are never merged."""
    keys = sorted(groups, key=lambda k: (-len(groups[k]), k))
    out: dict[str, list] = {}
    folded: dict[str, str] = {}
    for k in keys:
        f = ocr_fold(groups[k][0]["desc"])
        target = folded.get(f) if len(f) >= 6 else None
        if target is not None:
            months_a = {(r.get("year"), r["month"]) for r in out[target]}
            months_b = {(r.get("year"), r["month"]) for r in groups[k]}
            if not months_a & months_b:
                out[target].extend(groups[k])
                continue
        out[k] = list(groups[k])
        folded.setdefault(f, k)
    return out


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
    return {"month": d[0], "day": d[1], "year": d[2], "desc": desc, "cents": cents, "mark": amount_mark(first.group(0))}


def _flip(rows):
    return [dict(r, cents=-r["cents"]) for r in rows]


def _bill_score(rows):
    """How much a reading of the file looks like real bills: confidence points, plus extra for bill words."""
    pts = {"high": 3, "medium": 2, "low": 1}
    return sum(pts[b["confidence"]] + (2 if _keyword(b["name"]) and b["confidence"] != "low" else 0)
               for b in detect_recurring(rows))


def orient(rows, notes, sign="auto"):
    """Make money out negative. Returns (rows, how) where how is 'marked', 'negative' or 'positive'.

    1. CR and DR markers on the amounts are explicit, so they are never reversed.
    2. The user can say whether money out is written with a minus sign ('negative') or as a
       plain positive number ('positive', the usual card export).
    3. Otherwise try both readings and keep the one that finds real bills. If neither finds
       any, fall back on the sign in the majority. This is only a suggestion; the screen says
       which reading was used and lets the user change it.
    """
    marks = {r.get("mark") for r in rows} - {""}
    if marks:
        out = []
        for r in rows:
            c = abs(r["cents"])
            m = r.get("mark")
            if m == "CR":
                pass
            elif m == "DR":
                c = -c
            elif marks == {"CR"}:
                c = -c          # only credits are marked, so unmarked amounts are charges
            elif marks == {"DR"}:
                pass            # only debits are marked, so unmarked amounts are credits
            else:
                c = r["cents"] if r["cents"] < 0 else -c
            out.append(dict(r, cents=c))
        notes.append("This file marks amounts CR or DR, so those markers were used as written.")
        return out, "marked"
    if sign == "negative":
        return rows, "negative"
    if sign == "positive":
        return _flip(rows), "positive"
    flipped = _flip(rows)
    a, b = _bill_score(rows), _bill_score(flipped)
    if b > a:
        use = "positive"
    elif a > b:
        use = "negative"
    else:
        pos = sum(1 for r in rows if r["cents"] > 0)
        neg = sum(1 for r in rows if r["cents"] < 0)
        use = "positive" if pos > neg else "negative"
    if use == "positive":
        notes.append("Amounts were read as positive numbers meaning money out. If this is a bank account export, set Money out to a minus sign.")
        return flipped, "positive"
    if any(r["cents"] > 0 for r in rows) and any(r["cents"] < 0 for r in rows):
        notes.append("Minus amounts were read as money out. If this is a card export, set Money out to a plus number.")
    return rows, "negative"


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


def _unreadable_line(line: str, prefer_dmy: bool) -> bool:
    """A dated line whose only amounts are malformed, such as 12,3456. It is skipped and counted, never guessed."""
    d = find_dates(line, prefer_dmy)
    if not d or _MONEY.search(line):
        return False
    rest = line[: d[3][0]] + " " + line[d[3][1]:]
    return bool(_NUMBERISH.search(rest))


def _skipped_note(n: int) -> str:
    return (f"{n} row{'s were' if n != 1 else ' was'} skipped because the amount could not be read safely "
            "(for example 12,3456). Check them by hand.")


def rows_from_text(text: str, date_format: str = "auto"):
    """Rows (signs not yet settled), the date reading used, and how many dated lines had an unreadable amount."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    dmy, order = _prefer_dmy(lines, date_format)
    rows, unreadable = [], 0
    for ln in lines[:MAX_ROWS]:
        r = _split_text_line(ln, dmy)
        if r:
            rows.append(r)
        elif _unreadable_line(ln, dmy):
            unreadable += 1
    return rows, order, unreadable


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


def rows_from_csv(text: str, date_format: str = "auto"):
    """Rows, notes, and info: {"order": how dates read, "single": True if one signed amount column}."""
    sample = text[:4000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    table = [r for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)]
    if not table:
        return [], ["The file has no rows."], {"order": "none", "single": False}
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
        return [], notes + ["Could not find a date, a description and an amount column."], {"order": "none", "single": False}
    dmy, order = _prefer_dmy([r[di] for r in body if di < len(r)], date_format)
    out, signs = [], []
    unreadable = 0
    for r in body[:MAX_ROWS]:
        if max(di, si) >= len(r):
            continue
        d = find_dates(r[di], dmy)
        if not d:
            continue
        mark = ""
        if ai is not None and ai < len(r):
            cents = parse_amount(r[ai])
            mark = amount_mark(r[ai])
        else:
            deb = parse_amount(r[dbi]) if dbi is not None and dbi < len(r) else None
            cre = parse_amount(r[cri]) if cri is not None and cri < len(r) else None
            cents = -abs(deb) if deb else (abs(cre) if cre else None)
        if not cents:
            if ai is not None and ai < len(r) and r[ai].strip() and parse_amount(r[ai]) is None:
                unreadable += 1
            continue
        desc = re.sub(r"\s+", " ", r[si]).strip()
        if not desc:
            continue
        out.append({"month": d[0], "day": d[1], "year": d[2], "desc": desc, "cents": cents, "mark": mark})
    if unreadable:
        notes.append(_skipped_note(unreadable))
    # With one amount column the sign convention is settled later, in orient().
    return out, notes, {"order": order, "single": ai is not None}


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


def _per_month(rs):
    counts: dict = {}
    for r in rs:
        counts[(r["year"], r["month"])] = counts.get((r["year"], r["month"]), 0) + 1
    return counts


def _split_group(rs):
    """Several charges a month under one payee name. If they split cleanly by a longer name or a
    unit number (Unit 1, Unit 2), return one group per bill. Otherwise return None."""
    subs: dict[str, list] = {}
    for r in rs:
        subs.setdefault(ident_key(r["desc"]) or payee_key(r["desc"]), []).append(r)
    if len(subs) < 2:
        return None
    for g in subs.values():
        counts = _per_month(g)
        if len(counts) < 2 or max(counts.values()) > 1:
            return None
    return subs


def detect_recurring(rows):
    """Group outflows by payee and keep the ones that look like monthly bills.

    Two different bills are never merged: when one payee name has several charges in the same
    month, the group is split by unit or account number if that separates them cleanly, and
    otherwise it is reported once with a CHECK warning instead of being collapsed silently.
    """
    groups: dict[str, list] = {}
    rows = _assign_years([dict(r) for r in rows])
    for r in rows:
        if r["cents"] >= 0 or any(w in r["desc"].lower() for w in INCOME_WORDS):
            continue
        key = payee_key(r["desc"])
        if not key:
            continue
        groups.setdefault(key, []).append(r)
    groups = _join_ocr_variants(groups)
    work: list[tuple[str, list, bool]] = []     # (name key, rows, shares the month with another charge)
    for key, rs in groups.items():
        if max(_per_month(rs).values()) >= 2:
            subs = _split_group(rs)
            if subs:
                work.extend((k, g, False) for k, g in subs.items())
                continue
            work.append((key, rs, True))
        else:
            work.append((key, rs, False))
    bills = []
    for key, rs, crowded in work:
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
        if crowded:
            worst = max(_per_month(rs).values())
            conf, why = "low", f"{worst} charges in one month under this name, check whether they are separate bills"
        elif not kw and "transfer" in " ".join(r["desc"] for r in rs).lower() and conf != "low":
            conf, why = "low", why + ", but it is a transfer, check it is a real bill"
        day = median_low([r["day"] for r in rs])
        amt = median_low(amounts) if len(months) >= 2 else amounts[-1]   # an amount that was really charged
        name = _nice_name(rs[-1]["desc"]) if not key.split()[-1:] or key == payee_key(rs[-1]["desc"]) else key.title()[:40]
        bills.append({
            "name": name,
            "amount": f"{amt // 100}.{amt % 100:02d}",
            "day": max(1, min(31, day)),
            "confidence": conf,
            "why": why,
            "count": len(rs),
        })
    # Never hand back two rows with the same name: they would look like one bill in the register.
    seen: dict[str, int] = {}
    for b in bills:
        n = b["name"].lower()
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            b["name"] = f"{b['name'][:36]} {seen[n]}"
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


def _read(text: str, kind: str, sign: str, date_format: str) -> dict:
    notes = []
    if kind == "csv":
        rows, notes, info = rows_from_csv(text, date_format)
        order, single = info["order"], info["single"]
        if not rows and not notes:
            notes = ["No dated rows were found."]
    else:
        rows, order, unreadable = rows_from_text(text, date_format)
        if unreadable:
            notes.append(_skipped_note(unreadable))
        single = True
    how = None
    if rows and single:
        rows, how = orient(rows, notes, sign)
    bills = detect_recurring(rows)
    if not bills and kind != "csv":
        bills = _invoice(text)
        if bills:
            notes.append("This looks like a single bill, not a statement.")
    meta = {"rows": len(rows), "date_order": order, "money_out": how}
    if not bills:
        why = notes[-1] if notes and not rows else "No recurring bills were found."
        return dict(meta, ok=False, errors=[why if why.endswith(".") else why + "."])
    return dict(meta, ok=True, bills=bills[:60], notes=notes)


def _brief(out: dict) -> str:
    if not out.get("ok"):
        return "no bills found"
    top = [f"{b['name']} ${b['amount']} on day {b['day']}" for b in out["bills"][:3]]
    return "; ".join(top) + (f" and {len(out['bills']) - 3} more" if len(out["bills"]) > 3 else "")


def extract(text: str, kind: str = "csv", sign: str = "auto", date_format: str = "auto") -> dict:
    """kind is 'csv' for spreadsheet exports and 'text' for lines read from a PDF or a photo.

    sign: 'auto', 'negative' (money out has a minus sign) or 'positive' (money out is a plain number).
    date_format: 'auto', 'mdy' or 'dmy'. When the dates could be read either way and the two
    readings find different bills, nothing is guessed: the result has needs_date_format set and
    a short description of what each reading would find, so the user can pick one.
    """
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "errors": ["The file is empty."]}
    if len(text) > MAX_CHARS:
        return {"ok": False, "errors": ["The file is too large to read here."]}
    sign = sign if sign in ("negative", "positive") else "auto"
    date_format = date_format if date_format in ("mdy", "dmy") else "auto"
    out = _read(text, kind, sign, date_format)
    if date_format == "auto" and out["date_order"] in ("ambiguous", "conflict"):
        a, b = _read(text, kind, sign, "mdy"), _read(text, kind, sign, "dmy")
        key = lambda o: [(x["name"], x["amount"], x["day"], x["confidence"]) for x in o.get("bills", [])]
        if key(a) != key(b):
            return {"ok": False, "needs_date_format": True, "rows": out["rows"], "date_order": out["date_order"],
                    "errors": ["The dates in this file can be read two ways, and the bills found depend on which. "
                               "Choose month/day/year or day/month/year below. "
                               f"Month first would find: {_brief(a)}. Day first would find: {_brief(b)}."],
                    "choices": {"mdy": _brief(a), "dmy": _brief(b)}}
        out = a
    return out


# ---------- build a month from a bank file (session 17, part C) ----------
# Pure helpers added beside extract(). They reuse the same reading and detection and never change
# what extract returns for any input. Money stays in cents via decimal.Decimal (model.to_cents).

def _rows_and_bills(text: str, kind: str, sign: str, date_format: str):
    """The parsed rows and the detected bills, read exactly as _read does for a CSV or text file.

    Returns (rows, bills). Raises ValueError with a readable message on anything unreadable, so the
    caller can report it. This shares _read's reading steps but keeps its own copy of the rows so
    nothing extract computes is disturbed.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The file is empty.")
    if len(text) > MAX_CHARS:
        raise ValueError("The file is too large to read here.")
    sign = sign if sign in ("negative", "positive") else "auto"
    date_format = date_format if date_format in ("mdy", "dmy") else "auto"
    if kind == "csv":
        rows, notes, info = rows_from_csv(text, date_format)
        order, single = info["order"], info["single"]
    else:
        rows, order, _unreadable = rows_from_text(text, date_format)
        single = True
    if rows and single:
        rows, _how = orient(rows, [], sign)
    rows = _assign_years([dict(r) for r in rows])
    bills = detect_recurring(rows)
    return rows, bills


def build_month(text: str, kind: str, sign: str, date_format: str, start_balance) -> dict:
    """Build a 30-day month from a bank file: every high/medium-confidence recurring bill as a fixed
    expense on its usual day, and every deposit a recurring payer made in the most recent calendar
    month of the file as a paycheck that can be late on the day it arrived. No flexible purchase is
    added; the given start balance is kept verbatim. The result is a plain scenario dict that passes
    model.parse_scenario.

    A recurring payer is one whose money-in rows (positive cents, or income words) share a payee_key
    across two or more distinct calendar months. Deposits in only one month give no paychecks.
    """
    rows, found = _rows_and_bills(text, kind, sign, date_format)

    # Bills: keep high and medium confidence only, as fixed expenses on their usual day (clamped).
    bill_txs = []
    for i, b in enumerate(found):
        if b["confidence"] not in ("high", "medium"):
            continue
        day = max(1, min(30, int(b["day"])))
        bill_txs.append({
            "id": f"bill{i}",
            "label": b["name"][:40],
            "amount": f"-{b['amount']}",   # b['amount'] is a positive dollar string
            "day": day,
            "kind": "fixed",
        })

    # Deposits: money-in rows grouped by payee_key; a payer counts when it appears in two or more
    # distinct calendar months. Paychecks are that payer's deposits in the most recent month.
    groups: dict[str, list] = {}
    for r in rows:
        is_income = r["cents"] > 0 or any(w in r["desc"].lower() for w in INCOME_WORDS)
        if not is_income or r["cents"] <= 0:
            continue
        key = payee_key(r["desc"])
        if not key:
            continue
        groups.setdefault(key, []).append(r)

    income_txs = []
    idx = 0
    for key, rs in groups.items():
        months = {(r["year"], r["month"]) for r in rs}
        if len(months) < 2:
            continue   # a one-month payer is not a recurring paycheck
        most_recent = max(months)   # (year, month); None years sort low, real years win
        for r in rs:
            if (r["year"], r["month"]) != most_recent:
                continue
            day = max(1, min(30, int(r["day"])))
            cents = r["cents"]
            income_txs.append({
                "id": f"pay{idx}",
                "label": _nice_name(r["desc"])[:40],
                "amount": f"{cents // 100}.{cents % 100:02d}",
                "day": day,
                "kind": "income",
                "delayable": True,
            })
            idx += 1

    scenario = {
        "name": "Built from your file",
        "start_balance": str(start_balance),
        "horizon_days": 30,
        "ghost_delay_days": 2,
        "transactions": bill_txs + income_txs,
    }
    return scenario


def run_build_month(text: str, kind: str = "csv", sign: str = "auto",
                    date_format: str = "auto", start_balance: str = "0.00") -> str:
    """Browser-callable wrapper around build_month; always returns JSON text and never raises.

    Returns {"ok": True, "scenario": {...}, "bills": N, "paychecks": M} or {"ok": False, errors}.
    The scenario is validated through model.parse_scenario so the browser only ever loads a month
    the engine accepts.
    """
    import json as _json
    try:
        sc = build_month(text, kind, sign, date_format, start_balance)
    except Exception as e:  # noqa: BLE001 — the browser must get a message, never a crash
        return _json.dumps({"ok": False, "errors": [f"Could not build a month: {e}"]})
    try:
        from model import parse_scenario
        parse_scenario(sc)
    except Exception as e:  # noqa: BLE001
        return _json.dumps({"ok": False, "errors": [f"The built month is not valid: {e}"]})
    bills_n = sum(1 for t in sc["transactions"] if t["kind"] == "fixed")
    pay_n = sum(1 for t in sc["transactions"] if t["kind"] == "income")
    return _json.dumps({"ok": True, "scenario": sc, "bills": bills_n, "paychecks": pay_n})
