#!/usr/bin/env python3
"""@brief Runs one workflow unit headless with `claude -p` and prints a one-line summary.

Usage: run_unit.py --prompt <text> --log <path> [--permission-mode auto] [--budget <usd>]
                   [--plugin-dir <dir>] [--settings <file>]
Output: result=<subtype> exit=<n> session=<id> cost=<usd> peak=<tokens> window=<tokens> agents=<n>
Values the log does not contain print as `-`. Exits with the exit code of `claude`.
"""

import argparse
import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

PERMISSION_MODES = ("auto", "acceptEdits", "default", "dontAsk", "plan")  # no bypassPermissions
AGENT_TOOLS = ("Agent", "Task")  # Task is the older name of the Agent tool
CONTEXT_FIELDS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
CANNOT_START = 127  # exit code when `claude` cannot be started


@dataclass
class Summary:
    """@brief Outcome of one unit; None marks a value the log did not contain."""

    result: str = "unknown"
    exit: int = 0
    session: str | None = None
    cost: float | None = None
    peak: int = 0
    window: int | None = None
    agents: int = 0

    def line(self) -> str:
        """@brief The summary line the orchestrator reads."""
        cost = "-" if self.cost is None else f"{self.cost:.2f}"
        return (f"result={self.result} exit={self.exit} session={_shown(self.session)} "
                f"cost={cost} peak={self.peak} window={_shown(self.window)} "
                f"agents={self.agents}")


def _shown(value: object) -> str:
    return "-" if value is None else str(value)


def context_tokens(usage: dict) -> int:
    """@brief Context size of one API request: fresh input plus cache read and cache creation."""
    return sum(value for field in CONTEXT_FIELDS
               if isinstance(value := usage.get(field), int))


def read_events(log: Path) -> Iterator[dict]:
    """@brief Yields the JSON objects of a stream-json log; skips lines that do not parse."""
    try:
        with log.open(encoding="utf-8", errors="replace") as lines:
            for line in lines:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict):
                    yield event
    except OSError:
        return


def summarize(log: Path, exit_code: int) -> Summary:
    """@brief Summary of a stream-json log; a log without result event gives result `unknown`.

    Peak and agents count main-session messages only: subagent events carry
    `parent_tool_use_id` and have a context of their own.
    """
    summary = Summary(exit=exit_code)
    main_models = set()
    agent_calls = set()
    result = None
    for event in read_events(log):
        if summary.session is None and isinstance(event.get("session_id"), str):
            summary.session = event["session_id"]
        if event.get("type") == "result":
            result = event
            continue
        message = event.get("message")
        if (event.get("type") != "assistant" or event.get("parent_tool_use_id")
                or not isinstance(message, dict)):
            continue
        main_models.add(message.get("model"))
        if isinstance(message.get("usage"), dict):
            summary.peak = max(summary.peak, context_tokens(message["usage"]))
        for block in message.get("content") or []:
            if (isinstance(block, dict) and block.get("type") == "tool_use"
                    and block.get("name") in AGENT_TOOLS):
                agent_calls.add(block.get("id"))
    summary.agents = len(agent_calls)
    if result is not None:
        _apply_result(summary, result, main_models)
    return summary


def _apply_result(summary: Summary, result: dict, main_models: set) -> None:
    if isinstance(result.get("subtype"), str):
        summary.result = result["subtype"]
    cost = result.get("total_cost_usd")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool):
        summary.cost = float(cost)
    model_usage = result.get("modelUsage")
    if isinstance(model_usage, dict):
        windows = [entry.get("contextWindow") for name, entry in model_usage.items()
                   if name in main_models and isinstance(entry, dict)]
        windows = [window for window in windows if isinstance(window, int)]
        summary.window = max(windows) if windows else None


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run one workflow unit headless.")
    parser.add_argument("--prompt", required=True, help="prompt or slash command of the unit")
    parser.add_argument("--log", required=True, type=Path, help="stream-json log to write")
    parser.add_argument("--permission-mode", default="auto", choices=PERMISSION_MODES)
    parser.add_argument("--budget", type=float, help="USD; passed as --max-budget-usd")
    parser.add_argument("--plugin-dir", help="load the plugin from this directory")
    parser.add_argument("--settings", help="settings file or JSON passed to claude")
    return parser.parse_args(argv)


def build_command(args: argparse.Namespace) -> list[str]:
    """@brief Command line of the unit; never `--bare`, which skips plugin hooks."""
    command = [shutil.which("claude") or "claude", "-p", args.prompt,
               "--output-format", "stream-json", "--verbose",
               "--permission-mode", args.permission_mode]
    if args.budget is not None:
        command += ["--max-budget-usd", str(args.budget)]
    if args.plugin_dir:
        command += ["--plugin-dir", args.plugin_dir]
    if args.settings:
        command += ["--settings", args.settings]
    return command


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    args.log.parent.mkdir(parents=True, exist_ok=True)
    with args.log.open("wb") as log:
        try:
            # an inherited, open stdin makes `claude -p` wait 3 s for piped input
            exit_code = subprocess.run(build_command(args), stdin=subprocess.DEVNULL,
                                       stdout=log).returncode
        except OSError as error:
            print(f"run_unit: cannot start claude: {error}", file=sys.stderr)
            exit_code = CANNOT_START
    print(summarize(args.log, exit_code).line(), flush=True)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
