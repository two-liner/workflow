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
PLUGIN = ROOT / "plugins" / "dev-workflow"
SCRIPT = PLUGIN / "scripts" / "context_guard.py"
HOOKS_JSON = PLUGIN / "hooks" / "hooks.json"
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
        # hooks.json runs `python` when `python3` failed, maybe after consuming stdin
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


SH_SHIM = """\
#!/bin/sh
name=$(basename "$0")
echo "$name $*" >> "$SHIM_LOG"
if [ "$name" = python3 ] && [ "$SHIM_PYTHON3" = stub ]; then
  echo "Python was not found; run without arguments to install from the Microsoft Store" >&2
  exit 9009
fi
cat > "$SHIM_LOG.$name.stdin"
echo "{\\"from\\": \\"$name\\"}"
"""
CMD_SHIM = """\
@echo off
echo %~n0 %*>> "%SHIM_LOG%"
if "%~n0"=="python3" if "%SHIM_PYTHON3%"=="stub" (
  echo Python was not found; run without arguments to install from the Microsoft Store 1>&2
  exit /b 9009
)
findstr "^" > "%SHIM_LOG%.%~n0.stdin"
echo {"from": "%~n0"}
"""


def hook_shells() -> dict[str, str]:
    """@brief The shells Claude Code runs hook commands in, as far as installed: sh and PowerShell.

    On Windows sh is Git's, also when only `git` is on PATH.
    """
    shells = {}
    sh = shutil.which("sh")
    if sh is None and os.name == "nt" and (git := shutil.which("git")):
        sh = next((str(p) for parent in Path(git).resolve().parents[:3]
                   if (p := parent / "usr" / "bin" / "sh.exe").is_file()), None)
    if sh:
        shells["sh"] = sh
    for name in ("powershell", "pwsh"):
        if path := shutil.which(name):
            shells[name] = path
    return shells


class HookCommandTest(unittest.TestCase):
    """The hooks.json commands in each shell, with `python3` and `python` replaced by shims."""

    shells = hook_shells()

    def setUp(self):
        if not self.shells:
            self.skipTest("neither sh nor PowerShell found")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.project = self.tmp / "project"
        self.project.mkdir()
        self.hook_input = (FIXTURES / "post_tool_use_main.json").read_text(encoding="utf-8")
        for kind, shim, suffix in (("sh", SH_SHIM, ""), ("cmd", CMD_SHIM, ".cmd")):
            (self.tmp / kind).mkdir()
            for name in ("python3", "python"):
                path = self.tmp / kind / (name + suffix)
                path.write_text(shim, encoding="utf-8", newline="\n" if kind == "sh" else "\r\n")
                path.chmod(0o755)

    def run_hook(self, shell: str, event: str, python3: str = "ok") -> tuple[list, str, str]:
        """@return (interpreter, mode) per shim start, stdout, stderr of the hook command."""
        hook = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"][event][0]["hooks"][0]
        native = shell != "sh"  # Claude Code substitutes native paths for PowerShell hooks
        command = (hook["command"]
                   .replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN) if native else PLUGIN.as_posix())
                   .replace("${CLAUDE_PROJECT_DIR}",
                            str(self.project) if native else self.project.as_posix()))
        shims = self.tmp / ("cmd" if native and os.name == "nt" else "sh")
        self.log = self.tmp / f"{shell}-{event}-{python3}.log"
        env = {**os.environ, "PATH": f"{shims}{os.pathsep}{os.environ['PATH']}",
               "CLAUDE_PROJECT_DIR": str(self.project), "SHIM_LOG": str(self.log),
               "SHIM_PYTHON3": python3}
        args = ([self.shells[shell], "-c", command] if shell == "sh" else
                [self.shells[shell], "-NoProfile", "-NonInteractive", "-Command", command])
        result = subprocess.run(args, input=self.hook_input.encode(), capture_output=True,
                                env=env, timeout=60)
        self.assertEqual(result.returncode, 0)
        starts = ([(line.split()[0], line.split()[-1]) for line in
                   self.log.read_text(encoding="utf-8").splitlines()] if self.log.exists() else [])
        return starts, result.stdout.decode().strip(), result.stderr.decode().strip()

    def stdin_of(self, interpreter: str) -> str:
        """@brief Hook input the shim of the last run_hook() received."""
        return Path(f"{self.log}.{interpreter}.stdin").read_text(encoding="utf-8").strip()

    def make_workflow_project(self):
        (self.project / ".workflow").mkdir()
        (self.project / ".workflow" / "project.md").write_text("# Workflow configuration\n",
                                                                encoding="utf-8")

    def test_no_interpreter_outside_workflow_project(self):
        for shell in self.shells:
            for event in ("PostToolUse", "PreCompact"):
                with self.subTest(shell=shell, event=event):
                    self.assertEqual(self.run_hook(shell, event), ([], "", ""))

    def test_one_interpreter_inside(self):
        self.make_workflow_project()
        for shell in self.shells:
            for event, mode in (("PostToolUse", "post-tool-use"), ("PreCompact", "pre-compact")):
                with self.subTest(shell=shell, event=event):
                    starts, stdout, stderr = self.run_hook(shell, event)
                    self.assertEqual(starts, [("python3", mode)])
                    self.assertEqual((stdout, stderr), ('{"from": "python3"}', ""))
                    self.assertEqual(self.stdin_of("python3"), self.hook_input.strip())

    def test_store_stub_falls_back_silently(self):
        self.make_workflow_project()
        for shell in self.shells:
            with self.subTest(shell=shell):
                starts, stdout, stderr = self.run_hook(shell, "PostToolUse", python3="stub")
                self.assertEqual(starts, [("python3", "post-tool-use"), ("python", "post-tool-use")])
                self.assertEqual((stdout, stderr), ('{"from": "python"}', ""))
                self.assertEqual(self.stdin_of("python"), self.hook_input.strip())

    def test_post_tool_use_async_pre_compact_not(self):
        # PreCompact's stdout is the compaction instruction: it must be there before compaction
        hooks = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]
        self.assertTrue(hooks["PostToolUse"][0]["hooks"][0].get("async"))
        self.assertFalse(hooks["PreCompact"][0]["hooks"][0].get("async"))


if __name__ == "__main__":
    unittest.main()
