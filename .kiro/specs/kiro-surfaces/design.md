# Design: Kiro surfaces

The server is a single file with no dependencies. It puts `docs/py` at the front of `sys.path`, imports `api`, and loops over standard input: parse one line, dispatch on `method`, write one line, flush. Requests have an `id` and get a reply; notifications have none and get none. A handler table maps each tool to a function returning a Python object, which is dumped to JSON text for the content item. Errors inside a tool that are the engine's validation errors come back as tool results with `isError` true; everything else is caught and returned as a JSON-RPC error so one bad call never ends the process.

The auditor agent copies the shape of `.kiro/agents/payday-reviewer.json`. How an agent file names the tools of an MCP server is defined by this Kiro version: read Kiro's own documentation or schema for agent files, do not guess, and prove the file loads by listing or validating agents with the CLI and saving that output to the session log.

The power follows Kiro's current documentation for creating a custom power (manifest, overview document, `mcp.json`, steering). If the documentation cannot be read in this session, use the documented `POWER.md` form (front matter with name, displayName, description and keywords, then the overview), an `mcp.json`, and a `steering/` folder, and record which form was used.

## Correctness properties
- MCP-1 (same engine): for the sample month and for every month in `docs/scenarios.json`, the text returned by `payday_analyze` parses to exactly `api.analyze(scenario)` computed in the test process. Validates 1.4.
- MCP-2 (never crashes): after any sequence of malformed lines, unknown methods, unknown tools and invalid scenarios, a following `payday_check_sample` call still succeeds. Validates 1.4, 1.6.
- MCP-3 (clean channel): every line the server writes to standard output parses as a JSON-RPC message. Validates 1.1.

## Session 18 design notes

### How this Kiro version names MCP tools in an agent file
Read from the `kiro-cli` binary's own v3 agent-config definitions (crate `chat_cli::cli::agent::mcp_config`, confirmed by `strings` on `~/.local/bin/kiro-cli`). The documented rule, verbatim from the binary:

> "mcp servers. To include all tools from a server, use `@{MCP_SERVER_NAME}`"

and from the `--trust-tools` help, also in the binary:

> "An entry is a tool name, `@server` or `@server/tool` for MCP tools, `@builtin`, or a `*`/`?` pattern"

So in an agent's `tools` array:
- `@payday` (equivalently `@{payday}`) grants every tool the `payday` MCP server exposes.
- `@payday/payday_check_sample` grants one named tool.

This lane uses `@payday` in the auditor agent so it gets all four engine tools, plus the built-in `read` tool, and no `write` or `shell` tool. The agent file validates with `kiro-cli agent validate`; that output is saved in `evidence/session-18-log.md`.

### Engine files are pinned
model.py, engine.py, optimizer.py and api.py are hash-pinned by another repository. The MCP server imports `api` from `docs/py` and never edits it; `test_engine_files_are_untouched` compares their sha256 against `git show HEAD:<path>`.

### Power form used
The `kiro-cli powers` subcommand installs from a name or local path. Kiro's packaged power documentation was not readable as a standalone doc file in this session, so the power uses the documented `POWER.md` form: front matter (name, displayName, description, keywords) then an overview, plus an `mcp.json` registering the same `payday` server command and a `steering/` folder carrying the three money rules. This choice is recorded in `powers/payday-replay/README.md` and in the session log.
