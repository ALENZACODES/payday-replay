---
inclusion: fileMatch
fileMatchPattern: ["docs/py/**/*.py", "tests/**/*.py"]
---
# Financial correctness rules

1. Money is an `int` of cents. Never use `float` for an amount. Parse dollars with `decimal.Decimal`.
2. Same day posting order is outflows first, then inflows.
3. The optimizer may only move a flexible expense to its single authorized `alt_day`.
4. The optimizer never adds, removes or resizes a transaction.
5. Feasible means worst balance is at or above zero in every selected timeline.
6. Every new rule needs a unit test and, when it is an invariant, a Hypothesis property.
7. Keep the search exact. If a change would make it heuristic, stop and update the design first.
