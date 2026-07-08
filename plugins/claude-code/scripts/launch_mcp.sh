#!/usr/bin/env bash
set -euo pipefail

plugin_root="${PLUGIN_ROOT:-${CLAUDE_PLUGIN_ROOT:-$PWD}}"
plugin_data="${PLUGIN_DATA:-${CLAUDE_PLUGIN_DATA:-${XDG_CACHE_HOME:-$HOME/.cache}/claude-code-codex-plugin}}"

if [ ! -f "$plugin_root/pyproject.toml" ]; then
  echo "claude-code plugin could not find pyproject.toml at: $plugin_root" >&2
  echo "Set PLUGIN_ROOT to the plugin directory or start the server from the plugin directory." >&2
  exit 127
fi

mkdir -p "$plugin_data"

if command -v uv >/dev/null 2>&1; then
  export UV_PROJECT_ENVIRONMENT="$plugin_data/.venv"
  exec uv run --project "$plugin_root" claude-codex-mcp
fi

python_bin="${PYTHON:-}"
if [ -z "$python_bin" ]; then
  python_bin="$(command -v python3.11 || command -v python3 || command -v python || true)"
fi

if [ -z "$python_bin" ]; then
  echo "claude-code plugin requires uv, or Python 3.11+ with pip." >&2
  exit 127
fi

exec "$python_bin" "$plugin_root/scripts/launch_mcp.py" \
  --plugin-root "$plugin_root" \
  --plugin-data "$plugin_data"
