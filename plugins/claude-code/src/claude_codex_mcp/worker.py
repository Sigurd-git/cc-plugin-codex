from __future__ import annotations

import argparse

from claude_codex_mcp.runtime import run_worker


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run a stored Claude Code job.")
    parser.add_argument("--workspace-path", required=True)
    parser.add_argument("--job-id", required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_worker(args.workspace_path, args.job_id)


if __name__ == "__main__":
    main()
