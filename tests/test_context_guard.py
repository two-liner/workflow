"""@brief Tests for plugins/dev-workflow/scripts/context_guard.py on recorded hook inputs."""

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins" / "dev-workflow" / "scripts" / "context_guard.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "context_guard"
TEMPLATE = (ROOT / "plugins" / "dev-workflow" / "skills" / "workflow-setup" / "templates"
            / "project.md")
SESSIONS_FIELDS = ["Mode", "Permission mode (headless)", "Budget per unit (USD)",
                   "Context threshold (%)", "Context window (tokens)",
                   "Continuations after a handover"]  # E13 of the plan
SESSION = "e98365cd-056f-4883-ad55-fb1603b914b0"  # session id of the recorded inputs
GUARD_70 = ("Context 70 % (threshold 70 %): finish the current step, write the handoff, "
            "end the session.")

_spec = importlib.util.spec_from_file_location("context_guard", SCRIPT)
context_guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(context_guard)


def sessions_section(*fields: str) -> str:
    return "# Workflow configuration\n\n## Sessions\n\n" + "".join(f"- {f}\n" for f in fields)


class ContextGuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.project_md = self.project / ".workflow" / "project.md"
        self.project_md.parent.mkdir()
        self.project_md.write_text("# Workflow configuration\n", encoding="utf-8")
        self.peak_file = self.project / ".workflow" / "runs" / f"context-{SESSION}.txt"

    def hook_input(self, fixture: str, transcript: str | Path, **fields) -> bytes:
        hook_input = json.loads((FIXTURES / fixture).read_text(encoding="utf-8"))
        hook_input.update(transcript_path=str(FIXTURES / transcript), **fields)
        return json.dumps(hook_input).encode()

    def post_tool_use(self, transcript: str | Path, fixture="post_tool_use_main.json"):
        return context_guard.run("post-tool-use", self.hook_input(fixture, transcript),
                                 {"CLAUDE_PROJECT_DIR": str(self.project)})

    def pre_compact(self, **fields):
        return context_guard.run("pre-compact",
                                 self.hook_input("pre_compact_auto.json", "fill_700k.jsonl",
                                                 **fields),
                                 {"CLAUDE_PROJECT_DIR": str(self.project)})

    def main(self, mode: str, stdin: bytes) -> tuple[int, str]:
        output = io.StringIO()
        with mock.patch.object(context_guard.sys, "stdin", io.TextIOWrapper(io.BytesIO(stdin))), \
                mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": str(self.project)}), \
                contextlib.redirect_stdout(output):
            exit_code = context_guard.main([mode])
        return exit_code, output.getvalue()

    def transcript_copy(self, fixture: str, *lines: str) -> Path:
        copy = self.project / fixture
        shutil.copyfile(FIXTURES / fixture, copy)
        with copy.open("a", encoding="utf-8") as transcript:
            transcript.writelines(lines)
        return copy

    def test_below_threshold_silent(self):
        self.assertIsNone(self.post_tool_use("fill_690k.jsonl"))
        self.assertEqual(self.peak_file.read_text(encoding="utf-8"),
                         "peak=690000 window=1000000 percent=69\n")

    def test_at_threshold_warns(self):
        output = json.loads(self.post_tool_use("fill_700k.jsonl"))
        self.assertEqual(output, {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                                         "additionalContext": GUARD_70}})

    def test_project_threshold_used(self):
        self.project_md.write_text(sessions_section("Context threshold (%): 50"),
                                   encoding="utf-8")
        output = json.loads(self.post_tool_use("fill_690k.jsonl"))
        self.assertEqual(output["hookSpecificOutput"]["additionalContext"],
                         "Context 69 % (threshold 50 %): finish the current step, "
                         "write the handoff, end the session.")

    def test_project_window_used(self):
        self.project_md.write_text(sessions_section("Context window (tokens): 900,000"),
                                   encoding="utf-8")
        output = json.loads(self.post_tool_use("fill_690k.jsonl"))
        self.assertTrue(output["hookSpecificOutput"]["additionalContext"]
                        .startswith("Context 76 % (threshold 70 %)"))
        self.assertTrue(self.peak_file.read_text(encoding="utf-8")
                        .startswith("peak=690000 window=900000 "))

    def test_settings_defaults(self):
        cases = {
            "no section": "# Workflow configuration\n\n## General\n\n"
                          "- Context threshold (%): 50\n",
            "placeholders": sessions_section("Context threshold (%): <e.g. 70>",
                                             "Context window (tokens): <e.g. 1,000,000>"),
            "out of range": sessions_section("Context threshold (%): 0",
                                             "Context window (tokens): 0"),
            "after the section": sessions_section("Mode: manual")
                                 + "\n## Git\n\n- Context window (tokens): 200000\n",
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.project_md.write_text(text, encoding="utf-8")
                self.assertEqual(context_guard.read_settings(self.project_md), (70.0, 1_000_000))

    def test_settings_read(self):
        self.project_md.write_text(sessions_section("Mode: orchestrated",
                                                    "Context threshold (%): 6",
                                                    "Context window (tokens): 200 000"),
                                   encoding="utf-8")
        self.assertEqual(context_guard.read_settings(self.project_md), (6.0, 200_000))

    def test_template_matches_guard(self):
        template = TEMPLATE.read_text(encoding="utf-8")
        section = template.split("\n## Sessions\n", 1)[1].split("\n## ", 1)[0]
        self.assertEqual(re.findall(r"^- ([^:]+):", section, re.MULTILINE), SESSIONS_FIELDS)
        self.project_md.write_text(template, encoding="utf-8")
        # other defaults while parsing: the template's values must be read, not defaulted
        with mock.patch.multiple(context_guard, DEFAULT_THRESHOLD=1.0, DEFAULT_WINDOW=1):
            settings = context_guard.read_settings(self.project_md)
        self.assertEqual(settings, (context_guard.DEFAULT_THRESHOLD, context_guard.DEFAULT_WINDOW))

    def test_inactive_without_project_md(self):
        self.project_md.unlink()
        self.assertIsNone(self.post_tool_use("fill_700k.jsonl"))
        self.assertIsNone(self.pre_compact())
        self.assertFalse((self.project / ".workflow" / "runs").exists())

    def test_subagent_entry_ignored(self):
        self.assertIsNone(self.post_tool_use("subagent_last.jsonl"))
        self.assertTrue(self.peak_file.read_text(encoding="utf-8").startswith("peak=690000 "))

    def test_subagent_call_silent(self):
        self.assertIsNone(self.post_tool_use("fill_700k.jsonl",
                                             fixture="post_tool_use_subagent.json"))
        self.assertFalse(self.peak_file.exists())

    def test_zero_usage_entry_skipped(self):
        synthetic = {"type": "assistant", "isSidechain": False, "message": {
            "model": "<synthetic>", "role": "assistant",
            "content": [{"type": "text", "text": "API Error"}],
            "usage": {"input_tokens": 0, "cache_read_input_tokens": 0,
                      "cache_creation_input_tokens": 0, "output_tokens": 0}}}
        transcript = self.transcript_copy("fill_700k.jsonl", json.dumps(synthetic) + "\n")
        output = json.loads(self.post_tool_use(transcript))
        self.assertEqual(output["hookSpecificOutput"]["additionalContext"], GUARD_70)

    def test_broken_last_line_skipped(self):
        transcript = self.transcript_copy("fill_700k.jsonl", '{"type": "assistant", "mess')
        output = json.loads(self.post_tool_use(transcript))
        self.assertEqual(output["hookSpecificOutput"]["additionalContext"], GUARD_70)

    def test_reads_lines_across_blocks(self):
        with mock.patch.object(context_guard, "TAIL_BLOCK", 64):
            self.assertEqual(context_guard.last_main_context(FIXTURES / "fill_690k.jsonl"),
                             690_000)

    def test_peak_only_rises(self):
        self.post_tool_use("fill_700k.jsonl")
        self.post_tool_use("fill_690k.jsonl")
        self.assertEqual(self.peak_file.read_text(encoding="utf-8"),
                         "peak=700000 window=1000000 percent=70\n")

    def test_fail_open(self):
        main_input = (FIXTURES / "post_tool_use_main.json").read_bytes()
        cases = {
            "missing transcript": ("post-tool-use", self.hook_input(
                "post_tool_use_main.json", "does-not-exist.jsonl")),
            "broken line": ("post-tool-use", self.hook_input("post_tool_use_main.json",
                                                             "broken.jsonl")),
            "empty stdin": ("post-tool-use", b""),
            "not JSON": ("post-tool-use", b"{\"session_id\": "),
            "JSON list": ("post-tool-use", b"[]"),
            "unknown mode": ("stop", main_input),
        }
        for name, (mode, stdin) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.main(mode, stdin), (0, ""))

    def test_empty_stdin_silent_as_process(self):
        # hooks.json runs a second interpreter after the first one has consumed stdin
        result = subprocess.run([sys.executable, str(SCRIPT), "post-tool-use"], input=b"",
                                capture_output=True, timeout=30,
                                env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.project)})
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"", b""))

    def test_main_prints_guard_line(self):
        stdin = self.hook_input("post_tool_use_main.json", "fill_700k.jsonl")
        exit_code, output = self.main("post-tool-use", stdin)
        self.assertEqual(exit_code, 0)
        self.assertEqual(json.loads(output)["hookSpecificOutput"]["additionalContext"], GUARD_70)

    def test_pre_compact_marks(self):
        self.post_tool_use("fill_690k.jsonl")
        self.assertEqual(self.pre_compact(), context_guard.SUMMARY_INSTRUCTIONS)
        self.pre_compact()
        self.assertEqual(self.peak_file.read_text(encoding="utf-8").splitlines(),
                         ["peak=690000 window=1000000 percent=69", "compacted"])

    def test_peak_rise_keeps_compacted(self):
        self.pre_compact()
        self.post_tool_use("fill_700k.jsonl")
        self.assertEqual(self.peak_file.read_text(encoding="utf-8").splitlines(),
                         ["peak=700000 window=1000000 percent=70", "compacted"])

    def test_pre_compact_manual_silent(self):
        self.assertIsNone(self.pre_compact(trigger="manual"))
        self.assertFalse(self.peak_file.exists())


if __name__ == "__main__":
    unittest.main()
