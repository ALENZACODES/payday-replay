---
inclusion: always
---
# MCP engine

Payday Replay's financial engine is available to Kiro over MCP as the `payday`
server (registered in `.kiro/settings/mcp.json`, command `python3
tools/payday_mcp.py`). When you need a month's numbers, ask the engine. Never
work out balances, lows, endings or Replay moves by hand, and never do money
math in your head or in prose; the engine is the only correct source.

The `payday` server exposes exactly four tools:

- `payday_sample` — the sample month (`docs/sample.json`) as an engine scenario. No input.
- `payday_analyze` — run `api.analyze` on a `scenario` object: baseline timelines, the Replay result, the verdict and the headline numbers in cents.
- `payday_stress_test` — run `api.stress_test` on a `scenario` object: ghost delays 0..5 and the largest survivable delay.
- `payday_check_sample` — the sample's on-time low, ghost low, replay low and ending balance in cents, the pinned values (-8500, -13000, 6500, 47000) and whether they match. No input.

Money is always integer cents. The engine returns cents; format for display, but
never recompute an amount yourself.
