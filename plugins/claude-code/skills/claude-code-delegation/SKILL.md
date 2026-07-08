---
name: claude-code-delegation
description: Use when Codex should call local Claude Code through the claude-code MCP tools for a second implementation, diagnosis, or review pass.
---

Use the `claude-code` MCP tools when the user asks Codex to call Claude, Claude Code, or another coding agent from the current Codex task.

## Workflow

1. Call `claude_setup` before the first Claude Code task in a Codex session. Omit `workspace_path` unless the user names another repository.
2. Use `claude_ask` for read-only questions and reviews.
3. Use `claude_fix` when the user wants Claude Code to edit files.
4. Use `claude_task` for advanced calls. It defaults to:
   - the current repository for `workspace_path`;
   - `write=true`;
   - `model="claude-fable-5"`;
   - `effort="high"`;
   - the latest Claude session from this Codex session.
5. Set `new_conversation=true` only when the user asks to start a new Claude conversation.
6. If a result includes `conversation_warning`, tell the user that the next Claude call should start a new conversation.
7. Use `background=true` for long tasks, then call `claude_status` and `claude_result`.
8. Use `claude_cancel` only when the user asks to stop a running background job.

## Write Policy

`claude_task` and `claude_fix` default to `write=true`. Use `claude_ask` when Claude should not edit files. In read-only mode, the MCP server passes Claude Code `--permission-mode plan` and disables edit tools. If a read-only run changes a Git workspace, the job is marked as failed.

When `write=true`, Claude Code runs with `--permission-mode acceptEdits`. Do not use `--dangerously-skip-permissions`.
