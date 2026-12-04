# Session 18 log (lane 5): the engine over MCP, a read-only auditor agent, a custom power

Spec-first, tests-before-code. Spec in `.kiro/specs/kiro-surfaces/`. This lane
changed nothing under `docs/`. The only pre-existing tracked file I modified is
`.kiro/settings/mcp.json` (one added server entry); `evidence/hook-runs.log` was
appended to by the `financial-agent-save` hook (a script), not edited by hand.

## Baseline (before changes)
- `python3 -m pytest -q` → 359 passed.
- `python3 scripts/check_sample.py` → exit 0, on-time -$85.00, ghost -$130.00, replay $65.00, ending $470.00.

## First failing run
`evidence/session-18-first-run.txt` holds the trimmed first run of the two new
test files before any implementation: 17 failed, 1 passed
(`test_engine_files_are_untouched` passed because the engine was already
untouched).

## Files created
- `.kiro/specs/kiro-surfaces/requirements.md`, `design.md`, `tasks.md`
- `tools/payday_mcp.py` — the MCP server
- `tests/test_mcp_server.py`, `tests/test_kiro_surfaces.py`
- `.kiro/agents/payday-auditor.json`
- `.kiro/steering/mcp-engine.md`
- `powers/payday-replay/POWER.md`, `mcp.json`, `steering/money-rules.md`, `README.md`
- `evidence/session-18-first-run.txt`, `evidence/mcp-session-18.txt`, this log

## Final checks (after changes)
- `python3 -m pytest -q` → 377 passed (359 baseline + 18 new).
- `python3 scripts/check_sample.py` → exit 0, same numbers.

## STEP 4.1 — one real MCP exchange
Captured in `evidence/mcp-session-18.txt` by piping four lines (`initialize`,
`notifications/initialized`, `tools/list`, `tools/call payday_check_sample`)
into `python3 tools/payday_mcp.py` and saving stdout. The `tools/call` result:

```
{"on_time_low": -8500, "ghost_low": -13000, "replay_low": 6500, "ending": 47000, "pinned": [-8500, -13000, 6500, 47000], "match": true}
```

That is a real run of the server in this session, not a described one.

## STEP 4.2 — are the `payday` MCP tools available to me in this session?
**No.** The `payday` server was registered during this session (STEP 3), after
this session's tool set was already fixed. My available tools in this session are
the built-in set (shell, file read/write, the deferred `code` tool); no `payday`
MCP tools are exposed to me. I therefore did **not** call `payday_check_sample`
through MCP as the session agent. I proved the server works only by running it as
a subprocess (see `evidence/mcp-session-18.txt` and `tests/test_mcp_server.py`).

The CLI does see the registration:

```
$ kiro-cli mcp list
🤖 default:
  kiro_default
    • payday       python3
    • playwright   npx
```

```
$ kiro-cli mcp status --name payday
Scope   : default
Agent   : kiro_default
Command : python3
Timeout : 120000 ms
Disabled: false
```

## STEP 4.3 — validating the agent files with the CLI
`kiro-cli agent validate` and `kiro-cli agent list` are the commands this version
provides.

```
$ kiro-cli agent validate --path .kiro/agents/payday-auditor.json ; echo exit=$?
exit=0          # no output, no errors

$ kiro-cli agent validate --path .kiro/agents/payday-reviewer.json ; echo exit=$?
exit=0

$ kiro-cli agent list   (ANSI colour stripped)
Workspace: .../.kiro/agents
  payday-auditor     Workspace     Read-only release auditor for Payday Replay:
                                    gets the sample numbers from the payday MCP
  payday-reviewer    Workspace     Release reviewer for Payday Replay: follows
```

Both custom agents validate and are listed. I did **not** launch a chat as
`payday-auditor` in this non-interactive session, so I did not run the auditor's
own audit; I only validated and listed the file.

## STEP 4.4 — the power
Not installed. `powers/payday-replay/README.md` states plainly that the power has
not been installed and not been used in this session, who wrote it (Kiro, lane 5,
Session 18), and the install command (`kiro-cli powers install
./powers/payday-replay`). I did not run `kiro-cli powers install`.

## How this Kiro version names MCP tools in an agent file
Read from the `kiro-cli` binary's own v3 agent-config definitions (crate
`chat_cli::cli::agent::mcp_config`), confirmed with `strings ~/.local/bin/kiro-cli`.
Two verbatim strings from the binary:

- agent-config help: *"mcp servers. To include all tools from a server, use `@{MCP_SERVER_NAME}`"*
- `--trust-tools` help: *"An entry is a tool name, `@server` or `@server/tool` for MCP tools, `@builtin`, or a `*`/`?` pattern"*

So in an agent's `tools` array, `@payday` (equivalently `@{payday}`) grants every
tool the `payday` server exposes, and `@payday/payday_check_sample` grants one
named tool. The auditor uses `@payday` plus the built-in `read` tool, and has no
`write` or `shell` tool.

## Git scope (verified)
- `git status --porcelain docs/` → empty (nothing under docs/ changed).
- Only modified tracked file from this lane's edits: `.kiro/settings/mcp.json`.
- `evidence/hook-runs.log` was appended to by the save hook, as designed.
