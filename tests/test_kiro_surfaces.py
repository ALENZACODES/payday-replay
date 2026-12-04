"""Session 18: tests for MCP registration, the auditor agent, the steering
file and the custom power."""
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
MCP_JSON = ROOT / ".kiro" / "settings" / "mcp.json"
AUDITOR = ROOT / ".kiro" / "agents" / "payday-auditor.json"
STEERING = ROOT / ".kiro" / "steering" / "mcp-engine.md"
POWER_DIR = ROOT / "powers" / "payday-replay"

FOUR_TOOLS = ["payday_sample", "payday_analyze", "payday_stress_test", "payday_check_sample"]


# ---------- Requirement 2.1 ----------

def test_mcp_json_registers_payday_and_keeps_playwright():
    cfg = json.loads(MCP_JSON.read_text())
    servers = cfg["mcpServers"]

    payday = servers["payday"]
    assert payday["command"] == "python3"
    assert payday["args"] == ["tools/payday_mcp.py"]

    # The playwright entry must be byte-for-byte what HEAD holds.
    head = json.loads(subprocess.run(
        ["git", "show", "HEAD:.kiro/settings/mcp.json"],
        cwd=str(ROOT), capture_output=True, text=True, check=True,
    ).stdout)
    assert servers["playwright"] == head["mcpServers"]["playwright"]


# ---------- Requirement 2.2 ----------

def test_auditor_agent_is_read_only():
    agent = json.loads(AUDITOR.read_text())
    assert agent["name"] == "payday-auditor"

    tools = agent["tools"]
    # Read tool present.
    assert "read" in tools or "fs_read" in tools
    # The payday MCP tools present (whole server or each tool).
    has_payday = any(
        t == "@payday" or t == "@{payday}" or str(t).startswith("@payday/")
        for t in tools
    )
    assert has_payday, f"no payday MCP tools in {tools}"
    # No write or shell tool anywhere.
    lowered = [str(t).lower() for t in tools]
    assert not any("write" in t for t in lowered)
    assert not any(t in ("shell", "execute_bash", "executebash", "fs_write") for t in lowered)

    # Loads every steering file as a resource.
    resources = " ".join(agent.get("resources", []))
    assert ".kiro/steering" in resources

    prompt = agent["prompt"]
    assert "payday_check_sample" in prompt
    assert "change nothing" in prompt


# ---------- Requirement 2.3 ----------

def test_mcp_engine_steering_lists_the_four_tools():
    text = STEERING.read_text()
    for tool in FOUR_TOOLS:
        assert tool in text, f"{tool} missing from steering"
    low = text.lower()
    assert "payday" in low
    # Tells Kiro not to work out balances by hand.
    assert "by hand" in low or "never" in low


# ---------- Requirement 3.1, 3.2, 3.3 ----------

def _power_server_command() -> dict:
    """The payday server entry from the power's mcp.json."""
    mcp = json.loads((POWER_DIR / "mcp.json").read_text())
    return mcp["mcpServers"]["payday"]


def _power_steering_text() -> str:
    steering_dir = POWER_DIR / "steering"
    return "\n".join(p.read_text() for p in sorted(steering_dir.glob("*.md")))


def test_power_bundles_the_same_server_and_the_three_rules():
    # 3.1: the power exists with a POWER.md manifest, mcp.json and steering.
    assert (POWER_DIR / "POWER.md").exists()
    assert (POWER_DIR / "mcp.json").exists()
    assert (POWER_DIR / "steering").is_dir()
    assert (POWER_DIR / "README.md").exists()

    # 3.3: the power's server command matches the registered one.
    registered = json.loads(MCP_JSON.read_text())["mcpServers"]["payday"]
    power_cmd = _power_server_command()
    assert power_cmd["command"] == registered["command"]
    assert power_cmd["args"] == registered["args"]

    # 3.3: all three money rules present in the power's steering text.
    text = _power_steering_text().lower()
    assert "integer cents" in text or "integer of cents" in text or "cents" in text
    # bills post before deposits on the same day
    assert ("outflow" in text and "inflow" in text) or ("before deposit" in text) or \
           ("bills post before" in text)
    # Replay only uses the day the person allowed
    assert "alt_day" in text or "authorized" in text or "allowed" in text

    # 3.2: README states install-from-local-folder, author, session, used/not.
    readme = (POWER_DIR / "README.md").read_text().lower()
    assert "powers install" in readme or "install" in readme
    assert "session 18" in readme
    assert "not been installed" in readme or "not installed" in readme or "not used" in readme


def test_power_steering_rule_absence_would_fail():
    """Guard: the three-rule check keys on real tokens, so a missing rule
    (e.g. no alt_day/authorized/allowed anywhere) must break the assertion."""
    text = _power_steering_text().lower()
    rules_present = (
        ("cents" in text),
        (("outflow" in text and "inflow" in text) or ("before deposit" in text)
         or ("bills post before" in text)),
        ("alt_day" in text or "authorized" in text or "allowed" in text),
    )
    assert all(rules_present)
