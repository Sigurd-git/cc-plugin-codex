from __future__ import annotations

import json
from pathlib import Path


def test_mcp_server_uses_plugin_data_environment() -> None:
    plugin_root = Path(__file__).resolve().parents[1]
    mcp_config = json.loads((plugin_root / ".mcp.json").read_text(encoding="utf-8"))
    server = mcp_config["mcpServers"]["claude-code"]
    launch_command = " ".join(server["args"])

    assert server["command"] == "bash"
    assert "scripts/launch_mcp.sh" in launch_command
    assert "PLUGIN_ROOT" in launch_command
    assert "uv run --project" not in launch_command
    assert "uv run --project \"$PLUGIN_ROOT\"" not in launch_command


def test_launch_scripts_support_uv_and_python_fallback() -> None:
    plugin_root = Path(__file__).resolve().parents[1]
    shell_launcher = (plugin_root / "scripts" / "launch_mcp.sh").read_text(encoding="utf-8")
    python_launcher = (plugin_root / "scripts" / "launch_mcp.py").read_text(encoding="utf-8")

    assert "UV_PROJECT_ENVIRONMENT" in shell_launcher
    assert "uv run --project" in shell_launcher
    assert "launch_mcp.py" in shell_launcher
    assert "python3.11" in shell_launcher
    assert "read_runtime_dependencies" in python_launcher
    assert "capture_output=True" in python_launcher
    assert "claude_codex_mcp.server" in python_launcher
