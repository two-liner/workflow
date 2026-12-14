"""@brief Tests for plugins/dev-workflow/scripts/run_unit.py on recorded stream-json logs."""

import contextlib
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "run_unit"

_spec = importlib.util.spec_from_file_location(
    "run_unit", ROOT / "plugins" / "dev-workflow" / "scripts" / "run_unit.py")
run_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_unit)


def largest_subagent_context(log: Path) -> int:
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    return max(run_unit.context_tokens(event["message"]["usage"]) for event in events
               if event["type"] == "assistant" and event["parent_tool_use_id"])


def fake_claude(fixture: str, exit_code: int):
    """@brief Stands in for subprocess.run: writes the fixture as claude's stdout."""
    def run(command, stdin, stdout):
        stdout.write((FIXTURES / fixture).read_bytes())
        return subprocess.CompletedProcess(command, exit_code)
    return run


class RunUnitTest(unittest.TestCase):
    def test_summary_success(self):
        summary = run_unit.summarize(FIXTURES / "success.jsonl", 0)
        self.assertEqual(summary.line(),
                         "result=success exit=0 session=7d2f3c1e-5a4b-4c8d-9e0f-1a2b3c4d5e6f "
                         "cost=0.42 peak=61505 window=1000000 agents=2")

    def test_peak_skips_subagents(self):
        log = FIXTURES / "success.jsonl"
        summary = run_unit.summarize(log, 0)
        self.assertGreater(largest_subagent_context(log), summary.peak)
        self.assertEqual(summary.peak, 61505)

    def test_peak_sums_three_fields(self):
        summary = run_unit.summarize(FIXTURES / "success.jsonl", 0)
        # msg_main_02: input + cache read + cache creation
        self.assertEqual(summary.peak, 5 + 60000 + 1500)

    def test_budget_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "runs" / "wp-1.jsonl"
            output = io.StringIO()
            with mock.patch.object(run_unit.subprocess, "run",
                                   fake_claude("budget_error.jsonl", 1)), \
                    contextlib.redirect_stdout(output):
                exit_code = run_unit.main(["--prompt", "/dev-workflow:workflow-setup",
                                           "--log", str(log), "--budget", "0.01"])
            self.assertTrue(log.is_file())
        self.assertEqual(exit_code, 1)
        self.assertEqual(output.getvalue(),
                         "result=error_max_budget_usd exit=1 "
                         "session=a0e5d7be-a3c7-4307-8dd1-d6dbcf7c39f9 cost=0.16 peak=51041 "
                         "window=1000000 agents=0\n")

    def test_unparsable_log(self):
        summary = run_unit.summarize(FIXTURES / "truncated.jsonl", 1)
        self.assertEqual(summary.line(),
                         "result=unknown exit=1 session=c3d4e5f6-0718-4293-a4b5-c6d7e8f90a1b "
                         "cost=- peak=52465 window=- agents=0")

    def test_missing_log(self):
        summary = run_unit.summarize(FIXTURES / "does-not-exist.jsonl", 127)
        self.assertEqual(summary.line(),
                         "result=unknown exit=127 session=- cost=- peak=0 window=- agents=0")

    def test_command_line(self):
        args = run_unit.parse_args(["--prompt", "/dev-workflow:feature-implement f WP-1",
                                    "--log", "x.jsonl", "--plugin-dir", "plugins/dev-workflow",
                                    "--settings", "off.json"])
        command = run_unit.build_command(args)
        self.assertEqual(command[1:], ["-p", "/dev-workflow:feature-implement f WP-1",
                                       "--output-format", "stream-json", "--verbose",
                                       "--permission-mode", "auto",
                                       "--plugin-dir", "plugins/dev-workflow",
                                       "--settings", "off.json"])

    def test_budget_passed_as_max_budget(self):
        args = run_unit.parse_args(["--prompt", "p", "--log", "x.jsonl", "--budget", "2.5"])
        self.assertEqual(run_unit.build_command(args)[-2:], ["--max-budget-usd", "2.5"])

    def test_rejects_bypass_permissions(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            run_unit.parse_args(["--prompt", "p", "--log", "x.jsonl",
                                 "--permission-mode", "bypassPermissions"])


if __name__ == "__main__":
    unittest.main()
