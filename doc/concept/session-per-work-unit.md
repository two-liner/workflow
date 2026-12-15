# One session per work unit: concept

Status: implemented (plugin 0.2.0). Every unit of the dev-workflow (concept, each work
package, finish, PR review, review fix, bugfix analysis, bugfix fix) runs in its own fresh
session, and no session runs its context window full: a guard hands over at a threshold, an
orchestrator chains the units of a feature.

## Goal and scope

- Each work unit starts in a fresh session and can be started from the files alone.
- A session never reaches automatic compaction in normal operation: at a configurable fill
  level (default 70 % of the context window) it finishes its current step, writes a handoff
  and ends; a new session continues.
- `/dev-workflow:feature-run <feature>` runs all open work packages and the finish unit one
  after another, each in its own headless session, and holds nothing but their status.
- Without the orchestrator, every skill ends its unit by naming the command for the next unit
  (manual mode).
- Peak context per session and cost per orchestrated unit are recorded, so work packages that
  were cut too large show up.
- Unchanged: the processes, gates and definitions of done; state lives in files
  (`concept.md`, `progress.md`, `bug.md`, review reports); decisions stay with the user.

Not in scope: running work packages in parallel, orchestrating PR review and bugfix (they use
manual mode), desktop-app side sessions as a backend.

## Idea

- **Work units are session boundaries.** A skill does exactly one unit and stops. The cuts lie
  where the user approves or selects something, or a gate decides anyway.
- **Handoff instead of chat history.** Every unit ends with a handoff block in its state file:
  status, step reached, start/end commit, open decisions, sessions with their peak, next
  command.
- **Orchestrator over `claude -p`.** `feature-run` starts each unit through the plugin's
  `scripts/run_unit.py`, which runs `claude -p "/dev-workflow:feature-implement <feature> WP-n"`
  in the background, writes its `stream-json` log and prints one summary line. The orchestrator
  reads that line plus the WP's status row and handoff. A unit that needs the user stops the
  run; the user continues exactly that session with `claude --resume <session-id>`.
- **Context guard as a plugin hook.** An asynchronous `PostToolUse` hook reads the main
  session's context fill from the transcript and, at the threshold, injects a short
  instruction to wrap up. A `PreCompact` hook is the backstop if the guard did not fire.
- **Long output stays out of the main session.** Build, tests and checks only through the
  `test-runner`; agents get paths and diff commands, not file contents.

## Work units

| Unit | Started with | Ends when | State file | Runs |
|---|---|---|---|---|
| U1 setup | `/dev-workflow:workflow-setup` | `project.md` written, commands verified by the `test-runner` | `.workflow/project.md` | interactive |
| U2 concept | `/dev-workflow:feature-concept <f>` | concept approved, `progress.md` created | `concept.md` | interactive |
| U3 work package | `/dev-workflow:feature-implement <f> [WP-n]` | WP `done` or `blocked`, waiting for the user, or handed over | `progress.md` | headless or interactive |
| U4 finish | `/dev-workflow:feature-implement <f> finish` | traceability and `pr-description.md` written | `progress.md` | headless or interactive |
| U5a PR review | `/dev-workflow:pr-review <PR> [depth]` | report written; entry A or C with findings: the user selected the findings to fix | `.workflow/reviews/<PR id>.md` | interactive |
| U5b review fix | `/dev-workflow:pr-review <PR> [fix <numbers>]` (entries A and C) | the selected findings are fixed | `.workflow/reviews/<PR id>.md` | interactive |
| U6 bugfix analysis | `/dev-workflow:bugfix <id>` | root cause and fix plan await approval | `bug.md` | interactive |
| U7 bugfix fix | `/dev-workflow:bugfix <id> approved` | fixed, gates passed, PR text written | `bug.md` | interactive |

Every unit can also run headless when its invocation carries the answers; a question then ends
the session, which `claude --resume <session-id>` continues.

`bugfix` picks U6 or U7 from the status in `bug.md`. An approval in the invocation of a new
session is recorded and the fix runs there; an approval given in the analysis session is
recorded and that session ends. `pr-review` cuts U5 the same way at the selection: a selection
given in the review session is recorded and the session ends, one in the invocation of a new
session (`fix 1, 3`) is recorded and fixed there. A unit that was handed over by the guard is
continued by the same command; the skill resumes at the step in the handoff.

## Contract

- **R1** A session runs exactly one unit. No skill starts the next unit in the same session –
  also not on "continue", "fix it" or "After each work package: automatic".
- **R2** Every unit ends with a handoff in its state file: status, step reached, start and end
  commit, open decisions, peak context, next command. A fresh session can continue from it
  without the chat. The handoff is written before the unit asks the user anything.
- **R3** When the guard fires, the session finishes the current step (it does not start a new
  one), writes the handoff with status `in progress` and the step to resume at, commits what
  the Git rules allow, and ends. Handing over is not a failure.
- **R4** Build, test and check output never enters the main session: it goes through the
  `test-runner`, reproductions and `git bisect` runs included. Agents get paths and diff
  commands; long command output goes to a file under `.workflow/runs/` and is read
  selectively.
- **R5** The orchestrator never reads code, diffs, logs or agent reports. Per unit it keeps the
  command, one summary line (result, session id, cost, peak context) and the status.
- **R6** A unit that needs the user (an open decision, `blocked`, HW test result, any failed
  run, including a reached usage limit of the plan) stops the orchestrator. It shows what is
  needed and `claude --resume <session-id>`.
- **R7** A unit handed over by the guard is continued in a new session automatically, at most
  `Continuations after a handover` times (default 2); then the orchestrator stops and reports
  the unit as too large.
- **R8** Peak context (tokens and % of the window) per session is recorded in the state file,
  cost per orchestrated unit in the orchestrator log. A unit that hit the guard or compaction
  is marked, so the next concept can cut its WPs smaller.

## Orchestrator `feature-run`

0. Read `.workflow/project.md`; in `concept.md` search the status (must be `approved`), the WPs
   and their dependencies; take `python3` or `python`, whichever reports 3.10+. If the plugin
   root does not lie under `.claude/plugins/`, the session was started with `--plugin-dir`:
   pass it on to every unit.
1. Pick the next unit from the status rows of `progress.md`: a `blocked` WP stops the run; the
   WP `in progress` (waiting for the user → stop; handed over more often than allowed → stop
   "too large"; else continue it); else the first `open` WP whose dependencies are `done`;
   else `finish` once all WPs are `done`; a finished `finish` → final report.
2. Start it with the shell tool in the background (`run_in_background`, the longest timeout,
   2 h in Claude Code 2.1) and end the turn; the completion notification starts the next one,
   also in a headless orchestrator, which stays open while the task runs:

   ```
   <python> "${CLAUDE_PLUGIN_ROOT}/scripts/run_unit.py" --prompt "/dev-workflow:feature-implement <f> <unit>"
     --log ".workflow/runs/<f>/<unit>-<k>.jsonl" --permission-mode <mode>
     [--budget <usd>] [--plugin-dir <root>]; date
   ```

   `<k>` counts the runs of this unit; `--budget` only if `project.md` sets one.
3. Read the output file: the summary line
   `result=<subtype> exit=<n> session=<id> cost=<usd> peak=<tokens> window=<tokens> agents=<n>`
   and the time stamp. Then read the status row and, unless `done`, the unit's handoff:
   `result=success` only means the session ended normally.
4. Append `- <time> <unit> run <k>: <summary line> → <state>` to the orchestrator log in
   `progress.md`; the next unit commits it, the last one stays uncommitted.
5. `done` → next unit, after confirmation if `project.md` says "After each work package:
   confirmation", or if `automatic` and the quality gate names a risk for following WPs (a
   headless orchestrator ends with the question; running it again confirms). Handed over →
   same unit again (R7). Anything else, a failed run or a missing summary line → stop (R6).

The orchestrator reads state by search only (status rows, the log heading, a handoff of 14
lines). It is protected by the same guard; its state is `progress.md`, so running
`feature-run` again continues where it stopped.

`run_unit.py` refuses `bypassPermissions`, closes stdin (an open stdin delays `claude -p` by
3 s), exits with the exit code of `claude` (127 if it cannot start) and prints `-` for values
the log does not contain. Peak = max over main-session assistant messages (no
`parent_tool_use_id`) of `input_tokens + cache_read_input_tokens + cache_creation_input_tokens`;
the result's `usage` is a sum over turns and useless for this. `window` is the
`contextWindow` of the main model in the result's `modelUsage`; `agents` counts `Agent`/`Task`
calls of the main session.

## Context guard

- `hooks/hooks.json` registers `PostToolUse` (all tools, `async`) and `PreCompact` (`auto`,
  synchronous: its stdout is the compaction instruction), timeout 10 s, both running
  `${CLAUDE_PLUGIN_ROOT}/scripts/context_guard.py`.
- One command line works in sh and in PowerShell: sh runs up to `exit 0`, PowerShell reads
  that part as `echo` with a `<# … #>` comment and runs its own branch. Both check
  `${CLAUDE_PROJECT_DIR}/.workflow/project.md` first and start Python only if it exists, then
  `python3`, and `python` only if `python3` failed (missing, or the Windows Store stub: exit
  9009, its hint on stderr is dropped); always `exit 0`.
- Because the hook is async, Claude Code does not wait for it; its `additionalContext` reaches
  the model with a later request (`async_hook_response`), one tool call later than a
  synchronous hook would.
- Project dir from `CLAUDE_PROJECT_DIR`, else the input's `cwd`. Threshold and window from the
  section "Sessions" of `project.md`.
- Fill level = `input_tokens + cache_read_input_tokens + cache_creation_input_tokens` of the
  last main-session assistant entry in `transcript_path`, divided by the window. The
  transcript is read backwards in 256 KiB blocks (transcripts reach 20–60 MB); entries with
  `isSidechain` and with zero usage (synthetic API-error entries) are skipped. Calls with
  `agent_id` come from a subagent, whose context is separate and which would receive the
  line: ignored.
- At or above the threshold: `hookSpecificOutput.additionalContext` with
  "Context <n> % (threshold <t> %): finish the current step, write the handoff, end the
  session." It repeats on every tool call above the threshold.
- The hook writes the session's peak (it only rises) to
  `.workflow/runs/context-<session-id>.txt` as `peak=<tokens> window=<tokens> percent=<n>`;
  the skill reads it through `${CLAUDE_SESSION_ID}` when writing the handoff (R8).
  `PostToolUse` sees the request that issued the tool call, not the one that reads its result,
  so the file misses the session's last request and is a lower bound; orchestrated units take
  the peak from `run_unit.py`.
- `PreCompact` (`auto`): does not block (blocking runs the window full). It prints summary
  instructions that keep unit, step, start commit and open decisions, and appends `compacted`
  to the peak file.
- Fails open: missing runtime, unreadable transcript or unknown format → no output, exit 0.

## PR review and CI

- A project has remote CI when `project.md` lists a check that runs `remote` or `both`
  (without `project.md`: a CI definition the user confirms).
- Without remote CI, a passing `test-runner` run of build, tests and checks on the reviewed
  head commit replaces the green CI result at every depth (`light` then also gets the review
  environment); the report names what the recommendation rests on. Without either: never
  `ready to merge`.
- `bugfix` (`fixed`) and `feature-implement` (`finish`) send the user to the PR review "once
  CI has run" only when the project has remote CI.

## Configuration in `project.md`

Section "Sessions"; the guard and `feature-run` parse these field names (case-insensitive),
a missing line or a placeholder means the default:

| Field | Default |
|---|---|
| `Mode` | `orchestrated` (units name `feature-run`) or `manual`; missing → manual |
| `Permission mode (headless)` | `auto` |
| `Budget per unit (USD)` | `none`; set for API-key billing or as a brake (`--max-budget-usd`) |
| `Context threshold (%)` | `70` |
| `Context window (tokens)` | `1,000,000` (separators `,` `.` `_` `'` and spaces allowed) |
| `Continuations after a handover` | `2` |

`workflow-setup` asks for these, checks the script runtime (`python3`, then `python`; counts
only with exit 0 and Python 3.10+), adds `.workflow/runs/` to `.gitignore` and has the
`test-runner` verify build and test commands once.

## State files

- `progress.md`: columns `Session` (the WP's last session) and `Context peak` (highest `%` of
  its sessions, plus `handed over`/`compacted`); per WP a "Handoff" (status, `Resume at` one
  of `preparation`, `implement`, `tests`, `reviews`, `gate`, `finish-up`, start/end commit,
  open decisions, one Sessions entry per session, next command) and a "Result"; a "Finish"
  entry with its own handoff; an "Orchestrator log", one line per run.
- `bug.md`: status `awaiting approval` between `root cause found` and `fix approved`; a
  "Handoff" with `Resume at` named after the skill's steps and a table Unit | Session |
  Context peak | Ended.
- Review report: a "Handoff" (status, `Resume at`, review environment, selection, open
  decisions, Sessions entries `<id> (review | fix)`, next command); created once the depth is
  settled, each agent's results written in as they return. A finished report is renamed
  `<PR id>-<head short>.md` before a re-review.
- A handed-over or waiting WP keeps status `in progress`; waiting for the user shows as
  `Open decisions` other than `none`, handed over as a last Sessions entry ending with
  `handed over`. After each step the result is written and `Resume at` moves on, so a session
  that dies can be continued too.

## Measured

Claude Code 2.1.341, Windows 11, model `claude-opus-5-5` (window 1,000,000), sandbox
repository from `tests/sandbox/make_sandbox.py`, plugin from `--plugin-dir`:

| Value | Measured |
|---|---|
| First request of a fresh session | 52,465 tokens |
| Peak of one unit | setup 58–60k, concept ~69k, WP 65–116k, finish 75–77k, bug analysis 65–69k, bug fix ~78k, review 79–83k, review fix 67–71k |
| Before: one session running 2 small WPs | 100,923 tokens |
| Orchestrator context per unit | +2.2–3.4k tokens |
| Guard hook wait per tool call outside a workflow project (`--debug hooks`, Haiku) | synchronous 0.98 s (PowerShell 5.1) / 0.88 s (Git Bash); `async` medians 26–50 ms in both shells, 8–15 ms without the plugin |
| Guard at 6 % of 1M | handover after one more tool call (async), handoff written, session ended |

## Assumptions checked against the code and the docs

| Assumption | Source | Result |
|---|---|---|
| `claude -p "/dev-workflow:<skill> …"` runs a plugin skill headless, including its agents | sandbox runs of all five processes | confirmed |
| Headless sessions are kept and can be continued with their context | `claude -p --resume <id>`; docs `sessions.md` | confirmed |
| The JSON result carries `session_id`, `total_cost_usd`, `modelUsage.<model>.contextWindow` | result of a `feature-implement` run: window 1,000,000 for `claude-opus-5-5` | confirmed |
| The result's `usage` gives the peak context | same log: `cache_read_input_tokens` 1,548,466 summed over turns, peak was 100,923 | wrong → peak from per-message usage in the `stream-json` log (orchestrated) or the transcript (guard) |
| Transcript entries carry per-message `usage` | `~/.claude/projects/<project>/<id>.jsonl` | works; format is internal and may change ("can break on any release", `sessions.md`) → guard fails open |
| A fresh session starts small | first request 52,465 tokens (tools, MCP servers, skills, CLAUDE.md) | wrong → threshold relative to the window; 5 % of 1M, 26 % of 200k |
| A hook gets the context fill directly | docs `hooks.md`: no such input field | wrong → computed from `transcript_path` |
| The hook input tells subagent calls apart | spike: `agent_id`/`agent_type` only on a subagent's calls; `transcript_path` always the main transcript (`isSidechain: false`; subagents write `<session>/subagents/agent-<id>.jsonl`) | confirmed → calls with `agent_id` ignored |
| `PostToolUse` can add context without blocking | `hookSpecificOutput.additionalContext`; the model quoted the injected line, also from an async hook (`async_hook_response`, one tool call later) | confirmed |
| Hook commands run in one known shell | spike: headless sessions on Windows ran shell-form hooks in Windows PowerShell 5.1 ("Git Bash not found") although Git for Windows is installed per user; `CLAUDE_CODE_GIT_BASH_PATH` switches to Git Bash; `${CLAUDE_PLUGIN_ROOT}` is substituted before the shell sees it | wrong → one command valid in sh and PowerShell |
| A synchronous hook stays cheap | Windows PowerShell 5.1 starts in 0.4–0.5 s, Git Bash in 0.07–0.25 s; synchronous guard 0.98 / 0.88 s per tool call | wrong → `async` and a file check before any Python start |
| `PreCompact` can observe and block auto compaction | `hooks.md`: matcher `auto`, exit 2 / `decision: block`; stdout with exit 0 becomes compaction instructions | documented; we observe and instruct only |
| Plugin skills get `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_SESSION_ID}` substituted | `skills.md`; also in headless sessions (ids equal `run_unit.py`'s `session=`); not exported to Bash commands | confirmed → paths written into the skill text |
| Hooks run in headless sessions | `headless.md`: not with `--bare`; spike with `claude -p` | confirmed → never `--bare` |
| A headless session can wait for a background unit | spike: it stays open while a background task runs; the notification starts a new turn (a second `result` event, the last one cumulative); the notification carries output file and exit code, not the output | confirmed → orchestrator reads the output file |
| A background command can run as long as a unit | tool description: stopped at its `timeout`, default 600,000 ms, max 7,200,000 ms | 2 h → a longer unit ends without a summary line → stop |
| Child `claude -p` sessions inherit `--plugin-dir` and `--settings` | WP5 runs | wrong → `feature-run` passes `--plugin-dir`; an installed copy is disabled in the project settings |
| A plugin installed from a directory marketplace is a frozen copy | `init` event of fresh sessions: plugin `path` is the marketplace folder, version from its working tree, while `installed_plugins.json` named a cache copy of 0.1.1; `claude plugin update` writes a new cache copy and record, sessions still load the folder | wrong → the clone's checked-out working tree is the live plugin (README) |
| CLI result subtypes as in the Agent SDK (`error_max_budget_usd`, `error_max_turns`) | `claude -p … --max-budget-usd 0.01`: exit 1, `subtype: error_max_budget_usd` | confirmed for the budget; every non-`success` result or non-zero exit is a failure |
| With a subscription login, `total_cost_usd` is billed money | init `apiKeySource: none`, `modelUsage.*.costBasis: list` | wrong → list-price estimate; the limit is the plan's usage limit. The budget flag still stops a unit at the estimate |
| Headless sessions on Windows have the same tools as interactive ones | sandbox runs | wrong → `PowerShell` and `TaskStop`, no `Bash`, no `Monitor`; agents list both shells, orchestrator commands work in both |
| The main session sometimes runs tests itself | sandbox runs (WP-2, bugfix, `workflow-setup`) | confirmed → R4 as a hard rule, also for setup and reproductions |

## Changes per file

| File | Change |
|---|---|
| `skills/feature-run/SKILL.md` | new: orchestrator |
| `skills/feature-implement/SKILL.md` | one WP or `finish` per session; resume an `in progress` WP at its step; handoff; reaction to the guard; R4 as a hard rule; `all` points to `feature-run`; "once CI has run" only with remote CI |
| `skills/feature-concept/SKILL.md` | WP size from measured peaks of earlier features; ends with the next command |
| `skills/bugfix/SKILL.md` | units U6 and U7 cut at the approval; approval in the invocation; reproductions through the `test-runner`; "once CI has run" only with remote CI |
| `skills/pr-review/SKILL.md` | report as the unit's state with handoff; units review and fix cut at the selection; local `test-runner` run in place of CI without remote CI |
| `skills/workflow-setup/SKILL.md`, `templates/project.md` | section "Sessions"; `.workflow/runs/` in `.gitignore`; runtime check; commands verified through the `test-runner` |
| `templates/progress.md`, `templates/bug.md`, `templates/review.md` | handoff blocks; columns `Session` and `Context peak`; orchestrator log (cost per run) |
| `hooks/hooks.json`, `scripts/context_guard.py`, `scripts/run_unit.py` | new: context guard, run summary for the orchestrator |
| `tests/` | new: unittest tests of both scripts and the hook commands in sh and PowerShell; sandbox generator |
| `README.md` | units and sessions, `feature-run`, guard, runtime requirement, testing a branch |
| `.claude-plugin/plugin.json` | version 0.2.0 |

## Decisions

- **E1** Sessions are started headless by the orchestrator (`claude -p`), with manual mode as
  the fallback.
- **E2** Near the limit the session hands over (guard), not only measures.
- **E3** Default threshold 70 % of the context window, per project in `project.md`.
- **E4** The bugfix is split into analysis (U6) and fix (U7) at the approval.
- **E5** Hook and helper scripts are Python 3.10+, standard library only; they fail open,
  `workflow-setup` checks the runtime.
- **E6** The context window size comes from `project.md`, preset 1,000,000 tokens (measured for
  `claude-opus-5-5`); projects on a 200k model lower it, or the guard fires too late.
- **E7** Headless units run with permission mode `auto`, never `bypassPermissions`.
- **E8** No budget per unit by default. With a subscription nothing is billed per token, but
  `--max-budget-usd` still stops a unit at its estimated list price; it is set only for API-key
  billing or as a brake against a runaway unit.
- **E9** A unit is continued at most twice after a handover, then the orchestrator stops.
  Handovers are counted from the handoff's Sessions entries, so the limit holds across
  `feature-run` invocations.
- **E10** `feature-implement … all` is removed; the skill points to `feature-run`.
- **E11** One script `scripts/run_unit.py` starts a headless unit, writes its `stream-json` log
  and prints one summary line; the orchestrator and the acceptance runs both use it.
- **E12** Peak context of orchestrated units comes from the per-message `usage` in the
  `stream-json` log; the guard hook writes it for interactive sessions.
- **E13** The section "Sessions" uses the field names of the configuration table; the guard
  and the orchestrator parse them.
- **E14** A handed-over WP keeps status `in progress`; its handoff names the step to resume at.
- **E15** Run logs, peak files and long command output live in `.workflow/runs/` (gitignored).
- **E16** Tests for the scripts in `tests/` at the repository root, `unittest`; skills are
  checked by headless runs in a sandbox repository.
- **E17** Hook commands use the shell form, one line for sh and PowerShell, with `python3`,
  then `python`; the guard ignores calls with `agent_id`.
- **E18** `PostToolUse` runs `async`; outside a workflow project no Python starts.
- **E19** The orchestrator waits for a unit through a background command and its completion
  notification, never by polling; it reads state by search only.
- **E20** `pr-review` entries A and C (own PR, requested changes) are cut at the selection of
  the findings, like the bugfix at the approval.
- **E21** Without remote CI, a local `test-runner` run on the reviewed head commit stands in
  for the green CI result.

Later:

- Independent WPs in parallel, each in its own worktree.
- Desktop-app side sessions or subagents as an alternative backend for `feature-run`.
- Orchestrating PR review and bugfix.

## Rejected: one long session with compaction

The former `all` mode, relying on automatic compaction or `/compact`. The summary drops
details the gates rely on (start commit, review findings, open decisions), and its timing is
not under control. Instead units start fresh, which costs the baseline of about 52k tokens and
a re-read of `project.md` and the concept per unit.

## Rejected: work package inside a subagent

The orchestrator could run each WP in a subagent; subagents may start their own subagents up
to three levels deep (`sub-agents.md`), so the review agents would still work. But a subagent
cannot ask the user, cannot be opened and continued by the user with `claude --resume`, and
ends with the orchestrator session; it is not a session of its own. Kept as a possible later
backend.

## Rejected: desktop-app side sessions as the only backend

Visible and steerable in the app, but not available in the terminal or on CI. Kept as a later
backend.

## Rejected: status line as the context signal

The status line gets `context_window.used_percentage` as a documented field, but it does not
run in headless sessions and is a user setting a plugin should not take over. The guard reads
the transcript instead and fails open.

## Rejected: external Agent SDK script

A Python or TypeScript program driving the sessions would add an SDK dependency and API key
handling and duplicate what `claude -p` already does.

## Rejected: other hook forms

- Exec form (`command` + `args`, no shell): one interpreter name only, and a missing runtime
  shows as a hook error in every session.
- The hook field `shell`: one value for all platforms; `bash` fails on Windows without Git
  Bash, `powershell` on macOS and Linux without pwsh.
- A synchronous `PostToolUse` command: PowerShell 5.1 alone takes 0.4–0.5 s to start, so no
  shell-form command stays under 0.2 s per tool call.

## Rejected: waiting for a unit in a foreground loop

A shell call is capped at 10 minutes and would have to poll; headless Windows sessions have no
`Monitor`. The background command with its completion notification needs neither.
