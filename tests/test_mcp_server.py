"""Session 18: tests for the Payday Replay MCP server (tools/payday_mcp.py).

The server speaks JSON-RPC 2.0 over stdio, one JSON message per line. Each test
starts a fresh subprocess, exchanges a few lines, and always ends the process.
"""
import hashlib
import json
import pathlib
import subprocess
import sys
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SERVER = ROOT / "tools" / "payday_mcp.py"
PINNED = (-8500, -13000, 6500, 47000)

sys.path.insert(0, str(ROOT / "docs" / "py"))


class Server:
    """A running MCP server with line-based request/response helpers."""

    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, str(SERVER)],
            cwd=str(ROOT),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

    def send_raw(self, line: str) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(line + "\n")
        self.proc.stdin.flush()

    def send(self, obj: dict) -> None:
        self.send_raw(json.dumps(obj))

    def read(self, timeout: float = 10.0) -> dict:
        """Read one JSON-RPC reply line within the timeout."""
        assert self.proc.stdout is not None
        deadline = time.time() + timeout
        line = self.proc.stdout.readline()
        if not line:
            if time.time() > deadline:
                raise AssertionError("timed out waiting for a reply")
            raise AssertionError("server closed stdout before replying")
        return json.loads(line)

    def request(self, obj: dict, timeout: float = 10.0) -> dict:
        self.send(obj)
        return self.read(timeout)

    def call_tool(self, name: str, arguments: dict | None = None, rid: int = 1) -> dict:
        return self.request({
            "jsonrpc": "2.0", "id": rid, "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        })

    def close(self) -> int:
        """Close stdin and reap the process; return its exit code."""
        try:
            if self.proc.stdin and not self.proc.stdin.closed:
                self.proc.stdin.close()
            return self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            return self.proc.wait(timeout=10)
        finally:
            for s in (self.proc.stdout, self.proc.stderr):
                if s and not s.closed:
                    s.close()


@pytest.fixture
def server():
    s = Server()
    try:
        yield s
    finally:
        s.close()


def _initialize(s: Server, version: str = "2025-06-18", rid: int = 0) -> dict:
    return s.request({
        "jsonrpc": "2.0", "id": rid, "method": "initialize",
        "params": {"protocolVersion": version, "capabilities": {},
                   "clientInfo": {"name": "pytest", "version": "0"}},
    })


def _tool_payload(reply: dict) -> dict:
    """Parse the single text content item of a tools/call result as JSON."""
    result = reply["result"]
    content = result["content"]
    assert len(content) == 1 and content[0]["type"] == "text"
    return json.loads(content[0]["text"])


# ---------- Requirement 1.2 ----------

def test_initialize_handshake(server):
    reply = _initialize(server, version="2025-06-18", rid=7)
    assert reply["jsonrpc"] == "2.0" and reply["id"] == 7
    res = reply["result"]
    # Known version is echoed back.
    assert res["protocolVersion"] == "2025-06-18"
    assert "tools" in res["capabilities"]
    assert res["serverInfo"]["name"] == "payday-replay"
    import api
    assert res["serverInfo"]["version"] == api.VERSION

    # An unknown version is answered with a version the server knows (non-empty string).
    reply2 = _initialize(server, version="1999-01-01", rid=8)
    answered = reply2["result"]["protocolVersion"]
    assert isinstance(answered, str) and answered and answered != "1999-01-01"


def test_notifications_get_no_reply(server):
    _initialize(server)
    # A notification has no id and must get no reply. Prove it by sending a
    # notification, then a ping, and checking the ping's reply comes straight back.
    server.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    server.send({"jsonrpc": "2.0", "method": "some/other/notification", "params": {"x": 1}})
    reply = server.request({"jsonrpc": "2.0", "id": 42, "method": "ping"})
    assert reply["id"] == 42


def test_ping(server):
    _initialize(server)
    reply = server.request({"jsonrpc": "2.0", "id": 5, "method": "ping"})
    assert reply["id"] == 5 and reply["result"] == {}


# ---------- Requirement 1.3 ----------

def test_tools_list_has_exactly_the_four_tools_with_schemas(server):
    _initialize(server)
    reply = server.request({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    tools = reply["result"]["tools"]
    names = sorted(t["name"] for t in tools)
    assert names == sorted(
        ["payday_sample", "payday_analyze", "payday_stress_test", "payday_check_sample"]
    )
    for t in tools:
        assert t["description"]
        schema = t["inputSchema"]
        assert schema["type"] == "object"


# ---------- Requirement 1.3 / 1.4: check_sample ----------

def test_check_sample_reports_the_pinned_numbers(server):
    _initialize(server)
    reply = server.call_tool("payday_check_sample")
    assert reply["result"]["isError"] is False
    payload = _tool_payload(reply)
    assert payload["on_time_low"] == PINNED[0]
    assert payload["ghost_low"] == PINNED[1]
    assert payload["replay_low"] == PINNED[2]
    assert payload["ending"] == PINNED[3]
    assert payload["pinned"] == list(PINNED)
    assert payload["match"] is True


# ---------- Requirement 1.4: same engine (MCP-1) ----------

def test_analyze_matches_the_engine_for_the_sample_and_every_scenario(server):
    import api
    _initialize(server)
    sample = json.loads((ROOT / "docs" / "sample.json").read_text())
    scenarios = [sample]
    for entry in json.loads((ROOT / "docs" / "scenarios.json").read_text()):
        scenarios.append(entry["scenario"])

    for i, sc in enumerate(scenarios):
        reply = server.call_tool("payday_analyze", {"scenario": sc}, rid=100 + i)
        assert reply["result"]["isError"] is False
        got = _tool_payload(reply)
        assert got == api.analyze(sc), f"analyze mismatch on scenario index {i}"


def test_stress_test_matches_the_engine_for_the_sample(server):
    import api
    _initialize(server)
    sample = json.loads((ROOT / "docs" / "sample.json").read_text())
    reply = server.call_tool("payday_stress_test", {"scenario": sample})
    assert reply["result"]["isError"] is False
    assert _tool_payload(reply) == api.stress_test(sample)


# ---------- Requirement 1.4: validation errors come back as tool errors ----------

def test_invalid_scenario_is_a_tool_error_with_the_engine_messages(server):
    import api
    _initialize(server)
    bad = {"start_balance": "x", "transactions": []}
    reply = server.call_tool("payday_analyze", {"scenario": bad})
    result = reply["result"]
    assert result["isError"] is True
    text = result["content"][0]["text"]
    engine_errors = api.analyze(bad)["errors"]
    assert engine_errors  # the engine does report errors for this input
    for msg in engine_errors:
        assert msg in text


def test_unknown_tool_and_unknown_method_are_json_rpc_errors(server):
    _initialize(server)
    reply = server.call_tool("no_such_tool", {})
    assert "error" in reply and reply["error"]["code"] == -32602

    reply2 = server.request({"jsonrpc": "2.0", "id": 9, "method": "no/such/method"})
    assert "error" in reply2 and reply2["error"]["code"] == -32601


# ---------- Requirement 1.4 / 1.6: never crashes (MCP-2) ----------

def test_server_survives_garbage_then_answers(server):
    _initialize(server)
    # Non-JSON line.
    server.send_raw("this is not json {{{")
    # A JSON array (not an object).
    server.send_raw(json.dumps([1, 2, 3]))
    # A tools/call with no params at all.
    server.send({"jsonrpc": "2.0", "id": 11, "method": "tools/call"})
    # Drain any replies that came for the id'd requests above, then prove the
    # server still answers check_sample correctly.
    deadline = time.time() + 10
    while time.time() < deadline:
        reply = server.call_tool("payday_check_sample", rid=999)
        if reply.get("id") == 999 and "result" in reply:
            assert _tool_payload(reply)["match"] is True
            return
    raise AssertionError("server did not answer check_sample after garbage input")


# ---------- Requirement 1.1: clean channel (MCP-3) ----------

def test_stdout_carries_only_json_rpc_lines(server):
    _initialize(server)
    server.send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    server.request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    server.call_tool("payday_check_sample", rid=2)
    server.call_tool("payday_analyze", {"scenario": {"nope": True}}, rid=3)
    code = server.close()
    assert code == 0
    assert server.proc.stdout is not None
    # Everything already read is gone; read whatever remains plus re-read is not
    # possible, so instead verify by starting fresh and capturing all stdout.
    out = subprocess.run(
        [sys.executable, str(SERVER)],
        cwd=str(ROOT),
        input="\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2025-06-18"}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                        "params": {"name": "payday_check_sample", "arguments": {}}}),
        ]) + "\n",
        capture_output=True, text=True, timeout=30,
    )
    assert out.returncode == 0
    lines = [ln for ln in out.stdout.splitlines() if ln.strip()]
    assert lines, "server wrote nothing to stdout"
    for ln in lines:
        msg = json.loads(ln)  # must parse as JSON
        assert msg.get("jsonrpc") == "2.0"
        assert ("result" in msg) or ("error" in msg)


# ---------- Requirement 1.6 ----------

def test_exits_zero_when_stdin_closes(server):
    _initialize(server)
    code = server.close()
    assert code == 0


# ---------- Requirement 1.5 (and the pin): engine files untouched ----------

def test_engine_files_are_untouched():
    for rel in ("model.py", "engine.py", "optimizer.py", "api.py"):
        path = f"docs/py/{rel}"
        head = subprocess.run(
            ["git", "show", f"HEAD:{path}"],
            cwd=str(ROOT), capture_output=True, check=True,
        ).stdout
        disk = (ROOT / "docs" / "py" / rel).read_bytes()
        assert hashlib.sha256(disk).hexdigest() == hashlib.sha256(head).hexdigest(), (
            f"{path} differs from HEAD"
        )
