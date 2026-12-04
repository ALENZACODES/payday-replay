---
inclusion: always
---
# Payday Replay money rules

These are the money-correctness rules the Payday Replay engine honours. They
come from `.kiro/steering/financial-correctness.md`. Follow them whenever you
reason about a scenario; when you need actual numbers, call the `payday` MCP
tools rather than computing amounts yourself.

1. **Money is integer cents.** Every amount is an `int` of cents, never a float.
   Dollar strings are parsed with `decimal.Decimal`. The engine returns cents;
   format for display but never recompute an amount.
2. **Bills post before deposits on the same day.** Same-day posting order is
   outflows first, then inflows, so a payment and a deposit landing on one day
   leave the outflow charged before the inflow is credited.
3. **Replay only uses the day the person allowed.** The optimizer may move a
   flexible expense only to its single authorized `alt_day`. It never adds,
   removes or resizes a transaction, and it only moves dates the user already
   said can move.
