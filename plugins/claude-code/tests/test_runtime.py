from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

from claude_codex_mcp.runtime import (
    claude_ask,
    claude_cancel,
    claude_fix,
    claude_result,
    claude_setup,
    claude_status,
    claude_task,
    read_all_jobs,
    write_job,
)


def install_fake_claude(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, auth_ok: bool = True) -> Path:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_claude = bin_dir / "claude"
    auth_exit = 0 if auth_ok else 1
    fake_claude.write_text(
        f"""#!/usr/bin/env {sys.executable}
import json
import pathlib
import sys
import time

args = sys.argv[1:]
if args == ["--version"]:
    print("2.1.114 (Claude Code)")
    raise SystemExit(0)
if args[:3] == ["auth", "status", "--json"]:
    print(json.dumps({{"status": "authenticated", "email": "person@example.com", "token": "secret", "account": {{"id": "acct"}}, "orgId": "org", "subscriptionType": "pro", "safe": "ok"}}))
    raise SystemExit({auth_exit})
if "--print" in args:
    prompt = args[-1]
    if "sleep" in prompt:
        time.sleep(30)
    if "mutate" in prompt:
        pathlib.Path("changed.txt").write_text("changed", encoding="utf-8")
    if "fail" in prompt:
        print("failed output")
        print("failed error", file=sys.stderr)
        raise SystemExit(7)
    input_tokens = 90 if "large context" in prompt else 1
    response = {{
        "type": "result",
        "result": "done: " + prompt,
        "session_id": "fake-session",
        "usage": {{
            "input_tokens": input_tokens,
            "output_tokens": 1,
            "cache_read_input_tokens": 0,
            "cache_creation_input_tokens": 0,
        }},
        "modelUsage": {{
            "fake": {{
                "contextWindow": 100,
            }},
        }},
        "total_cost_usd": 0.01,
    }}
    print(json.dumps(response))
    raise SystemExit(0)
raise SystemExit(64)
""",
        encoding="utf-8",
    )
    fake_claude.chmod(fake_claude.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    return fake_claude


@pytest.fixture()
def isolated_state(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    state_dir = tmp_path / "state"
    monkeypatch.setenv("CLAUDE_CODE_MCP_STATE_DIR", str(state_dir))
    return state_dir


def test_setup_reports_missing_claude(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    monkeypatch.setenv("PATH", str(tmp_path / "empty-bin"))
    result = claude_setup(str(tmp_path))

    assert result["ready"] is False
    assert result["claude"]["available"] is False
    assert result["auth"]["checked"] is False


def test_setup_redacts_auth_details(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    fake_claude = install_fake_claude(tmp_path, monkeypatch)

    result = claude_setup(str(tmp_path))

    assert result["ready"] is True
    assert result["claude"]["path"] == str(fake_claude)
    assert result["auth"]["logged_in"] is True
    assert result["auth"]["status"] == {"status": "authenticated", "safe": "ok"}


def test_setup_reports_logged_out(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    install_fake_claude(tmp_path, monkeypatch, auth_ok=False)

    result = claude_setup(str(tmp_path))

    assert result["ready"] is False
    assert result["auth"]["logged_in"] is False
    assert result["next_steps"] == ["Run `claude auth login` before using Claude Code from Codex."]


def test_setup_defaults_to_current_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_state: Path,
) -> None:
    install_fake_claude(tmp_path, monkeypatch)
    monkeypatch.chdir(tmp_path)

    result = claude_setup()

    assert result["ready"] is True


def test_foreground_task_success(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    install_fake_claude(tmp_path, monkeypatch)

    result = claude_task("inspect this", workspace_path=str(tmp_path))

    assert result["status"] == "completed"
    assert result["returncode"] == 0
    assert result["stdout_json"]["result"] == "done: inspect this"
    assert "--permission-mode" in result["command"]
    assert "acceptEdits" in result["command"]
    assert "--model" in result["command"]
    assert "claude-fable-5" in result["command"]
    assert "--effort" in result["command"]
    assert "high" in result["command"]
    assert "--disallowedTools" not in result["command"]


def test_task_defaults_to_current_git_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_state: Path,
) -> None:
    install_fake_claude(tmp_path, monkeypatch)
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    nested_dir = tmp_path / "nested"
    nested_dir.mkdir()
    monkeypatch.chdir(nested_dir)

    result = claude_task("inspect default workspace")

    assert result["status"] == "completed"
    assert result["workspace_path"] == str(tmp_path)


def test_ask_is_read_only(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    install_fake_claude(tmp_path, monkeypatch)

    result = claude_ask("inspect this", workspace_path=str(tmp_path))

    assert result["status"] == "completed"
    assert "plan" in result["command"]
    assert "--disallowedTools" in result["command"]


def test_foreground_task_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    install_fake_claude(tmp_path, monkeypatch)

    result = claude_task("fail please", workspace_path=str(tmp_path))

    assert result["status"] == "failed"
    assert result["returncode"] == 7
    assert result["stderr"].strip() == "failed error"


def test_background_task_and_result(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    install_fake_claude(tmp_path, monkeypatch)

    queued = claude_task("background work", workspace_path=str(tmp_path), background=True)
    job_id = queued["job_id"]

    for _ in range(100):
        job = claude_status(str(tmp_path), job_id=job_id)["job"]
        if job["status"] == "completed":
            break
        time.sleep(0.05)

    result = claude_result(str(tmp_path), job_id=job_id)
    assert result["job"]["status"] == "completed"
    assert result["job"]["stdout_json"]["result"] == "done: background work"

    follow_up = claude_task("after background", workspace_path=str(tmp_path))
    assert "--resume" in follow_up["command"]
    assert "fake-session" in follow_up["command"]


def test_status_sorts_jobs_by_updated_at(tmp_path: Path, isolated_state: Path) -> None:
    first = {
        "job_id": "claude-first",
        "workspace_path": str(tmp_path),
        "status": "completed",
        "updated_at": "2026-01-01T00:00:00Z",
        "created_at": "2026-01-01T00:00:00Z",
    }
    second = {
        "job_id": "claude-second",
        "workspace_path": str(tmp_path),
        "status": "failed",
        "updated_at": "2026-01-02T00:00:00Z",
        "created_at": "2026-01-02T00:00:00Z",
    }
    write_job(first)
    write_job(second)

    jobs = read_all_jobs(tmp_path)

    assert [job["job_id"] for job in jobs] == ["claude-second", "claude-first"]


def test_cancel_background_task(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, isolated_state: Path) -> None:
    install_fake_claude(tmp_path, monkeypatch)
    queued = claude_task("sleep", workspace_path=str(tmp_path), background=True)

    for _ in range(50):
        job = claude_status(str(tmp_path), job_id=queued["job_id"])["job"]
        if job.get("pid"):
            break
        time.sleep(0.05)

    result = claude_cancel(str(tmp_path), queued["job_id"])
    cancelled = claude_result(str(tmp_path), queued["job_id"])

    assert result["cancelled"] is True
    assert cancelled["job"]["status"] == "cancelled"


def test_read_only_task_fails_when_git_status_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_state: Path,
) -> None:
    install_fake_claude(tmp_path, monkeypatch)
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)

    result = claude_ask("mutate", workspace_path=str(tmp_path))

    assert result["status"] == "failed"
    assert result["error_message"] == "Claude Code changed files while write=false."
    assert "changed.txt" in result["read_only_changed_files"]


def test_same_process_resumes_last_session_by_default(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_state: Path,
) -> None:
    install_fake_claude(tmp_path, monkeypatch)

    first = claude_ask("first", workspace_path=str(tmp_path))
    second = claude_ask("second", workspace_path=str(tmp_path))

    assert first["session"]["session_id"] == "fake-session"
    assert "--resume" in second["command"]
    assert "fake-session" in second["command"]


def test_new_conversation_skips_resume(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_state: Path,
) -> None:
    install_fake_claude(tmp_path, monkeypatch)

    claude_fix("first", workspace_path=str(tmp_path))
    second = claude_fix("second", workspace_path=str(tmp_path), new_conversation=True)

    assert "--resume" not in second["command"]
    assert second["session"]["new_conversation"] is True


def test_context_warning_when_usage_is_high(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    isolated_state: Path,
) -> None:
    install_fake_claude(tmp_path, monkeypatch)

    result = claude_ask("large context", workspace_path=str(tmp_path))

    assert result["conversation_warning"]["recommend_new_conversation"] is True
    assert result["conversation_warning"]["context_ratio"] >= 0.75
