# cc-plugin-codex

[English](README.md) | 中文

`cc-plugin-codex` 是一个本地 Codex 插件。它让 Codex 使用 stdio MCP server 调用你电脑上已经安装的 Claude Code CLI。

## 安装

在这个仓库根目录运行：

```bash
codex plugin marketplace add .
codex plugin add claude-code@cc-plugin-codex
```

安装或更新插件后，新开一个 Codex 线程。

推荐运行环境：`uv`。

备用运行环境：Python 3.11+ 和 pip。如果 `PATH` 里找不到 `uv`，插件会在
Codex 插件数据目录里创建虚拟环境，并在那里安装运行依赖。如果 `uv`、Python
3.11+ 和 pip 都不可用，MCP server 会退出，并说明缺少什么。

## 人类使用者怎么用

直接用自然语言告诉 Codex 要让 Claude Code 做什么。多数时候不需要手写 MCP 工具名或参数。

例子：

- 让 Claude 只看不改：`让 Claude Code 检查这个仓库，不要改文件。`
- 让 Claude 改文件：`让 Claude Code 修复失败的测试。`
- 继续同一个 Claude 对话：`让 Claude 继续刚才的检查，再看一下最后的改动。`
- 新开一个 Claude 对话：`让 Claude Code 新开一个对话，检查这个模块。`
- 后台跑长任务：`让 Claude Code 在后台处理这个任务。`

## 默认行为

- `workspace_path`：当前 Git 仓库。
- `model`：`claude-fable-5`。
- `effort`：`high`。
- `write`：`claude_task` 和 `claude_fix` 默认是 `true`。
- 只读问题会使用 `claude_ask`，Claude Code 会进入 plan mode，编辑工具会被禁用。
- 同一个 Codex session 会继续最近一次 Claude 对话。
- 只有你要求“新开一个 Claude 对话”或设置 `new_conversation=true` 时，才会新开 Claude 对话。
- 前台任务 `900` 秒后超时。
- 后台任务可以用 `claude_status` 查看，用 `claude_result` 读取结果。
- 当 Claude 返回的上下文使用量接近上限，或单次任务花费偏高时，Codex 会告诉你下次新开 Claude 对话。

## 可以改哪些参数

你可以让 Codex 调 Claude Code 时改这些参数：

- `workspace_path`：使用另一个绝对仓库路径。
- `model`：使用另一个 Claude 模型名。
- `effort`：使用另一个推理强度。
- `write`：设为 `false` 时，Claude 不应改文件。
- `background`：设为 `true` 时，任务在后台运行。
- `max_budget_usd`：给 Claude 任务设置花费上限。
- `timeout_seconds`：修改任务超时时间。
- `new_conversation`：设为 `true` 时，不继续最近一次 Claude 对话。
- `resume_session_id`：继续指定的 Claude 对话。

## 工具

- `claude_setup`：检查 Claude Code 是否已安装、是否已登录。
- `claude_ask`：问只读问题。
- `claude_fix`：让 Claude Code 改文件。
- `claude_continue`：继续当前 Codex session 里记录的最近一次 Claude 对话。
- `claude_task`：高级 Claude Code 任务工具。
- `claude_status`：查看正在运行和最近运行的 Claude Code 任务。
- `claude_result`：读取已完成、失败或取消的任务。
- `claude_cancel`：取消正在后台运行的任务。
