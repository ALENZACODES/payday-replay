# Requirements Document: Kiro surfaces

## Introduction
The financial engine already runs in three places from the same files: the browser (through Pyodide), the Kiro Crew skill, and the command line. This spec adds a fourth, a Model Context Protocol server, so that Kiro itself can ask the engine for a month's numbers instead of working them out, and packages that with a read-only auditor agent and a custom power.

## Requirement 1: The engine over MCP
### Acceptance Criteria
1. THE server (`tools/payday_mcp.py`) SHALL speak JSON-RPC 2.0 over standard input and standard output, one JSON message per line with no embedded newlines, and SHALL write nothing else to standard output; diagnostics go to standard error.
2. WHEN it receives `initialize` THE server SHALL answer with a `protocolVersion` (the client's requested version when the server knows it, otherwise the newest version the server knows), `capabilities` containing `tools`, and `serverInfo` with the name `payday-replay` and the engine's `api.VERSION`. IT SHALL accept `notifications/initialized` and any other notification without replying, and SHALL answer `ping` with an empty result.
3. WHEN it receives `tools/list` THE server SHALL list exactly four tools, each with a description and a JSON Schema for its input: `payday_sample` (no input; the sample month from `docs/sample.json`), `payday_analyze` (a `scenario` object; the result of `api.analyze`), `payday_stress_test` (a `scenario` object; the result of `api.stress_test`), and `payday_check_sample` (no input; the sample's on-time low, ghost low, replay low and ending balance in cents, the pinned values -8500, -13000, 6500 and 47000, and whether they match).
4. WHEN it receives `tools/call` THE server SHALL run the engine files in `docs/py` exactly as they are and SHALL return one text content item holding the result as JSON, with `isError` false. IF the scenario is invalid THEN THE server SHALL return the engine's own error list as text with `isError` true. IF the tool name is unknown or the arguments are malformed THEN THE server SHALL return a JSON-RPC error (-32602 for bad parameters, -32601 for an unknown method) and SHALL keep running.
5. THE server SHALL use only the Python standard library, SHALL make no network calls, SHALL read no file outside this repository, and SHALL NOT write any file.
6. WHEN standard input closes THE server SHALL exit with status 0.

## Requirement 2: Registration, auditor agent and steering
### Acceptance Criteria
1. `.kiro/settings/mcp.json` SHALL register the server under the name `payday` with the command `python3` and the argument `tools/payday_mcp.py`, and SHALL keep the existing `playwright` entry unchanged.
2. A second custom agent, `.kiro/agents/payday-auditor.json`, SHALL exist. IT SHALL be read-only: it SHALL have the read tool and the `payday` MCP tools and SHALL NOT have a write tool or a shell tool. IT SHALL load every steering file as a resource. Its prompt SHALL tell it to audit a build and change nothing: check the sample numbers through `payday_check_sample`, compare every number and claim in `README.md`, `KIRO.md`, `JUDGES.md` and the evidence table in `docs/index.html` against the repository (test counts, task counts, hook-run counts, session lists, file names, tag names), and report findings as a numbered list with file and line, most serious first, saying "no findings" only when it checked every item.
3. A new steering file, `.kiro/steering/mcp-engine.md`, SHALL tell Kiro to get a month's numbers from the `payday` tools and never to work out balances by hand, and SHALL list the four tools.

## Requirement 3: Custom power
### Acceptance Criteria
1. `powers/payday-replay/` SHALL hold a Kiro power, in the format Kiro's current documentation describes for a custom power, that bundles the `payday` MCP server (the same command as in `.kiro/settings/mcp.json`) with the three money rules from `.kiro/steering/financial-correctness.md`: money is integer cents, bills post before deposits on the same day, and Replay only uses the day the person allowed.
2. `powers/payday-replay/README.md` SHALL say how to install the power from the local folder, and SHALL say plainly who wrote it, in which session, and whether it has been installed and used.
3. A test SHALL fail when the power's server command differs from the registered one or when any of the three rules is missing from the power's steering text.
