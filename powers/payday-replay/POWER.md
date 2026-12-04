---
name: payday-replay
displayName: Payday Replay engine
description: Bundles the Payday Replay financial engine as an MCP server with the three money-correctness rules, so Kiro gets a month's numbers from the engine and never computes amounts by hand.
keywords:
  - finance
  - mcp
  - payday-replay
  - budgeting
  - cents
---

# Payday Replay engine

This power gives Kiro the Payday Replay financial engine over the Model Context
Protocol and the money rules that keep its answers correct.

## What it adds

- The `payday` MCP server (`python3 tools/payday_mcp.py`), exposing four tools:
  - `payday_sample` — the sample month as an engine scenario.
  - `payday_analyze` — `api.analyze` on a scenario: baseline timelines, Replay result, verdict, headline numbers in cents.
  - `payday_stress_test` — `api.stress_test` on a scenario: ghost delays 0..5 and the largest survivable delay.
  - `payday_check_sample` — the sample's on-time low, ghost low, replay low and ending balance in cents, the pinned values and whether they match.
- Steering that tells Kiro to ask the engine for numbers and never to do money math by hand.

## Money rules

The engine honours three rules, carried in this power's `steering/` folder:

1. Money is integer cents; never a float.
2. On the same day, bills post before deposits (outflows before inflows).
3. Replay only moves a flexible expense to the single day the person allowed (`alt_day`), and never adds, removes or resizes a transaction.

## Use

Point Kiro at a scenario and ask for its numbers; Kiro calls the `payday` tools
instead of working the balances out itself.
