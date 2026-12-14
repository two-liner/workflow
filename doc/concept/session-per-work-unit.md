# One session per work unit: concept

Status: agreed. Every unit of the dev-workflow (concept, each work package, finish, PR review,
bugfix analysis, bugfix fix) runs in its own fresh session, and no session runs its context
window full: a guard hands over at a threshold, an orchestrator chains the units.

## Goal and scope

- Each work unit starts in a fresh session and can be started from the files alone.
- A session never reaches automatic compaction in normal operation: at a configurable fill
  level (default 70 % of the context window) it finishes its current step, writes a handoff
  and ends; a new session continues.
- `/dev-workflow:feature-run <feature>` runs all open work packages and the finish unit one
  after another, each in its own headless session, and holds nothing but their status.
- Without the orchestrator, every skill ends its unit by naming the command for the next unit
  (manual mode).
- Peak context and cost per unit are recorded, so work packages that were cut too large show up.
- Unchanged: the processes, gates and definitions of done; state lives in files
  (`concept.md`, `progress.md`, `bug.md`, review reports); decisions stay with the user.

Not in scope: running work packages in parallel, orchestrating PR review and bugfix (they use
manual mode), desktop-app side sessions as a backend.

## Idea

- **Work units are session boundaries.** A skill does exactly one unit and stops. The cuts lie
  where the user approves something or a gate decides anyway.
- **Handoff instead of chat history.** Every unit ends with a handoff block in its state file:
  status, step reached, start/end commit, open decisions, next command.
- **Orchestrator over `claude -p`.** `feature-run` starts each unit as
  `claude -p "/dev-workflow:feature-implement <feature> WP-n"` in the background, waits for it
  to end and reads one summary line plus the WP's status row. A unit that needs the user stops;
  the user continues exactly that session with `claude --resume <session-id>`.
- **Context guard as a plugin hook.** A `PostToolUse` hook reads the main session's context
  fill from the transcript and, above the threshold, injects a short instruction to wrap up.
  A `PreCompact` hook is the backstop if the guard did not fire.
- **Long output stays out of the main session.** Build, tests and checks only through the
  `test-runner`; agents get paths and diff commands, not file contents.

## Work units

| Unit | Started with | Ends when | State file | Runs |
|---|---|---|---|---|
| U1 setup | `/dev-workflow:workflow-setup` | `project.md` written | `.workflow/project.md` | interactive |
| U2 concept | `/dev-workflow:feature-concept <f>` | concept approved, `progress.md` created | `concept.md` | interactive |
| U3 work package | `/dev-workflow:feature-implement <f> WP-n` | WP `done`, `blocked`, `awaiting decision` or handed over | `progress.md` | headless or interactive |
| U4 finish | `/dev-workflow:feature-implement <f> finish` | traceability and `pr-description.md` written | `progress.md` | headless or interactive |
| U5 PR review | `/dev-workflow:pr-review <PR>` | report written | `.workflow/reviews/<PR>.md` | interactive |
| U6 bugfix analysis | `/dev-workflow:bugfix <id>` | root cause and fix plan await approval | `bug.md` | interactive |
| U7 bugfix fix | `/dev-workflow:bugfix <id>` (plan approved) | fixed, gates passed, PR text written | `bug.md` | interactive |

`bugfix` decides U6 or U7 from the state of `bug.md`. A unit that was handed over by the guard
is continued by the same command; the skill resumes at the step in the handoff.

## Contract

- **R1** A session runs exactly one unit. No skill starts the next unit in the same session.
- **R2** Every unit ends with a handoff in its state file: status, step reached, start and end
  commit, open decisions, peak context, next command. A fresh session can continue from it
  without the chat.
- **R3** When the guard fires, the session finishes the current step (it does not start a new
  one), writes the handoff with status `in progress` and the step to resume at, commits what
  the Git rules allow, and ends. Handing over is not a failure.
- **R4** Build, test and check output never enters the main session: it goes through the
  `test-runner`. Agents get paths and diff commands; long command output goes to a file and is
  read selectively.
- **R5** The orchestrator never reads code, diffs or agent reports. Per unit it keeps the
  command, one summary line (result, session id, cost, peak context) and the status row.
- **R6** A unit that needs the user (`awaiting decision`, `blocked`, HW test result, any failed
  run, including a reached usage limit of the plan) stops the orchestrator. It shows what is
  needed and `claude --resume <session-id>`.
- **R7** A unit handed over by the guard is continued in a new session automatically, at most
  twice per unit; then the orchestrator stops and reports the unit as too large.
- **R8** Peak context (tokens and % of the window) and cost per unit are recorded in the state
  file. A unit that hit the guard or compaction is marked, so the concept can cut it smaller.

## Orchestrator `feature-run`

1. Read `.workflow/project.md` and the status table of `progress.md`; the concept must be
   `approved`.
2. Pick the next unit: the WP `in progress`, else the first `open` WP whose dependencies are
   `done`, else U4 finish once all WPs are `done`.
3. Start it in the background and wait for the completion notification (no polling):

   ```
   claude -p "/dev-workflow:feature-implement <f> WP-n" --permission-mode <mode>
     [--max-budget-usd <budget>] --output-format json > .workflow/runs/<f>/<unit>-<k>.json
   ```

   `--max-budget-usd` only if `project.md` sets a budget.

4. Read the summary (result subtype, exit code, session id, cost) and the WP's row in
   `progress.md`; append one line to the orchestrator log in `progress.md`.
5. `done` → next unit, after confirmation in the orchestrator session if `project.md` says
   "After each work package: confirmation". Handed over → same unit again (R7). Anything else
   → stop (R6).

The orchestrator session is protected by the same guard; its state is `progress.md`, so
running `feature-run` again continues where it stopped.

## Context guard

- `hooks/hooks.json` registers a `PostToolUse` hook (all tools) and a `PreCompact` hook
  (`auto`), both running a script in `${CLAUDE_PLUGIN_ROOT}/scripts/`.
- Active only when the project has `.workflow/project.md`; otherwise the hook exits silently.
- Fill level = `input_tokens + cache_read_input_tokens + cache_creation_input_tokens` of the
  last main-session assistant entry in `transcript_path`, divided by the configured window
  size. Subagent calls are ignored: their context is separate.
- At or above the threshold: `hookSpecificOutput.additionalContext` with one line, e.g.
  "Context 72 % (threshold 70 %): finish the current step, write the handoff, end the session."
  It repeats on every tool call above the threshold.
- The hook writes the session's peak to `.workflow/runs/context-<session-id>.txt`; the skill
  reads it through `${CLAUDE_SESSION_ID}` when writing the handoff (R8).
- `PreCompact` (`auto`): does not block (blocking runs the window full). It prints summary
  instructions that keep unit, step, start commit and open decisions, and marks the unit as
  compacted in `.workflow/runs/`.
- Fails open: missing runtime, unreadable transcript or unknown format → no output, exit 0.

## Configuration in `project.md`

New section "Sessions":

| Field | Default |
|---|---|
| Mode | `orchestrated` (`feature-run` available) or `manual` |
| Permission mode for headless units | `auto` |
| Budget per unit | none; set for API-key billing or as a brake (`--max-budget-usd`) |
| Context threshold | 70 % |
| Context window | 1,000,000 tokens |
| Continuations after a handover | 2 |

`workflow-setup` asks for these and adds `.workflow/runs/` to `.gitignore`.

## Assumptions checked against the code and the docs

| Assumption | Source | Result |
|---|---|---|
| `claude -p "/dev-workflow:<skill> …"` runs a plugin skill headless, including its agents | sandbox runs of all five processes, 2026-12-14 | confirmed |
| Headless sessions are kept and can be continued with their context | `claude -p --resume 9b16efcc…` answered from the earlier session; docs `sessions.md` | confirmed |
| The JSON result carries `session_id`, `total_cost_usd`, `modelUsage.<model>.contextWindow` | log of the `feature-implement` run: window 1,000,000 for `claude-opus-5-5` | confirmed |
| The result's `usage` gives the peak context | same log: `cache_read_input_tokens` 1,548,466 summed over turns, peak was 100,923 | wrong → peak comes from per-message usage (guard hook) |
| Transcript entries carry per-message `usage` | `~/.claude/projects/<project>/<id>.jsonl` | works today; format is internal and may change ("can break on any release", `sessions.md`) → guard fails open |
| A fresh session starts small | sandbox transcript: first request 52,465 tokens (tools, MCP servers, skills, CLAUDE.md) | wrong → threshold relative to the window; 5 % of 1M, 26 % of 200k |
| A hook gets the context fill directly | docs `hooks.md`: no such input field | wrong → computed from `transcript_path` |
| `PostToolUse` can add context without blocking | `hooks.md`: `hookSpecificOutput.additionalContext`; WP2 spike: the model quoted the injected line | confirmed; a subagent's tool call injects into the subagent → guard ignores calls with `agent_id` |
| `PreCompact` can observe and block auto compaction | `hooks.md`: matcher `auto`, exit 2 / `decision: block` | documented; we observe only |
| Plugin skills get `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_SESSION_ID}` substituted | `skills.md`; not exported to Bash commands (`plugins/manifest-reference`) | documented → write paths into the skill text |
| Hooks run in headless sessions | `headless.md`: not with `--bare`; WP2 spike with `claude -p` | confirmed → never use `--bare` |
| CLI result subtypes as in the Agent SDK (`error_max_budget_usd`, `error_max_turns`) | `claude -p … --max-budget-usd 0.01`: exit 1, `subtype: error_max_budget_usd`, `terminal_reason: budget_exhausted` | confirmed for the budget; orchestrator treats every non-`success` result or non-zero exit as failure |
| With a subscription login, `total_cost_usd` is billed money | init `apiKeySource: none`, `modelUsage.*.costBasis: list` | wrong → it is a list-price estimate; the limit is the plan's usage limit. The budget flag still stops the run at the estimate |
| Headless sessions on Windows only have the `PowerShell` tool | sandbox runs; fixed for agents in 0.1.1 | confirmed → orchestrator commands must work in PowerShell and Bash |
| `feature-implement … all` loops through WPs in one session | `skills/feature-implement/SKILL.md:82` | confirmed → replaced by `feature-run` |
| The main session sometimes runs tests itself | sandbox runs (WP-2, bugfix) | confirmed → R4 as a hard rule |
| The design already expects an orchestrator | `README.md:45` | confirmed |

## Changes per file

| File | Change |
|---|---|
| `skills/feature-run/SKILL.md` | new: orchestrator |
| `skills/feature-implement/SKILL.md` | one WP or `finish` per session; resume an `in progress` WP at its step; handoff; reaction to the guard; R4 as a hard rule; `all` points to `feature-run` |
| `skills/feature-concept/SKILL.md` | WP size guided by measured peaks; ends with the next command |
| `skills/bugfix/SKILL.md` | split into U6 and U7 at the approval |
| `skills/pr-review/SKILL.md` | handoff and guard reaction for long reviews |
| `skills/workflow-setup/SKILL.md`, `templates/project.md` | section "Sessions"; `.workflow/runs/` in `.gitignore`; check the script runtime |
| `templates/progress.md`, `templates/bug.md` | handoff block; columns session, peak context, cost; orchestrator log |
| `hooks/hooks.json`, `scripts/` | new: context guard (`PostToolUse`, `PreCompact`), run summary for the orchestrator |
| `README.md` | units, `feature-run`, guard, runtime requirement |
| `.claude-plugin/plugin.json` | version 0.2.0 |

## Decisions

Decided:

- **E1** Sessions are started headless by the orchestrator (`claude -p`), with manual mode as
  the fallback.
- **E2** Near the limit the session hands over (guard), not only measures.
- **E3** Default threshold 70 % of the context window, per project in `project.md`.
- **E4** The bugfix is split into analysis (U6) and fix (U7) at the approval.
- **E5** Hook and helper scripts are Python 3; they fail open, `workflow-setup` checks the
  runtime.
- **E6** The context window size comes from `project.md`, preset 1,000,000 tokens (measured for
  `claude-opus-5-5`); projects on a 200k model lower it, or the guard fires too late.
- **E7** Headless units run with permission mode `auto`, never `bypassPermissions`.
- **E8** No budget per unit by default. With a subscription nothing is billed per token, but
  `--max-budget-usd` still stops a unit at its estimated list price; it is set only for API-key
  billing or as a brake against a runaway unit.
- **E9** A unit is continued at most twice after a handover, then the orchestrator stops.
- **E10** `feature-implement … all` is removed; the skill points to `feature-run`.

Later:

- Independent WPs in parallel, each in its own worktree.
- Desktop-app side sessions or subagents as an alternative backend for `feature-run`.
- Orchestrating PR review and bugfix.

## Rejected: one long session with compaction

The current `all` mode, relying on automatic compaction or `/compact`. The summary drops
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
