#!/usr/bin/env python3
"""@brief Context guard hook: tells the main session to hand over at its context threshold.

Usage: context_guard.py post-tool-use | pre-compact   (hook input JSON on stdin)
Active only in projects with `.workflow/project.md`. Peak per session goes to
`.workflow/runs/context-<session-id>.txt`. Fails open: any error, also empty stdin, gives no
output and exit 0; the `python` fallback in hooks.json relies on that.
"""

import json
import os
import re
import sys
from pathlib import Path

PROJECT_MD = Path(".workflow") / "project.md"
RUNS_DIR = Path(".workflow") / "runs"
CONTEXT_FIELDS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
DEFAULT_THRESHOLD = 70.0  # % of the window (E3)
DEFAULT_WINDOW = 1_000_000  # tokens (E6)
THRESHOLD_FIELD = "context threshold (%)"  # field names of E13, compared in lower case
WINDOW_FIELD = "context window (tokens)"
SESSION_ID = re.compile(r"[A-Za-z0-9_-]+")
TAIL_BLOCK = 256 * 1024  # bytes read per step from the end of the transcript
COMPACTED = "compacted"
SUMMARY_INSTRUCTIONS = ("This session runs a dev-workflow unit. Keep in the summary, verbatim: "
                        "the unit (skill and arguments), the step reached, the start commit "
                        "and every open decision.")


def context_tokens(usage: dict) -> int:
    """@brief Context size of one API request: fresh input plus cache read and cache creation."""
    return sum(value for field in CONTEXT_FIELDS
               if isinstance(value := usage.get(field), int))


def read_settings(project_md: Path) -> tuple[float, int]:
    """@brief Threshold (%) and window (tokens) from the section "Sessions" of project.md.

    Missing, placeholder or out-of-range values give the defaults; the window may carry
    thousands separators (`1,000,000`).
    """
    threshold, window = DEFAULT_THRESHOLD, DEFAULT_WINDOW
    in_sessions = False
    for line in project_md.read_text(encoding="utf-8", errors="replace").splitlines():
        if re.match(r"#{1,2}\s", line):
            in_sessions = re.fullmatch(r"##\s+Sessions\s*", line, re.IGNORECASE) is not None
            continue
        field = re.match(r"\s*[-*]\s*([^:]+):\s*(.*)", line)
        if not in_sessions or field is None:
            continue
        name, value = field.group(1).strip().lower(), field.group(2)
        if name == THRESHOLD_FIELD and (number := re.match(r"\d+(\.\d+)?", value)):
            if 0 < float(number.group()) <= 100:
                threshold = float(number.group())
        elif name == WINDOW_FIELD and (number := re.match(r"\d[\d,._' ]*", value)):
            if (tokens := int(re.sub(r"\D", "", number.group()))) > 0:
                window = tokens
    return threshold, window


def _main_context(line: bytes) -> int:
    """@brief Context of a transcript line if it is a main-session assistant entry, else 0."""
    if b'"assistant"' not in line:
        return 0
    try:
        entry = json.loads(line)
    except ValueError:
        return 0
    if not isinstance(entry, dict) or entry.get("type") != "assistant" or entry.get("isSidechain"):
        return 0
    message = entry.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    return context_tokens(usage) if isinstance(usage, dict) else 0


def last_main_context(transcript: Path) -> int | None:
    """@brief Context of the last main-session request in the transcript, read from its end.

    Entries with zero usage (synthetic error messages) are skipped.
    @return None if the transcript holds no such entry.
    """
    with transcript.open("rb") as file:
        end = file.seek(0, os.SEEK_END)
        cut = b""  # start of a line that continues into the block read before
        while end > 0:
            start = max(0, end - TAIL_BLOCK)
            file.seek(start)
            lines = (file.read(end - start) + cut).split(b"\n")
            cut = lines.pop(0) if start > 0 else b""
            for line in reversed(lines):
                if tokens := _main_context(line):
                    return tokens
            end = start
    return None


def _read_peak_file(peak_file: Path) -> tuple[int | None, bool]:
    if not peak_file.is_file():
        return None, False
    text = peak_file.read_text(encoding="utf-8")
    peak = re.match(r"peak=(\d+)", text)
    return (int(peak.group(1)) if peak else None), COMPACTED in text.splitlines()


def record_peak(peak_file: Path, tokens: int, window: int) -> None:
    """@brief Raises the peak line of the peak file to tokens; keeps the compacted mark."""
    peak, compacted = _read_peak_file(peak_file)
    if peak is not None and peak >= tokens:
        return
    lines = [f"peak={tokens} window={window} percent={tokens * 100 // window}"]
    if compacted:
        lines.append(COMPACTED)
    peak_file.parent.mkdir(parents=True, exist_ok=True)
    peak_file.write_text("".join(line + "\n" for line in lines), encoding="utf-8")


def mark_compacted(peak_file: Path) -> None:
    """@brief Appends the line `compacted` to the peak file once."""
    if _read_peak_file(peak_file)[1]:
        return
    peak_file.parent.mkdir(parents=True, exist_ok=True)
    with peak_file.open("a", encoding="utf-8") as file:
        file.write(COMPACTED + "\n")


def peak_file_of(project: Path, hook_input: dict) -> Path | None:
    """@brief The session's peak file; None if the session id is unusable as a file name."""
    session = hook_input.get("session_id")
    if not isinstance(session, str) or not SESSION_ID.fullmatch(session):
        return None
    return project / RUNS_DIR / f"context-{session}.txt"


def guard_line(tokens: int, threshold: float, window: int) -> str:
    return (f"Context {tokens * 100 // window} % (threshold {threshold:g} %): "
            "finish the current step, write the handoff, end the session.")


def post_tool_use(hook_input: dict, project: Path) -> str | None:
    """@brief Records the peak; at or above the threshold returns the hook output JSON."""
    if hook_input.get("agent_id"):  # a subagent's call: own context, the line would reach it
        return None
    threshold, window = read_settings(project / PROJECT_MD)
    tokens = last_main_context(Path(hook_input["transcript_path"]))
    if tokens is None:
        return None
    if peak_file := peak_file_of(project, hook_input):
        record_peak(peak_file, tokens, window)
    if tokens * 100 < threshold * window:
        return None
    return json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext": guard_line(tokens, threshold, window)}})


def pre_compact(hook_input: dict, project: Path) -> str | None:
    """@brief For auto compaction: marks the peak file, returns the summary instructions.

    Never blocks: a blocked auto compaction lets the window run full.
    """
    if hook_input.get("trigger") != "auto":
        return None
    if peak_file := peak_file_of(project, hook_input):
        mark_compacted(peak_file)
    return SUMMARY_INSTRUCTIONS


MODES = {"post-tool-use": post_tool_use, "pre-compact": pre_compact}


def run(mode: str, stdin: bytes, environ: dict) -> str | None:
    """@brief Output of the hook for one input; None means print nothing.

    @raises Exception on any unreadable input or file; main() turns that into no output.
    """
    hook_input = json.loads(stdin)
    project = Path(environ.get("CLAUDE_PROJECT_DIR") or hook_input["cwd"])
    if mode not in MODES or not (project / PROJECT_MD).is_file():
        return None
    return MODES[mode](hook_input, project)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        output = run(argv[0] if argv else "", sys.stdin.buffer.read(), dict(os.environ))
        if output:
            print(output, flush=True)
    except Exception:  # fail open: a guard error must never disturb the session
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
