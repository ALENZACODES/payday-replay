# Tasks: Kiro surfaces
- [x] 1. Failing tests for the server (tests/test_mcp_server.py)
  - _Requirements: 1.1 to 1.6_
- [x] 2. tools/payday_mcp.py
  - _Requirements: 1.1 to 1.6_
- [x] 3. Register the server; failing tests then files for the auditor agent and the steering file (tests/test_kiro_surfaces.py)
  - _Requirements: 2.1, 2.2, 2.3_
- [x] 4. The custom power and its test
  - _Requirements: 3.1, 3.2, 3.3_
- [x] 5. Try the server from Kiro in this session and record exactly what happened
  - _Requirements: 1.3, 1.4_
  - Ran the server as a subprocess and saved a real four-message exchange to
    evidence/mcp-session-18.txt (initialize, notifications/initialized,
    tools/list, tools/call payday_check_sample → match true). The `payday` MCP
    tools are NOT available to this session's agent (the server was registered
    after the session's tool set was fixed), so I did not call the tool through
    MCP as the agent; this is recorded in evidence/session-18-log.md.
- [x] 6. Session 18 checks run: python3 -m pytest -q, check_sample and the saved exchange
  - _Requirements: 1.1 to 3.3_
  - pytest 377 passed; check_sample exit 0; exchange saved.
