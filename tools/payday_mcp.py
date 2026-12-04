#!/usr/bin/env python3
"""Payday Replay engine over the Model Context Protocol (JSON-RPC 2.0 on stdio).

Session 18 (lane 5). This server lets Kiro ask the engine for a month's numbers
instead of working them out by hand. It imports the engine files in ``docs/py``
exactly as they are and never edits, writes or resizes anything.

Protocol: one JSON message per line on stdin; one JSON reply line per request on
stdout. Notifications (no ``id``) get no reply. Diagnostics go to stderr only, so
stdout stays a clean JSON-RPC channel. Standard library only, no network.
"""
from __future__ import annotations

import json
import pathlib
import sys

# Put the engine files first on the path and import the API exactly as shipped.
ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS_PY = ROOT / "docs" / "py"
sys.path.insert(0, str(DOCS_PY))

import api  # noqa: E402  (engine JSON boundary)

# Protocol versions this server understands, newest first.
SUPPORTED_PROTOCOL_VERSIONS = ["2025-06-18", "2025-03-26", "2024-11-05"]
NEWEST_PROTOCOL_VERSION = SUPPORTED_PROTOCOL_VERSIONS[0]

SERVER_NAME = "payday-replay"
PINNED = [-8500, -13000, 6500, 47000]  # on-time low, ghost low, replay low, ending

JSONRPC_PARSE_ERROR = -32700
JSONRPC_INVALID_REQUEST = -32600
JSONRPC_METHOD_NOT_FOUND = -32601
JSONRPC_INVALID_PARAMS = -32602
JSONRPC_INTERNAL_ERROR = -32603


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _sample() -> dict:
    """The sample month from docs/sample.json, read fresh each call."""
    return json.loads((ROOT / "docs" / "sample.json").read_text())


# ---------- the four tools ----------

TOOLS = [
    {
        "name": "payday_sample",
        "description": "The sample month (docs/sample.json) as the engine's input scenario. No arguments.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "payday_analyze",
        "description": "Run api.analyze on a scenario: baseline timelines, the Replay result, the verdict and headline numbers in cents.",
        "inputSchema": {
            "type": "object",
            "properties": {"scenario": {"type": "object", "description": "A Payday Replay scenario object."}},
            "required": ["scenario"],
            "additionalProperties": False,
        },
    },
    {
        "name": "payday_stress_test",
        "description": "Run api.stress_test on a scenario: evaluate ghost delays 0..5 and the largest survivable delay.",
        "inputSchema": {
            "type": "object",
            "properties": {"scenario": {"type": "object", "description": "A Payday Replay scenario object."}},
            "required": ["scenario"],
            "additionalProperties": False,
        },
    },
    {
        "name": "payday_check_sample",
        "description": "The sample's on-time low, ghost low, replay low and ending balance in cents, the pinned values (-8500, -13000, 6500, 47000) and whether they match.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]
TOOL_NAMES = {t["name"] for t in TOOLS}


class ToolError(Exception):
    """A tool failure that should be reported as an isError tool result (not a
    JSON-RPC error): typically the engine's own validation error list."""

    def __init__(self, text: str):
        super().__init__(text)
        self.text = text


def _require_scenario(arguments: dict) -> dict:
    if not isinstance(arguments, dict):
        raise _BadParams("arguments must be an object")
    scenario = arguments.get("scenario")
    if not isinstance(scenario, dict):
        raise _BadParams("'scenario' must be an object")
    return scenario


class _BadParams(Exception):
    """Malformed parameters -> JSON-RPC -32602."""


def _tool_analyze(arguments: dict) -> dict:
    scenario = _require_scenario(arguments)
    result = api.analyze(scenario)
    if not result.get("ok", False):
        raise ToolError("\n".join(result.get("errors", ["invalid scenario"])))
    return result


def _tool_stress_test(arguments: dict) -> dict:
    scenario = _require_scenario(arguments)
    result = api.stress_test(scenario)
    if not result.get("ok", False):
        raise ToolError("\n".join(result.get("errors", ["invalid scenario"])))
    return result


def _tool_sample(arguments: dict) -> dict:
    return _sample()


def _tool_check_sample(arguments: dict) -> dict:
    r = api.analyze(_sample())
    on, ghost = r["baseline"]
    numbers = [on["worst"], ghost["worst"], r["replay"]["worst"], on["ending"]]
    return {
        "on_time_low": numbers[0],
        "ghost_low": numbers[1],
        "replay_low": numbers[2],
        "ending": numbers[3],
        "pinned": PINNED,
        "match": numbers == PINNED,
    }


TOOL_HANDLERS = {
    "payday_sample": _tool_sample,
    "payday_analyze": _tool_analyze,
    "payday_stress_test": _tool_stress_test,
    "payday_check_sample": _tool_check_sample,
}


# ---------- JSON-RPC plumbing ----------

def _result(rid, result) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _error(rid, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def _handle_initialize(params: dict) -> dict:
    requested = None
    if isinstance(params, dict):
        requested = params.get("protocolVersion")
    version = requested if requested in SUPPORTED_PROTOCOL_VERSIONS else NEWEST_PROTOCOL_VERSION
    return {
        "protocolVersion": version,
        "capabilities": {"tools": {"listChanged": False}},
        "serverInfo": {"name": SERVER_NAME, "version": api.VERSION},
    }


def _handle_tools_call(params: dict) -> dict:
    if not isinstance(params, dict):
        raise _BadParams("params must be an object")
    name = params.get("name")
    arguments = params.get("arguments", {})
    if arguments is None:
        arguments = {}
    if name not in TOOL_NAMES:
        raise _BadParams(f"unknown tool: {name!r}")
    handler = TOOL_HANDLERS[name]
    try:
        payload = handler(arguments)
    except ToolError as e:
        return {
            "content": [{"type": "text", "text": e.text}],
            "isError": True,
        }
    text = json.dumps(payload)
    return {"content": [{"type": "text", "text": text}], "isError": False}


def dispatch(message: dict):
    """Return a reply dict for a request, or None for a notification.

    Raises _BadParams for malformed parameters (-32602). Unknown methods are
    turned into a -32601 reply here when the message carries an id.
    """
    rid = message.get("id", None)
    method = message.get("method")
    params = message.get("params", {})
    is_notification = "id" not in message

    if method == "initialize":
        result = _handle_initialize(params)
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        result = _handle_tools_call(params)
    elif isinstance(method, str) and method.startswith("notifications/"):
        # Notifications never get a reply.
        return None
    else:
        if is_notification:
            return None
        return _error(rid, JSONRPC_METHOD_NOT_FOUND, f"unknown method: {method!r}")

    if is_notification:
        return None
    return _result(rid, result)


def _process_line(line: str):
    """Parse and dispatch one input line; return a reply dict or None.

    Any failure that is not a clean tool/validation error becomes a JSON-RPC
    error so one bad line never ends the process.
    """
    try:
        message = json.loads(line)
    except (TypeError, ValueError):
        # Parse error: no id is knowable.
        return _error(None, JSONRPC_PARSE_ERROR, "parse error: not valid JSON")

    if not isinstance(message, dict):
        return _error(None, JSONRPC_INVALID_REQUEST, "request must be a JSON object")

    rid = message.get("id", None)
    try:
        return dispatch(message)
    except _BadParams as e:
        if "id" not in message:
            return None
        return _error(rid, JSONRPC_INVALID_PARAMS, str(e))
    except Exception as e:  # last-resort: keep the server alive
        _log(f"internal error handling request: {e!r}")
        if "id" not in message:
            return None
        return _error(rid, JSONRPC_INTERNAL_ERROR, f"internal error: {e}")


def main() -> int:
    _log(f"{SERVER_NAME} MCP server up; engine api.VERSION={api.VERSION}")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        reply = _process_line(line)
        if reply is not None:
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
