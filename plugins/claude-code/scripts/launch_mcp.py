from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import venv
from pathlib import Path


MINIMUM_PYTHON_VERSION = (3, 11)
VENV_DIRECTORY_NAME = ".venv"
INSTALL_MARKER_NAME = ".fallback-install.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Launch the Claude Code Codex MCP server without uv.")
    parser.add_argument("--plugin-root", required=True)
    parser.add_argument("--plugin-data", required=True)
    return parser.parse_args()


def fail(message: str, returncode: int = 127) -> int:
    print(message, file=sys.stderr)
    return returncode


def venv_python_path(venv_path: Path) -> Path:
    if sys.platform == "win32":
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def read_runtime_dependencies(pyproject_path: Path) -> list[str]:
    import tomllib

    pyproject = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    dependencies = pyproject.get("project", {}).get("dependencies", [])
    if not isinstance(dependencies, list):
        return []
    return [str(dependency) for dependency in dependencies]


def dependency_fingerprint(pyproject_path: Path, dependencies: list[str]) -> str:
    digest = hashlib.sha256()
    digest.update(pyproject_path.read_bytes())
    for dependency in dependencies:
        digest.update(b"\0")
        digest.update(dependency.encode("utf-8"))
    return digest.hexdigest()


def ensure_virtualenv(venv_path: Path) -> Path:
    python_path = venv_python_path(venv_path)
    if not python_path.exists():
        venv.EnvBuilder(with_pip=True, clear=False).create(venv_path)
    if not python_path.exists():
        raise RuntimeError("Python venv was created, but its python executable was not found.")
    return python_path


def ensure_pip(venv_python: Path) -> None:
    completed = subprocess.run(
        [str(venv_python), "-m", "pip", "--version"],
        text=True,
        capture_output=True,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError("The fallback Python environment does not have pip. Install python3-venv or install uv.")


def install_dependencies_if_needed(plugin_data: Path, venv_python: Path, dependencies: list[str], fingerprint: str) -> None:
    marker_path = plugin_data / INSTALL_MARKER_NAME
    try:
        marker = json.loads(marker_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        marker = {}

    if marker.get("fingerprint") == fingerprint:
        return

    if dependencies:
        completed = subprocess.run(
            [
                str(venv_python),
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                *dependencies,
            ],
            text=True,
            capture_output=True,
            check=False,
        )
        if completed.returncode != 0:
            if completed.stdout:
                print(completed.stdout, file=sys.stderr, end="")
            if completed.stderr:
                print(completed.stderr, file=sys.stderr, end="")
            raise subprocess.CalledProcessError(completed.returncode, completed.args)

    marker_path.write_text(
        json.dumps(
            {
                "fingerprint": fingerprint,
                "dependencies": dependencies,
                "python": str(venv_python),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )


def exec_server(plugin_root: Path, venv_python: Path) -> None:
    environment = os.environ.copy()
    source_path = str(plugin_root / "src")
    existing_pythonpath = environment.get("PYTHONPATH")
    environment["PYTHONPATH"] = source_path if not existing_pythonpath else f"{source_path}{os.pathsep}{existing_pythonpath}"
    environment["PYTHONNOUSERSITE"] = "1"
    os.execve(
        str(venv_python),
        [str(venv_python), "-m", "claude_codex_mcp.server"],
        environment,
    )


def main() -> int:
    if sys.version_info < MINIMUM_PYTHON_VERSION:
        version = ".".join(str(part) for part in sys.version_info[:3])
        return fail(f"claude-code plugin requires Python 3.11+ when uv is not installed. Current Python is {version}.")

    args = parse_args()
    plugin_root = Path(args.plugin_root).expanduser().resolve()
    plugin_data = Path(args.plugin_data).expanduser().resolve()
    pyproject_path = plugin_root / "pyproject.toml"

    if not pyproject_path.is_file():
        return fail(f"claude-code plugin could not find pyproject.toml at: {pyproject_path}")

    try:
        plugin_data.mkdir(parents=True, exist_ok=True)
        dependencies = read_runtime_dependencies(pyproject_path)
        fingerprint = dependency_fingerprint(pyproject_path, dependencies)
        venv_python = ensure_virtualenv(plugin_data / VENV_DIRECTORY_NAME)
        ensure_pip(venv_python)
        install_dependencies_if_needed(plugin_data, venv_python, dependencies, fingerprint)
        exec_server(plugin_root, venv_python)
    except subprocess.CalledProcessError as error:
        return fail(f"claude-code plugin failed to install Python dependencies: exit status {error.returncode}.", error.returncode)
    except Exception as error:
        return fail(f"claude-code plugin failed to start without uv: {error}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
