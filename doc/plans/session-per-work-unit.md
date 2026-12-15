# One session per work unit: implementation plan

Basis: [concept](../concept/session-per-work-unit.md). Removed before the merge.

## 0. Continue in a new session

1. Read this plan, then the concept sections "Work units", "Contract" and the section the next
   package touches ("Orchestrator", "Context guard", "Configuration").
2. Branch `feature/session-per-work-unit` from `master`. Baseline:
   `python -m unittest discover -s tests -t .` (no tests before WP1) and
   `claude plugin validate plugins/dev-workflow` passes.
3. Settle the open decisions due before the next package, then do that package.

Rules for every package:

- Claude does not commit or push; it proposes the commit message (skill `commit-message`), the
  user commits. One package can be several commits.
- Repository files in English. Python 3.10+, standard library only. Comments per skill
  `code-comments`.
- Scripts that run as hooks fail open: any error → no output, exit 0.
- Acceptance runs use a sandbox repository outside this repository and load the plugin with
  `--plugin-dir plugins/dev-workflow` plus `--settings` that disable the installed copy. The
  installed record stayed at 0.1.1 until WP8, but new sessions load the marketplace folder's
  working tree, i.e. this branch (decision log 2026-12-15). They count against the plan's
  usage limits.
- A package is done when its acceptance holds, the tests are green and status and decision log
  are updated.

## 1. Starting point

- Plugin 0.1.1 (`cea02d0`): 5 skills, 6 agents; no hooks, no scripts, no tests.
- `feature-implement … all` runs all WPs in one session (`skills/feature-implement/SKILL.md:82`);
  the concept recommends a new session only in prose (`skills/feature-concept/SKILL.md:128`).
- Measured on 2026-12-14 in a sandbox (Python/unittest toy project), Claude Code 2.1.341,
  model `claude-opus-5-5` (window 1,000,000):

  | Value | Measured |
  |---|---|
  | First request of a fresh session | 52,465 tokens |
  | Peak of one session running 2 small WPs | 100,923 tokens |
  | Duration: 2 WPs / bugfix / PR review standard | 6.7 / 2.6 / 0.7 min |
  | Main session ran tests itself instead of `test-runner` | WP-2 and bugfix |

## 2. Key decisions

Concept decisions E1–E10 apply. In addition:

| ID | Decision | Reason |
|---|---|---|
| E11 | One script `plugins/dev-workflow/scripts/run_unit.py` starts a headless unit, writes its `stream-json` log and prints one summary line; the orchestrator and the acceptance harness both use it | one tested place for command line, log and summary; the orchestrator never reads the log |
| E12 | Peak context of orchestrated units comes from the per-message `usage` in the `stream-json` log; the guard hook writes it for interactive sessions | `stream-json` messages carry the API usage; the result's `usage` is a sum over turns |
| E13 | `project.md` section "Sessions" uses these lines: `Mode`, `Permission mode (headless)`, `Budget per unit (USD)`, `Context threshold (%)`, `Context window (tokens)`, `Continuations after a handover` | the guard and the orchestrator parse them; missing lines mean the defaults of E3, E6–E9 |
| E14 | A handed-over WP keeps status `in progress`; its handoff names the step to resume at (preparation, implement, tests, reviews, gate, finish-up) | the status set of `progress.md` stays as it is |
| E15 | Run logs and peak files live in `.workflow/runs/` (gitignored) | readable by skills and orchestrator, never committed |
| E16 | Tests for the scripts in `tests/` at the repository root, `unittest` | no dependency; the skills are checked by acceptance runs |

## 3. Work packages

### WP1 Run script and sandbox harness

Size M · needs: –

- Files: `plugins/dev-workflow/scripts/run_unit.py`, `tests/sandbox/make_sandbox.py`,
  `tests/test_run_unit.py`, `tests/fixtures/run_unit/`
- Change:
  - `run_unit.py --prompt <text> --log <path> [--permission-mode auto] [--budget <usd>]
    [--plugin-dir <dir>] [--settings <file>]` runs `claude -p` with `stream-json`, writes the
    log, prints one line: `result=<subtype> exit=<n> session=<id> cost=<usd> peak=<tokens>
    window=<tokens> agents=<n>`.
  - Peak = max over main-session assistant messages of `input_tokens +
    cache_read_input_tokens + cache_creation_input_tokens`; messages with
    `parent_tool_use_id` are subagent messages and are skipped.
  - `make_sandbox.py <dir>` creates the toy repository of 2026-12-14 (sensorlib, unittest,
    README/CHANGELOG, planted integer-division bug), committed with `GIT_AUTHOR_*` variables.
- Tests:

  | Test | checks |
  |---|---|
  | `test_summary_success` | fixture log → `result=success`, session id, cost, agent count |
  | `test_peak_skips_subagents` | a larger subagent message does not raise the peak |
  | `test_peak_sums_three_fields` | peak includes cache read and cache creation tokens |
  | `test_budget_error` | fixture with `error_max_budget_usd` → that subtype, non-zero exit kept |
  | `test_unparsable_log` | truncated log → `result=unknown`, no exception |

- Fault check: peak taken from the result `usage`; subagent messages counted; one of the three
  token fields dropped; exception on a truncated line.
- **Acceptance:** in a fresh sandbox, `run_unit.py --prompt "/dev-workflow:workflow-setup …"`
  prints a summary with `result=success` and a peak between 40k and 200k tokens.
- Commit message (proposal): `Add a script that runs one workflow unit headless`

### WP2 Context guard hook

Size M · needs: WP1

- Files: `plugins/dev-workflow/hooks/hooks.json`, `plugins/dev-workflow/scripts/context_guard.py`,
  `tests/test_context_guard.py`, `tests/fixtures/context_guard/`
- Change:
  - Spike first (settles P1, P2): log one `PostToolUse` input for a main-session and a
    subagent tool call in a headless sandbox session on Windows; check which shell runs the
    hook command.
  - `context_guard.py post-tool-use`: inactive without `.workflow/project.md` in the project
    dir; reads threshold and window from "Sessions" (E13, defaults E3/E6); fill from the last
    main-session assistant entry of `transcript_path`; writes the peak to
    `.workflow/runs/context-<session-id>.txt`; at or above the threshold prints
    `hookSpecificOutput.additionalContext` with the one-line instruction of the concept.
  - `context_guard.py pre-compact`: for trigger `auto` prints summary instructions (unit, step,
    start commit, open decisions) and appends `compacted` to the peak file; never blocks.
- Tests:

  | Test | checks |
  |---|---|
  | `test_below_threshold_silent` | 69 % → no output, peak file written |
  | `test_at_threshold_warns` | exactly 70 % → additionalContext |
  | `test_project_threshold_used` | `Context threshold (%): 50` in project.md overrides 70 |
  | `test_inactive_without_project_md` | no `.workflow/project.md` → no output, no file |
  | `test_subagent_entry_ignored` | last entry from a subagent → fill of the last main entry |
  | `test_fail_open` | missing transcript, broken JSON line → exit 0, no output |
  | `test_pre_compact_marks` | trigger `auto` → summary text, peak file ends with `compacted` |

- Fault check: `>` instead of `>=`; window default used although project.md sets one; hook
  active outside workflow projects; exception escapes on a broken line.
- **Acceptance:** sandbox session with `Context threshold (%): 6` – the model receives the
  guard line after its first tool calls above 60k tokens and says it is wrapping up; with 70 %
  the same session gets no guard line.
- Commit message (proposal): `Warn sessions before their context window runs full`

### WP3 Session settings and handoff in the templates

Size S · needs: WP2

- Files: `skills/workflow-setup/SKILL.md`, `skills/workflow-setup/templates/project.md`,
  `skills/feature-implement/templates/progress.md`, `skills/bugfix/templates/bug.md`
- Change:
  - `project.md` template: section "Sessions" with the lines of E13 and their defaults.
  - `workflow-setup`: asks for mode, permission mode, budget, threshold and window; checks
    that `python3` or `python` runs; adds `.workflow/runs/` to `.gitignore`.
  - `progress.md`: columns `Session` and `Context peak`; per WP a "Handoff" block (status,
    resume at step, start/end commit, open decisions, next command); an "Orchestrator log"
    section.
  - `bug.md`: status `awaiting approval`; "Handoff" block; session and peak per unit.
- Tests: `claude plugin validate plugins/dev-workflow`.
- Fault check: a field name differing from E13 (the guard tests in WP2 use the same names).
- **Acceptance:** `workflow-setup` headless in a fresh sandbox writes a "Sessions" section
  that `context_guard.py` reads (threshold set to 50 → guard uses 50).
- Commit message (proposal): `Add session settings and handoff blocks to the templates`

### WP4 `feature-implement` as one unit per session

Size L · needs: WP3

- Files: `skills/feature-implement/SKILL.md`
- Change:
  - Arguments `<feature> [WP-x | finish]`; `all` answers with a pointer to `feature-run` (E10).
  - Step 0 picks the WP `in progress` first and resumes at the step in its handoff.
  - One WP per session (R1); step 6 becomes the unit `finish`.
  - R3: reaction to the guard line; R4: build, tests and checks only through `test-runner`,
    stated as a hard rule; long output to files.
  - End of unit: handoff block, peak from `.workflow/runs/context-${CLAUDE_SESSION_ID}.txt`,
    next command (`feature-implement <f>` or `feature-run <f>`).
- Tests: acceptance runs only (skill text).
- Fault check: a run that starts WP-2 in the same session; a handed-over WP restarted from
  step 0 instead of its step.
- **Acceptance:** sandbox feature with two WPs: `WP-1`, `WP-2` and `finish` each run as one
  `run_unit.py` call and stop after their unit; every handoff is filled; no session runs a test
  command itself. With `Context threshold (%): 6` (60k of 1M, just above the fresh-session
  baseline), WP-1 hands over and a second session continues it from the handoff to `done`.
- Commit message (proposal): `Run each work package in a session of its own`

### WP5 Orchestrator `feature-run`

Size M · needs: WP4

- Files: `skills/feature-run/SKILL.md`
- Change: the loop of the concept (section "Orchestrator"): pick unit, start
  `run_unit.py` in the background and wait for the notification, append the summary line to
  the orchestrator log, decide continue / continue same unit (E9) / stop (R6) with
  `claude --resume <session-id>`; confirmation between WPs if `project.md` asks for it.
- Tests: acceptance runs only.
- Fault check: orchestrator reads a log or diff; a third continuation after two handovers;
  `bypassPermissions` anywhere.
- **Acceptance:** `feature-run` on a sandbox feature with three WPs ends with all WPs `done`
  and `pr-description.md` written; the orchestrator session's peak grows by less than 5k
  tokens per unit; a WP forced to `blocked` stops the run with the resume command.
- Commit message (proposal): `Add feature-run to chain work units in fresh sessions`

### WP6 Concept, bugfix and PR review as units

Size M · needs: WP4

- Files: `skills/feature-concept/SKILL.md`, `skills/bugfix/SKILL.md`, `skills/pr-review/SKILL.md`
- Change:
  - `feature-concept`: WP size guided by measured peaks of earlier features; ends with the
    next command.
  - `bugfix`: U6 ends after the fix plan (status `awaiting approval`, approval recorded if
    given in the session); U7 starts from an approved `bug.md` in a new session.
  - `pr-review`: handoff and guard reaction for long reviews.
- Tests: acceptance runs only.
- Fault check: `bugfix` continues into the fix in the analysis session.
- **Acceptance:** the sandbox bug runs as two sessions (analysis, fix) with a filled handoff in
  between; `pr-review` on the sandbox feature writes its report as before.
- Commit message (proposal): `Split concept, bugfix and review into session units`

### WP7 Guard hook cost and the remaining gaps before the release

Size M · needs: WP6

- Files: `plugins/dev-workflow/hooks/hooks.json`, `plugins/dev-workflow/scripts/context_guard.py`,
  `tests/test_context_guard.py`, `skills/pr-review/SKILL.md`, `skills/bugfix/SKILL.md`
- Change:
  - P4 first: settle how the hook ends outside a workflow project without starting Python, with
    at most one interpreter start inside one, in Windows PowerShell 5.1 and in sh; the
    Microsoft Store stub for `python3` stays silent.
  - `pr-review` entry A: the review session ends once the user has selected the findings to
    fix (handoff in the report); fixing them runs in a new session, like U7 of the bugfix (R1).
  - Projects without remote CI (`project.md` lists no remote check): `pr-review` states what
    replaces the green CI result (a passing `test-runner` run of build, tests and checks on the
    reviewed head commit) and says so in the report; without that evidence no `ready to merge`.
  - `bugfix` (and `feature-implement finish`, if it says the same) points to the PR review
    "once CI has run" only when the project has remote CI.
- Tests: guard tests for the new no-op path (no Python start outside a workflow project is
  checked by measurement, the behaviour inside by the existing tests); acceptance runs.
- Fault check: guard silent inside a workflow project; Store stub output reaching the session;
  `ready to merge` in a project without CI and without a local run on the head commit.
- **Acceptance:** guard hook measured under 0.2 s per tool call in a project without
  `.workflow/project.md` (Windows PowerShell 5.1; Git Bash if hooks can run there) and the 6 % /
  70 % guard check of WP2 unchanged; `pr-review` entry A in a sandbox stops after the selection
  and a new session fixes the selected findings; a sandbox review in a project without CI
  names the local evidence instead of CI.
- Commit message (proposal): `Keep the guard hook cheap and close the review gaps`

### WP8 Documentation, release and full run

Size S · needs: WP5, WP7

- Files: `README.md`, `plugins/dev-workflow/.claude-plugin/plugin.json`,
  `doc/concept/session-per-work-unit.md`
- Change: README (units, `feature-run`, guard, Python requirement, `.workflow/runs/`); version
  0.2.0; concept status `implemented`, updated to what the code does.
- Tests: all unit tests; `claude plugin validate`; one full sandbox run of all five processes
  with the plugin from `--plugin-dir`.
- **Acceptance:** full run green, with one `feature-run` that runs several units in a row (the
  WP5 fixes to reading the status, per-unit run numbers and the timeout were each checked with
  one unit per orchestrator run only); the guard hook still under 0.2 s per tool call in a
  project without `.workflow/project.md` (WP7); after `claude plugin marketplace update`
  and `claude plugin update`, the installed plugin is 0.2.0 and a fresh session lists
  `dev-workflow:feature-run`.
- Commit message (proposal): `Document session units and release 0.2.0`

## 4. Open decisions

P1–P4 are settled, see the decision log. No open points.

## 5. Not part of this plan

- Parallel WPs in worktrees, desktop side sessions or subagents as a backend, orchestrated PR
  review and bugfix (concept "Later").
- Changes to the review agents themselves.

## 6. Status

Values: open · in progress · done · blocked

| WP | Title | Status | Note |
|---|---|---|---|
| WP1 | Run script and sandbox harness | done | acceptance: `workflow-setup` peak 58,532 of 1,000,000, 41 s, $0.35 list |
| WP2 | Context guard hook | done | acceptance: threshold 6 % → guard line at 65,521 tokens after step 3 of 5, handoff written, session ended; 70 % → all 5 steps, no guard line (peak 113,111) |
| WP3 | Session settings and handoff in the templates | done | acceptance: headless `workflow-setup` (peak 58,866, $0.34 list) wrote "Sessions" with `Context threshold (%): 50` and `.workflow/runs/` in `.gitignore`; on that file the guard warns at 69 % "(threshold 50 %)", the 70 % copy stays silent |
| WP4 | `feature-implement` as one unit per session | done | acceptance: sandbox feature `adc_to_millivolts`, 2 WPs, "After each work package: automatic": WP-1, WP-2 and `finish` each stopped after their unit (peaks 75–88k, $0.75–1.23 list; WP-1 waited once for a user decision); `all` changed nothing; no main session ran a test command. 6 %: WP-2 handed over after preparation (64,580), a second session resumed at `implement` to `done` (86,113) |
| WP5 | Orchestrator `feature-run` | done | acceptance: sandbox `sample-stats`, 3 WPs: WP-1, WP-2 `done`, WP-3 forced `blocked` → stop with `claude --resume`; resumed there to `done`; a second `feature-run` ran `finish` (`pr-description.md`). Orchestrator context +2.7–2.9k tokens per unit; E9 stop after one continuation in a copy |
| WP6 | Concept, bugfix and PR review as units | done | acceptance: sandbox bug `moving-average-floor`: analysis session ended at `awaiting approval` with a filled handoff (peak 69,165, $0.57 list), the fix ran in a new session from the approval in its invocation to `fixed` (78,167, $1.01); the analysis session resumed with "Approved … Go ahead." recorded the approval and stopped without fixing; `pr-review … standard` on the fix branch wrote `.workflow/reviews/fix-moving-average-floor.md` with the usual sections plus handoff, waiting for the findings to fix (78,578, $1.04); no main session ran a test command |
| WP7 | Guard hook cost and the remaining gaps before the release | done | acceptance: hook wait per tool call without `.workflow/project.md` 26–30 ms (PowerShell 5.1) and 23–43 ms (Git Bash), before 977 / 879 ms; 6 % → guard line after step 4 (one tool call later than WP2, `async`), handoff written, session ended; 70 % → all 5 steps, no guard line; sandbox without CI: `pr-review … standard` (entry A) stopped at `selection` with the local `test-runner` run on the head commit as CI replacement, the resumed review session recorded "fix 1 and 6" without fixing, a new session fixed exactly those two (`done`) |
| WP8 | Documentation, release and full run | done | full run in a fresh sandbox (plugin via `--plugin-dir`, installed copy disabled): setup, concept, `feature-run` ran WP-1 → WP-2 in a row and stopped at WP-2's requirement decision; after the answer a second `feature-run` ran WP-2 (run 2) → `finish` in a row and stopped at `finish`'s overflow decision; after the answer `finish` `done`, a third `feature-run` gave the final report; bugfix analysis → fix in two sessions; `pr-review … standard` (entry A, no CI) → `fix 1` in a new session. Guard wait without `.workflow/project.md` 48 / 50 ms median (PowerShell / Git Bash). Installed record 0.2.0, fresh session lists `dev-workflow:feature-run`. $12.6 list |

## 7. Decision log

| Date | Decision |
|---|---|
| 2026-12-14 | Plan created. Concept agreed with E1–E10 (headless orchestrator plus manual mode, guard at 70 %, bugfix split, Python 3, window from `project.md`, `auto`, no budget by default, two continuations, `all` removed). |
| 2026-12-14 | P3 settled: the user commits, Claude proposes the message. |
| 2026-12-14 | WP1 `run_unit.py`: values missing from the log print as `-`; exits with the exit code of `claude` (127 if it cannot start); `window` is the `contextWindow` of the main-session model in the result's `modelUsage`; `agents` counts `Agent`/`Task` calls of the main session; stdin closed (an open stdin delays `claude -p` by 3 s with a warning); stderr of `claude` passes through; `--permission-mode` refuses `bypassPermissions` (E7). |
| 2026-12-14 | WP1 `make_sandbox.py` rebuilds the toy repository of the measurements exactly (same tree hash), branch `main`. |
| 2026-12-14 | P1 settled: hook commands use the shell form `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/context_guard.py" <mode>; python "…" <mode>; exit 0`, timeout 10 s. Spike (Claude Code 2.1.341, Windows 11): headless sessions ran shell-form hooks in Windows PowerShell 5.1 although Git for Windows is installed per user (docs: Git Bash when found, else PowerShell); the command is valid in PowerShell, Git Bash and sh, and `${CLAUDE_PLUGIN_ROOT}` is substituted before the shell sees it. When `python3` ran, `python` gets an empty stdin and prints nothing; a missing interpreter only writes to stderr and `exit 0` keeps the hook quiet (checked in PowerShell and Git Bash). Exec form (`command` + `args`, no shell) rejected: one interpreter name only, and a missing runtime would show as a hook error in every session (E5 wants fail-open). Measured per tool call: exec form 0.2 s, shell form under PowerShell 0.65 s, with the fallback 0.7 s. |
| 2026-12-14 | P2 settled: the hook input carries `agent_id` and `agent_type` only for a subagent's tool calls; `transcript_path` always names the main session's transcript, which holds only main-session entries (`isSidechain: false`; subagents write `<session>/subagents/agent-<id>.jsonl`). `additionalContext` from a subagent's call reaches the subagent, so the guard ignores calls with `agent_id`; it also skips `isSidechain` entries. |
| 2026-12-14 | WP2 `context_guard.py`: project dir from `CLAUDE_PROJECT_DIR`, else the input's `cwd`; reads the transcript backwards in 256 KiB blocks (transcripts reach 20–60 MB); skips assistant entries with zero usage (synthetic API-error entries); peak file line `peak=<tokens> window=<tokens> percent=<n>`, plus a line `compacted` after an auto compaction; the peak only rises. `PreCompact` stdout (exit 0) is used as compaction instructions (docs). Spike confirmed that `additionalContext` reaches the main session's model. |
| 2026-12-14 | WP2 finding: `PostToolUse` sees the request that issued the tool call, not the one that reads its result, so the peak file misses the session's last request (70 % acceptance: 77,469 in the file, 113,111 in the stream log). Orchestrated units take the peak from `run_unit.py` (E12); for interactive units the file value is a lower bound. Peak files show up as untracked until WP3 adds `.workflow/runs/` to `.gitignore`. |
| 2026-12-14 | P4 opened: the guard hook runs after every tool call in every session once released (0.7 s in the shell form, P1), so it must end without starting Python outside workflow projects before the release; WP7 measures it. |
| 2026-12-14 | WP3 `project.md` template: "Sessions" after "Approvals", E13 lines carry the defaults as values (not placeholders), explanations on indented continuation lines the guard skips; the section note says to keep heading and field names. `test_template_matches_guard` checks the template's field names against E13 and its values against the guard defaults (the WP3 fault check, automated). |
| 2026-12-14 | WP3 `progress.md`: the table's `Session` is the WP's last session, `Context peak` the highest of its sessions plus `handed over`/`compacted`; the WP log splits into "Handoff" (status, resume at one of the E14 steps, start/end commit, open decisions, one entry per session with peak, next command) and "Result" (the former log lines). A "Finish" entry has its own handoff, so `feature-run` can tell U4 is done. "Orchestrator log" is a list, one line per run with the `run_unit.py` summary line and the status after it. |
| 2026-12-14 | WP3 `bug.md`: status `awaiting approval` between `root cause found` and `fix approved`; "Handoff" after the header (status and start commit stay in the header) with resume step named after the skill's sections, and one row per session (unit, session, peak, how it ended). |
| 2026-12-14 | WP3 runtime check in `workflow-setup`: a command counts only with exit 0 and `Python 3.10`+. Checked on Windows 11: the Store stub `%LOCALAPPDATA%\Microsoft\WindowsApps\python3.exe` prints a localized install hint and exits 9009; on this machine it is shadowed by real interpreters in `PATH`. README (sections of `project.md`, gitignored files) stays for WP7. |
| 2026-12-14 | WP4 `feature-implement`: skill steps carry the E14 names (`preparation` … `finish-up`), `finish` has `traceability` and `pr-description`. "Rules for every session" states R1 (also against "automatic" and a second invocation in the same session), R4 (no build/test/check command and no snippet running the code in the main session), long output to `.workflow/runs/`, and "handoff before waiting" (a question ends a headless session). After each step the result goes into "Result" and `Resume at` moves on, so a session that dies can be continued too. Waiting for the user keeps status `in progress` with the question in `Open decisions` (status set unchanged, E14); a `blocked` WP is resumed only when named. Gate attempts count across sessions. Missing `Mode` → the manual next command. `${CLAUDE_SESSION_ID}` is substituted in headless sessions (handoffs carry the ids `run_unit.py` reports). |
| 2026-12-14 | WP4 acceptance: WP-1 stopped in both sandboxes on a requirement change (int `vref_mv` beyond float range → `OverflowError`), a concept gap the concept-phase check missed; resumed with the decision in the invocation at `reviews` and finished. The 6 % handover was therefore also run on WP-2, which went handover → `done` in two sessions; the second session ran with the threshold back at 70 % (at 6 % every session hands over right after preparation). Cost of all 12 runs $9.80 list. Findings for later packages: `workflow-setup` runs the test command in the main session once to verify it (R4); README still documents `all` and the template's `Next: confirmed by user \| automatic` line is obsolete (WP7). |
| 2026-12-14 | WP5 waiting for a unit: `feature-run` starts `run_unit.py` with the shell tool's `run_in_background` and the longest `timeout`, ends its turn and continues on the completion notification, interactive and headless alike. Spikes (Claude Code 2.1.341, Windows 11, `claude -p`, Haiku): a headless session stays open while a background task runs, and the notification starts a new turn (a second `result` event; the last one's `total_cost_usd` and `modelUsage` are cumulative, so `run_unit.py` taking the last result stays right); a 630 s task was read after 665 s. In headless sessions a background command is stopped at its `timeout`: default 600,000 ms, max 7,200,000 ms (tool description; `BASH_MAX_TIMEOUT_MS` raises it), so a unit beyond 2 h ends without a summary line → stop (R6). The notification carries the output file and exit code, not the output: the orchestrator reads the one-line output file (Haiku guessed the output when it did not). Headless sessions on Windows have `PowerShell` and `TaskStop`, neither `Bash` nor `Monitor`; a foreground wait loop was rejected (10-minute cap per call, polling). |
| 2026-12-14 | WP5 `feature-run`: reads the state by search only: status rows plus the line of `## Orchestrator log`; a WP's handoff (heading and 14 lines) only when its status is not `done`, and for `finish`; the `Quality gate` line only with `automatic`. Handovers are counted from the handoff's Sessions entries, so E9 holds across `feature-run` invocations. A `blocked` WP stops the run even if independent WPs could go on. `<k>` counts runs per unit; the log line's time stamp comes from the background command (`; date` / `; Get-Date`). A plugin loaded with `--plugin-dir` (root outside `.claude/plugins/`) is passed on to the units the same way; an installed copy must then be disabled for the project, e.g. in `.claude/settings.local.json` (README, WP7). The orchestrator appends its log line (Read from the log heading, then Edit) and commits nothing; `feature-implement`'s Git rules now say those lines are not unrelated changes, so the next unit commits them (otherwise a headless unit would stop to ask about the dirty tree); the last line stays uncommitted and the final report says so. |
| 2026-12-14 | WP5 acceptance (sandbox `sample-stats`, 3 WPs, `automatic`, a project rule forcing WP-3 to `blocked` in its preparation): `feature-run` ran WP-1 and WP-2 to `done` and stopped at WP-3 with the open decision, `claude --resume <WP-3 session>`, the `feature-implement` alternative and `feature-run` as the way on (orchestrator peak 65,662, $0.56); `claude -p --resume <id> "WP-3 released"` continued WP-3 in its session to `done`; a second `feature-run` ran `finish` (`pr-description.md`) and gave the final report. Orchestrator context: +2,225 and +3,088 tokens between unit launches, 2.7–2.9k per unit from the first launch to the end in all three orchestrator sessions. E9 in a copy (WP-1 marked handed over once, `Continuations after a handover: 1`, threshold 7 %): one continuation, which handed over again at `finish-up` (75,009) → stop "too large", no third run. Fixed in the skill during acceptance: the first orchestrator logged WP-2 as `done` from `result=success` without reading the table (true by luck) → the skill says `success` tells nothing about the state; it numbered runs across units (`WP-2-2`) → per unit; no `timeout` → the longest. The two later sessions read the state after their unit, numbered per unit and set `timeout: 7200000`; a multi-unit run with the final text was not repeated. No orchestrator read code, diffs, logs or reports; no unit ran a test command itself. All runs $8.49 list. |
| 2026-12-14 | WP6 `bugfix`: skill steps carry the `Resume at` names of `bug.md`; step 0 picks the unit from the header status. The fix never runs in a session that has an `analysis` row in the handoff table (also not after `claude --resume` of the analysis session with an approval: it records the approval and stops). An approval in the invocation of a new session (`/dev-workflow:bugfix <id> approved`, argument hint `[approval of the fix plan]`) is recorded – date, option, decisions on similar places and requirement changes, where it was given – and the fix runs in that session; a session started at `awaiting approval` without one asks. `awaiting approval` carries `Resume at: regression test`. A failing reproduction or regression test stays uncommitted until the fix and is listed in the handoff (no commit with a failing test). Reproduction and `git bisect` runs go through the `test-runner` too (R4). Template: "Ended" values plus `fix approved` and `waiting for user`. |
| 2026-12-14 | WP6 `pr-review`: the report `.workflow/reviews/<PR id>.md` is the unit's state: created once the depth is settled, each agent's results written into it as they return, a "Handoff" block in the template (status, resume at `preparation` … `afterwards`, review environment, open decisions, sessions, next command). Report `in progress` → resume; `done` or no handoff (reports before 0.2.0) → re-review, the previous report renamed `<PR id>-<head short>.md`. PR id of a branch without PR: branch name with `/` → `-`. Entry A's fixes of selected findings stay in the review unit (step `afterwards`); the selection may come in the invocation (`fix 1, 3`); the review environment is kept while the review is `in progress`. |
| 2026-12-14 | WP6 `feature-concept`: WPs sized from the `Context peak` column of earlier features' `progress.md` (search, not whole reads); the summary names the peaks used. The concept unit ends with the next command per `Mode` and starts no WP. On the guard line the concept stays `draft` and a handoff line goes under "Open points" (template unchanged); the concept session's peak is only reported (`concept.md` has no session table). `workflow-setup` step 6 verifies build and test commands once through the `test-runner` (R4); the obsolete `Next: confirmed by user \| automatic` line is gone from `progress.md`. |
| 2026-12-14 | WP6 acceptance (fresh sandbox, `Mode: manual`, plugin via `--plugin-dir`, installed copy disabled): headless `workflow-setup` verified the test command through the `test-runner` (its only shell commands were the two version checks; $0.40). `bugfix` analysis: repro tests written and run by the `test-runner`, root cause `//` at `filters.py:16`, fix plan with three options, status `awaiting approval`, handoff with `Resume at: regression test`, the two failing tests listed as uncommitted, open decisions named, `analysis` row with peak 65,215 (stream log 69,165; the file is a lower bound, WP2); 112 s, $0.57. In a copy, `/dev-workflow:bugfix moving-average-floor approved: option A; …` recorded the approval (Log: given in the invocation of the fix session), ran the regression test red, fixed, `doc-checker` and quality gate (passed, attempt 1), wrote `pr-description.md`, status `fixed`, `fix` row added; 215 s, $1.01. In the original, `claude -p --resume <analysis> "Approved: option A … Go ahead."` recorded the approval, committed `bug.md`, left `sensorlib/` untouched and named a new session (36 s, $0.66). `pr-review fix/moving-average-floor standard` (entry A): report created before the agents, diff to `.workflow/runs/`, four agents in parallel, report with recommendation, notes, requirements, tests and checks, not checked, and handoff `in progress` at `afterwards` waiting for the selection; 127 s, $1.04. All runs $3.68 list. Findings for later: the review said `ready to merge` with the caveat that the project has no CI, while the skill forbids it without a green CI result (projects without CI are not covered, existed before); the `fixed` next command says "once CI has run" also without CI; entry A's fixes of selected findings could be cut at the selection like the bugfix (the concept's cut rule) – kept in the review unit for now; README (WP7) to cover the two bugfix sessions, the approval in the invocation, the review handoff and `fix <numbers>`. |
| 2026-12-14 | New WP7 before the release: P4 (guard hook cost) and the gaps WP6 left (`pr-review` entry A fixes findings in the review session, no rule for projects without CI in `pr-review` and `bugfix`); the release becomes WP8. |
| 2026-12-14 | P4 settled: both hook commands are one line for sh and PowerShell. sh runs ``echo `# <#` >/dev/null; [ -f "${CLAUDE_PROJECT_DIR}/.workflow/project.md" ] && { python3 … 2>/dev/null \|\| python … 2>/dev/null; }; exit 0``; PowerShell reads that part as `echo` with a `<# … #>` comment and runs `if (Test-Path -LiteralPath "$env:CLAUDE_PROJECT_DIR/.workflow/project.md") { python3 … 2>$null; if ($LASTEXITCODE -ne 0) { python … 2>$null } }; exit 0`. Outside a workflow project no Python starts; inside, `python` starts only when `python3` failed (missing, or the Store stub: exit 9009, hint on stderr, dropped). `PostToolUse` runs `async`: Claude Code does not wait for it, its `additionalContext` reaches the model as `async_hook_response` with a later request (one tool call later in the spike); `PreCompact` stays synchronous, its stdout is the compaction instruction. Reason: Windows PowerShell 5.1 alone takes 0.4–0.5 s to start (`-NoProfile`), Git Bash 0.07–0.25 s, so no synchronous shell-form command stays under 0.2 s. Measured in Claude Code 2.1.341 (time from `tool_dispatch_end` to the next request in `--debug hooks` logs, Haiku, 4–5 calls per value, no `.workflow/project.md`): before 977 ms in PowerShell, 879 ms in Git Bash; empty synchronous PowerShell hook 518 ms; the new command synchronous 643–876 ms (PowerShell) and 250 ms (Git Bash); after (plugin via `--plugin-dir`, `async`) 26–30 ms (PowerShell) and 23–43 ms (Git Bash), without the plugin 8–10 ms. Inside a workflow project 40–70 / 23–36 ms, peak file written in both shells. Headless sessions here find no Git Bash ("Git Bash not found"), so their hooks run in PowerShell 5.1; with `CLAUDE_CODE_GIT_BASH_PATH` they run in Git Bash. Rejected: exec form (one interpreter name; a missing one is a hook error in every session, P1); the hook field `shell` (one value for all platforms: `bash` fails on Windows without Git Bash, `powershell` on macOS/Linux without pwsh); a synchronous command. |
| 2026-12-14 | WP7 tests: `HookCommandTest` runs both hooks.json commands in sh (on Windows Git's, also found through `git`) and in PowerShell/pwsh with `python3`/`python` shims: outside a workflow project no start; inside one start that gets the hook input and whose stdout passes through; a Store stub (`python3` with a stderr hint and exit 9009) → `python` gets the input, nothing on stderr; `PostToolUse` async, `PreCompact` not. Fault check: 8 mutations (file check dropped in sh / PowerShell, both interpreters started in sh / PowerShell, stub stderr kept in sh / PowerShell, `$CLAUDE_PROJECT_DIR` in PowerShell, not async) all fail tests. `context_guard.py` unchanged. 33 tests green on Python 3.10 and 3.12. |
| 2026-12-14 | WP7 `pr-review`: units `review` (steps 0–5, ends at `selection`) and `fix` (step 6, entry A), cut at the selection like the bugfix; `afterwards` is replaced by `selection` and `fix`. Sessions entries name their unit (`<id> (review \| fix)`), the handoff has a "Selection" line. A selection given in the session that ran the review is recorded and the session ends; one in the invocation of a new session (`fix 1, 3`) is recorded and fixed there; `none` → `done`. Remote CI = `project.md` lists a check that runs `remote` or `both` (without `project.md`: a CI definition the user confirms). Without remote CI a passing `test-runner` run of build, tests and checks on the reviewed head commit replaces the green CI result at every depth (`light` then gets the review environment and the `test-runner`); "Tests and checks" names what the recommendation rests on. `bugfix` (`fixed`) and `feature-implement` (`finish`) say "once CI has run" only for a project with a remote check. For WP8: README (entry A in two sessions, the no-CI rule, `pr-review <PR> once CI has run` and the CI lines of the depth table) and concept (U5 split into review and fix, guard `async` and the shell's file check). |
| 2026-12-14 | WP7 acceptance (plugin via `--plugin-dir`, installed copy disabled). Guard check of WP2 in fresh sandboxes: threshold 6 % (default model) → the hook issued the guard line after `encoder.py` (65,027 tokens), it reached the model with the request after `shlex.py` (`async_hook_response`), which wrote the handoff and stopped after step 4 of 5 (peak 77,045, $0.48); WP2's synchronous hook stopped after step 3. 70 % (Haiku) → all 5 steps, no guard line (peak 113,977, $0.06). Entry A without CI (copy of WP6's `s1b`, `project.md` "Checks: None"): `pr-review fix/moving-average-floor standard` headless ran four agents, "Tests and checks" names "no remote CI: local test-runner run on 6c447ad … stands in for CI", recommendation `ready to merge` resting on it, 7 notes, handoff `Resume at: selection`, Sessions entry `(review)`, no commit (peak 82,530, $1.45, 168 s); `claude -p --resume <review> "Fix findings 1 and 6 … Go ahead."` recorded the selection (given in the review session), `Resume at: fix`, no commit, named a new session (17 s, $0.07); `/dev-workflow:pr-review fix/moving-average-floor` in a new session fixed exactly notes 1 and 6 in two commits through the `test-runner`, marked them `→ fixed in <sha>`, status `done`, `(fix)` Sessions entry, next command push and re-review (peak 70,579, $0.53). No main session ran a test command. Hook measurements ~$0.10. All runs $2.70 list. |
| 2026-12-15 | WP8 documentation: README rewritten for 0.2.0 – section "Units and sessions" (unit table, `feature-run`, manual mode, context guard), usage without `all`, bugfix in two sessions with the approval in the invocation, `pr-review` entry A with the `fix` unit and the CI rule, Python 3.10+, the current `project.md` sections with a "Sessions" field table, `.workflow/runs/`, "Working on the plugin" (`--plugin-dir` with the installed copy disabled in `.claude/settings.local.json`, tests, sandbox). Concept status `implemented` and brought to the code (U5a/U5b, `feature-run` as built, async guard with the shell's file check, PR review and CI, state files, measured values, assumptions incl. P1/P2/P4 and the WP5 spikes); the plan's E11–E16 and the settled choices of P1/P2/P4 and WP5–WP7 moved into it as E11–E21, plus the rejected hook forms and the foreground wait loop, so removing the plan loses no decision. Version 0.2.0. |
| 2026-12-15 | A marketplace added from a folder serves the folder's working tree: the `init` event of a fresh session named `workflow-master/plugins/dev-workflow` as plugin path with version 0.2.0 (the uncommitted bump) and `dev-workflow:feature-run`, while `installed_plugins.json` still named a cache copy of 0.1.1. `claude plugin marketplace update` + `claude plugin update` set the record to 0.2.0 (`gitCommitSha` c1c0bcf) and wrote a cache copy equal to the working tree; fresh sessions still load the folder. So since this branch was checked out, the user's own sessions ran its plugin (guard hook included), not 0.1.1 as section 0 assumed; the sandbox runs were not affected (installed copy disabled, `--plugin-dir`). README and concept say so; the rule in section 0 is corrected. |
| 2026-12-15 | WP8 acceptance (Claude Code 2.1.341, fresh sandbox, plugin via `--plugin-dir`, installed copy disabled, `Mode: orchestrated`, "After each work package: automatic", no remote CI). Setup ($0.41, 61 s, commands verified by the `test-runner`); concept `sample-transform`, 2 WPs ($0.69). `feature-run` 1 ($0.48): WP-1 `done` ($1.64, peak 98,027), gate without risk → WP-2 started automatically ($2.44, 116,192) → waiting for a requirement-wording decision (rounding example and exact endpoints in REQ-2, found by the gate) → stop with `claude --resume`; the answer in that session was recorded and committed before the run was interrupted overnight. `feature-run` 2 ($0.56): WP-2 run 2 resumed at `gate` → `done` ($0.76), `finish` run 1 ($0.76) → waiting: its traceability found REQ-2 broken by overflow for finite inputs near 1e308 → stop; answered (b) scope note in that session → `done`, `pr-description.md` ($1.35); `feature-run` 3 ($0.27): final report, no unit. Both orchestrators: state searched after every unit, runs numbered per unit (`WP-2-2.jsonl`, `finish-1.jsonl`), `timeout: 7200000`, +2.3k / +2.9k tokens between launches; after WP-2 run 1 the first one took the state from Claude Code's `edited_text_file` attachment of the changed `progress.md` instead of searching (it had read and edited the file before) – correct state, within R5. Bugfix in a clone at the setup commit: analysis ($0.55, `awaiting approval`, failing repro test uncommitted), fix from `… approved: option B …` in a new session ($0.92, gate attempt 1, `fixed`, next command without "once CI has run"). `pr-review fix/moving-average-floor standard`: the first session was interrupted during `checks`; a new one resumed from the report ($1.22), local `test-runner` run on the head commit in place of CI, `ready to merge` resting on it, stop at `selection`; `… fix 1` in a new session fixed note 1 in its own commit through the `test-runner` ($0.50, report `done`). No main session ran a test command. Guard wait per tool call without `.workflow/project.md` (Haiku, `--debug hooks`): median 48 ms (PowerShell 5.1, 37–227 ms; the 227 ms sample was a built-in hooks module) and 50 ms (Git Bash), 15 ms without the plugin. All runs $12.6 list plus the two interrupted ones. |
| 2026-12-15 | WP8 findings for later (not fixed): sandbox sessions load the user's global `~/.claude/CLAUDE.md`, so the WP-2 session wrote a note into the user's knowledge vault (removed by the user); the later runs had a `.claude/CLAUDE.md` in the sandbox (excluded from Git) that forbids writes outside it, and wrote nothing – `make_sandbox.py` could create it. Concept-phase requirements checks keep missing numeric edge cases (WP4 int overflow, here a rounding example and float overflow); the WP gate and `finish` traceability caught them and the units stopped correctly. |
