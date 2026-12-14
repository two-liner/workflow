---
name: feature-run
description: Orchestrator of the feature workflow – runs the open work packages (WPs) of an approved concept.md and then the finish unit, each in a fresh headless session started through the plugin's run_unit.py, keeps only one summary line and the status per unit, continues a WP the context guard handed over, and stops with `claude --resume <session-id>` when a unit needs the user. Use when a designed feature is to be implemented as a whole ("run the feature", "implement all work packages", "continue the feature"), or when a unit names `/dev-workflow:feature-run` as its next command. Not for a single WP (use feature-implement), nor for concept, PR review or bugfix.
argument-hint: "<feature-name>"
---

# Run feature (process 1, phase 2, orchestrated)

> Commands, paths and tools in this skill are defaults only. What
> `.workflow/project.md` says – including "Project-specific rules" – takes
> precedence. Only the process is fixed.
>
> **Languages:** talk to the user in the conversation language from `project.md`
> (default: German). Write everything else in English.

This session is the **orchestrator**. It does no feature work: every unit – a
work package or `finish` – runs in a fresh headless session, where
`/dev-workflow:feature-implement` does it and writes its handoff into
`progress.md`. The orchestrator keeps per unit only the command, one summary
line and the unit's status, so its own context stays small. Its state is
`progress.md`: running `feature-run` again continues where it stopped.

## Rules for the orchestrator

- **Status only (R5).** Never read code, diffs, `git log`, the run logs in
  `.workflow/runs/`, agent reports, a WP's "Result" or a unit's transcript. Read
  only what section "Reading the state" names.
- **Never do a unit's work** – no implementing, testing, reviewing, committing,
  and no repairs to what a unit wrote. If something looks wrong, stop (R6).
- **Permission mode** for the units: `Permission mode (headless)` from
  "Sessions", default `auto`. Never `bypassPermissions`: if `project.md` asks
  for it, stop and say so.
- **Wait, do not poll.** Start each unit in the background and end your turn;
  the completion notification starts your next turn – also in a headless
  session, which stays open while the unit runs. No sleeping, no reading the
  output or the log while the unit runs.
- **Your only write** is one line per run in the Orchestrator log of
  `progress.md`; the next unit commits it with its own `progress.md` changes.

## Reading the state

The feature folder is `<feature documents location>/<feature>/` (default
`docs/features/<feature>/`). Use your search tool, not whole-file reads:

- **Table:** lines matching `^\| WP-|^## Orchestrator log` in `progress.md`,
  with line numbers – the status rows and where the log starts.
- **Handoff of a WP:** the line matching `^### WP-n ` and the 14 lines after it
  (Status, Resume at, Open decisions, Sessions). For `finish`: `^### Finish`
  and the 10 lines after it. Read it only when the table status is not `done`,
  and for `finish`.
- **Gate risk** (only with "After each work package: automatic"): the line
  `- Quality gate:` of that WP.

What the handoff says:

| State | How to tell |
|---|---|
| done | table status `done`; for `finish`: Finish `Status: done` |
| handed over | status `in progress`, the last Sessions entry ends with `handed over`, `Open decisions: none` |
| waiting for the user | status `in progress`, `Open decisions` other than `none` |
| blocked | table status `blocked` |
| no handoff | status unchanged or no Sessions entry for the unit's session |

Handovers of a unit = its Sessions entries that end with `handed over`.

## 0. Preparation

1. Read `.workflow/project.md` (missing → skill `workflow-setup`, stop). Note
   the feature documents location, "After each work package" (default
   `confirmation`) and from "Sessions": `Permission mode (headless)` (`auto`),
   `Budget per unit (USD)` (`none`), `Continuations after a handover` (`2`). A
   missing line means the default in brackets.
2. In `concept.md`, search for `^- Status:`, `^### WP-` and `^- Depends on:`.
   Not `approved` → refer to `feature-concept`, stop.
3. Read the table. No `progress.md` → stop: `feature-concept` creates it on
   approval, or `/dev-workflow:feature-implement <feature>` creates it from the
   template.
4. **Interpreter:** run `python3 --version`, then `python --version`; take the
   first that exits 0 and reports Python 3.10 or newer as `<python>`. None →
   stop: the run script and the context guard need Python 3.10+.
5. **Plugin copy:** if `${CLAUDE_PLUGIN_ROOT}` does not lie under a
   `.claude/plugins/` folder, this session loaded the plugin with
   `--plugin-dir`: give every unit `--plugin-dir "${CLAUDE_PLUGIN_ROOT}"` too, so
   it runs the same copy.

## 1. Pick the unit

From the table, in this order:

1. A WP `blocked` → stop (R6) with what its handoff says it needs.
2. The WP `in progress`: read its handoff. Waiting for the user → stop (R6).
   Handovers more than `Continuations after a handover` → stop: the WP is too
   large for one session plus its continuations (R7). Otherwise that WP: it was
   handed over or its session ended early; `feature-implement` resumes it at
   `Resume at`.
3. The first `open` WP in table order whose `Depends on` WPs are all `done`.
4. All WPs `done`: `finish`, unless the Finish handoff says `Status: done` →
   the feature is finished: final report (section "Reports"), stop.

## 2. Run the unit

`<k>` counts the runs of this unit, not of the whole feature: 1 + the lines
`<unit> run …` in the Orchestrator log, so 2 is a WP's first continuation.
From the project root, start with your shell tool, `run_in_background: true`
and the longest `timeout` the tool allows (a background command is stopped at
its timeout, by default after 10 minutes; Claude Code 2.1 allows 7,200,000 ms),
all on one line:

```
<python> "${CLAUDE_PLUGIN_ROOT}/scripts/run_unit.py" --prompt "/dev-workflow:feature-implement <feature> <WP-n | finish>" --log ".workflow/runs/<feature>/<unit>-<k>.jsonl" --permission-mode <mode>
```

- add `--budget <usd>` only if `Budget per unit (USD)` is a number, and
  `--plugin-dir` if step 0.5 says so;
- append the time stamp for the log line: `; date '+%Y-%m-%d %H:%M'` in Bash,
  `; Get-Date -Format 'yyyy-MM-dd HH:mm'` in PowerShell.

Then end your turn with one line, e.g. "WP-2 running (run 1)". A unit takes
minutes; the notification names the task's output file.

## 3. After the unit

1. **Summary:** read the output file: the line
   `result=<subtype> exit=<n> session=<id> cost=<usd> peak=<tokens> window=<tokens> agents=<n>`
   and the time stamp. Nothing else of the run is read.
2. **State:** read the table, and the unit's handoff unless its status is `done`
   – after every run, before logging or deciding anything. `result=success`
   only means the session ended normally: a unit that blocked, handed over or
   waits for the user ends with `success` too.
3. **Log line:** read `progress.md` from `## Orchestrator log` to its end, then
   append as its last line:
   `- <time stamp> <WP-n | finish> run <k>: <summary line> → <state>`, with
   `<state>` one of the table above, or `failed` for a failed run.
4. **Decide:**
   - `result` not `success` or `exit` not 0 → stop (R6): the run failed, e.g. a
     usage limit of the plan, the budget, an error. With `session=-` claude did
     not start; name the log path.
   - No summary line: the background command was stopped, e.g. at its timeout →
     stop (R6); the unit's session is in its table row or handoff.
   - **done**, WP → step 1 for the next unit. First ask the user if "After each
     work package" is `confirmation`, or if it is `automatic` and the WP's
     `Quality gate` line names a risk for following WPs: "WP-n done (summary). Start
     <next unit>?" In a headless session the question ends the session; running
     `feature-run` again is the confirmation.
   - **done**, `finish` → final report, stop.
   - **handed over** → the same unit again (step 1 checks the limit, R7).
   - **waiting for the user**, **blocked**, **no handoff** → stop (R6).

## When the context guard fires

If the guard line reaches this session, finish the log line of the unit that
just ended, start no further unit, and report as for a stop with
`/dev-workflow:feature-run <feature>` (a new session) as the way on.

## Reports

Keep them short; the details are in `progress.md`.

**Stop (R6, R7):**

- which unit stopped and why: the handoff's open decision or blocker, the
  failed result, "no handoff", or "handed over <n> times – cut the WP smaller in
  the concept"
- `claude --resume <session-id>` (the unit's session, run in the project
  directory) to answer or continue there; or
  `/dev-workflow:feature-implement <feature> <WP-n>` in a new session
- then `/dev-workflow:feature-run <feature>` to continue the run
- the units of this run: one line each with unit, run, result, cost, peak (`%`
  of the window) and state

**Final report** (all WPs and `finish` done): the units of this run as above,
their summed cost (a list-price estimate; with a subscription it counts
against the plan's usage limits), the path of `pr-description.md`, the next
commands from the Finish handoff (push, create the PR, then
`/dev-workflow:pr-review <PR>`), and that the last log line in `progress.md`
is not committed yet, as no unit follows to take it along.
