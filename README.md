# cc-plugin-codex

This repository contains a local Codex plugin that lets Codex call the installed
Claude Code CLI through a stdio MCP server.

## What is included

- A repo marketplace at `.agents/plugins/marketplace.json`.
- A Codex plugin at `plugins/claude-code`.
- A Python MCP server with these tools:
  - `claude_setup`
  - `claude_ask`
  - `claude_fix`
  - `claude_continue`
  - `claude_task`
  - `claude_status`
  - `claude_result`
  - `claude_cancel`

`claude_task` defaults to the current repository, `write=true`,
`model=claude-fable-5`, `effort=high`, and the latest Claude session from the
current Codex session. Use `claude_ask` when Claude Code should not edit files.
Set `new_conversation=true` when Claude should start a new conversation.

## Development

```bash
uv sync --project plugins/claude-code
uv run --project plugins/claude-code python -m pytest
uv run --project plugins/claude-code python /home/sigurd/.codex/skills/.system/plugin-creator/scripts/validate_plugin.py /home/sigurd/cc-plugin-codex/plugins/claude-code
```

## Install locally

```bash
codex plugin marketplace add /home/sigurd/cc-plugin-codex
codex plugin add claude-code@cc-plugin-codex
```

Start a new Codex thread after installing the plugin.

The local MCP config in `plugins/claude-code/.mcp.json` points at this checkout:
`/home/sigurd/cc-plugin-codex/plugins/claude-code`. If you move the repository,
update that path and reinstall the plugin.
