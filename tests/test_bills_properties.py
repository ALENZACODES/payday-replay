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
