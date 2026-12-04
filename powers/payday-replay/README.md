# Payday Replay engine (Kiro power)

A Kiro power that bundles the Payday Replay financial engine as the `payday` MCP
server with the three money-correctness rules.

## Install from this local folder

```
kiro-cli powers install ./powers/payday-replay
```

(Run from the repository root. `kiro-cli powers install` takes a power name or a
local path.) The power registers the `payday` MCP server, whose command
(`python3 tools/payday_mcp.py`) is the same command registered in
`.kiro/settings/mcp.json`, and loads the money-rules steering.

## Provenance

- **Author:** Kiro, lane 5, as the Payday Replay release reviewer.
- **Session:** Session 18 (lane 5).
- **Form used:** the documented `POWER.md` form (front matter plus overview), an
  `mcp.json`, and a `steering/` folder. The standalone power-authoring
  documentation could not be read as a doc file in this session, so this form
  was chosen; see `.kiro/specs/kiro-surfaces/design.md` for the record.
- **Installed and used:** **Not yet.** This power has **not been installed** and
  has **not been used** in this session. A person installs it with the command
  above. The `payday` MCP server it bundles was built and tested in Session 18
  (see `tests/test_mcp_server.py` and `evidence/mcp-session-18.txt`), but the
  power package itself was neither installed nor run here.
