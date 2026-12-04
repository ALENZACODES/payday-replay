"""Property test for the bill importer: a bill planted in a generated export comes back.

Hypothesis builds a bank export with one known monthly bill, some one-off spending and a paycheck,
in several real world shapes (header names, sign conventions, date styles). The importer must
return the planted bill with the exact amount that was charged and the right due day.
"""
import csv
import io

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from bills import extract

PAYEES = ["ELMWOOD PROPERTY RENT", "BRIGHTWAVE WIRELESS", "NORTHLIGHT HYDRO", "MAPLE MUTUAL INSURANCE",
          "FASTNET INTERNET", "CITY CREDIT UNION LOAN"]
ONE_OFFS = ["CORNER CAFE", "GREENFIELD GROCERS", "BOOKSHOP", "TAXI RIDE", "HARDWARE STORE"]


def dollars(c):
    return f"{c // 100}.{c % 100:02d}"


@st.composite
def exports(draw):
    payee = draw(st.sampled_from(PAYEES))
    cents = draw(st.integers(min_value=1500, max_value=250000))
    day = draw(st.integers(min_value=1, max_value=28))
    months = draw(st.integers(min_value=3, max_value=6))
    date_head = draw(st.sampled_from(["Date", "Transaction Date", "Posted Date", "Posting Date"]))
    desc_head = draw(st.sampled_from(["Description", "Payee", "Merchant", "Details"]))
    charges_positive = draw(st.booleans())          # card exports list charges as positive numbers
    style = draw(st.sampled_from(["iso", "mdy", "mon"]))
    start_month = draw(st.integers(min_value=1, max_value=12))
    rows = []
    for i in range(months):
        m = (start_month - 1 + i) % 12 + 1
        y = 2026 + (start_month - 1 + i) // 12
        def d(dd):
            if style == "iso":
                return f"{y}-{m:02d}-{dd:02d}"
            if style == "mdy":
                return f"{m:02d}/{dd:02d}/{y}"
            return f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][m-1]} {dd}, {y}"
        amt = -cents if not charges_positive else cents
        rows.append((d(day), payee, amt))
        other = draw(st.sampled_from(ONE_OFFS))
        o = draw(st.integers(min_value=300, max_value=9000))
        rows.append((d(min(28, day % 28 + 2)), other, -o if not charges_positive else o))
        if charges_positive:
            rows.append((d(26), "PAYMENT RECEIVED THANK YOU", -50000))   # card payment shows as a credit
        else:
            rows.append((d(14), "PAYROLL DEPOSIT", 190000))
    return payee, cents, day, date_head, desc_head, rows


@settings(max_examples=120, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(exports())
def test_planted_monthly_bill_is_found(case):
    payee, cents, day, date_head, desc_head, rows = case
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([date_head, desc_head, "Amount"])
    for d, desc, amt in rows:
        w.writerow([d, desc, ("-" if amt < 0 else "") + dollars(abs(amt))])
    out = extract(buf.getvalue(), "csv")
    assert out["ok"], (out, buf.getvalue())   # property 8
    got = [b for b in out["bills"] if payee.split()[0].title() in b["name"]]
    assert got, (payee, out["bills"])
    assert got[0]["amount"] == dollars(cents), (got[0], cents)       # an amount that was really charged
    assert got[0]["day"] == day
    assert got[0]["confidence"] in ("high", "medium")
    assert not any("Thank" in b["name"] or "Payment Received" in b["name"] for b in out["bills"]), out["bills"]


# ---------- properties 9 to 11: the regrade defects, as generated cases ----------

def _csv(rows, head=("Date", "Description", "Amount")):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(head)
    for r in rows:
        w.writerow(r)
    return buf.getvalue()


@settings(max_examples=120, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.sampled_from(PAYEES), st.integers(1500, 250000), st.integers(1, 12), st.integers(3, 6),
       st.sampled_from(["mdy", "dmy"]), st.integers(1, 6))
def test_slash_dates_are_never_silently_misread(payee, cents, day, months, style, first_month):
    """Property 9: with day numbers up to 12 a slash date can be read two ways. The importer must
    either ask which, or return the planted due day. With the right format chosen it finds the bill."""
    rows = []
    for i in range(months):
        m = (first_month - 1 + i) % 12 + 1
        a, b = (m, day) if style == "mdy" else (day, m)
        rows.append((f"{a:02d}/{b:02d}/{2026 + (first_month - 1 + i) // 12}", payee, "-" + dollars(cents)))
    text = _csv(rows)
    auto = extract(text, "csv")
    if not auto.get("needs_date_format"):
        if auto["ok"]:
            assert all(b["day"] == day for b in auto["bills"] if payee.split()[0].title() in b["name"]), auto
    chosen = extract(text, "csv", date_format=style)
    assert chosen["ok"], (chosen, text)
    got = [b for b in chosen["bills"] if payee.split()[0].title() in b["name"]]
    assert got and got[0]["day"] == day and got[0]["amount"] == dollars(cents)


@settings(max_examples=120, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.sampled_from(PAYEES), st.integers(1500, 250000), st.integers(1, 28), st.integers(3, 6),
       st.integers(1, 6), st.booleans(), st.data())
def test_credits_never_hide_a_real_bill(payee, cents, day, months, credits_a_month, steady_credit, data):
    """Property 10: money coming in, however much of it there is, must not hide a monthly bill
    or turn into one. The credits here have neutral names and either steady or random amounts."""
    steady = data.draw(st.integers(5000, 90000))
    rows = []
    for i in range(months):
        m = i + 1
        rows.append((f"2026-{m:02d}-{day:02d}", payee, "-" + dollars(cents)))
        for k in range(credits_a_month):
            amt = steady if steady_credit and credits_a_month == 1 else data.draw(st.integers(1000, 30000))
            rows.append((f"2026-{m:02d}-{min(28, 2 + 4 * k):02d}", "ACCOUNT TOP UP", dollars(amt)))
    out = extract(_csv(rows), "csv")
    assert out["ok"], (out, rows)
    got = [b for b in out["bills"] if payee.split()[0].title() in b["name"]]
    assert got and got[0]["amount"] == dollars(cents) and got[0]["day"] == day
    assert not any("Top Up" in b["name"] and b["confidence"] == "high" for b in out["bills"])


@settings(max_examples=120, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(st.integers(1500, 250000), st.integers(1500, 250000), st.integers(1, 28), st.integers(1, 28), st.integers(3, 6),
       st.permutations([1, 2]))
def test_two_bills_to_one_landlord_stay_two_bills(c1, c2, d1, d2, months, order):
    """Property 11: two units under the same landlord name come back as two bills, each with its
    own amount, never as one merged row."""
    rows = []
    for i in range(months):
        m = i + 1
        for unit, c, d in ((1, c1, d1), (2, c2, d2)):
            rows.append((f"2026-{m:02d}-{d:02d}", f"ABC PROPERTY MANAGEMENT UNIT {unit}", "-" + dollars(c)))
    if order == [2, 1]:
        rows.reverse()
    out = extract(_csv(rows), "csv")
    assert out["ok"], out
    got = {b["name"]: b for b in out["bills"] if "Property" in b["name"]}
    assert len(got) == 2, out["bills"]
    assert sorted(b["amount"] for b in got.values()) == sorted([dollars(c1), dollars(c2)])
