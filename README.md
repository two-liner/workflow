# dev-workflow – development workflows for Claude Code

A Claude Code plugin that turns three development processes into repeatable,
checked workflows:

| Process | Command | What it does |
|---|---|---|
| 1 – Feature | `/dev-workflow:feature-concept` → `/dev-workflow:feature-run` | requirements and concept first, then implementation work package by work package, each in a fresh session and checked before the next starts |
| 2 – PR review | `/dev-workflow:pr-review` | reviews your own PR or a colleague's, with a depth that fits the PR, or works through the changes reviewers requested on yours |
| 3 – Bugfix | `/dev-workflow:bugfix` | reproduce, prove the root cause, regression test first, then fix |

It is independent of programming language, build system and CI. Everything
project-specific lives in one file per project: `.workflow/project.md`.

---

## Contents

1. [How it works](#how-it-works)
2. [Units and sessions](#units-and-sessions)
3. [Setup](#setup)
4. [Usage](#usage)
5. [The processes in detail](#the-processes-in-detail)
6. [The agents](#the-agents)
7. [Configuration and customization](#configuration-and-customization)
8. [Files in your project](#files-in-your-project)
9. [Ground rules](#ground-rules)
10. [Updating and troubleshooting](#updating-and-troubleshooting)
11. [Working on the plugin](#working-on-the-plugin)
12. [Repository structure](#repository-structure)

---

## How it works

**Skills** define the process. You call them as slash commands. They run in your
Claude Code session, talk to you and orchestrate the work.

**Agents** are independent reviewers and helpers. A skill starts them with a
fresh context, so code is never waved through by the same session that wrote it.
Each agent answers exactly one question (does it match the concept? are the
requirements met? is the documentation correct? is it good and are the tests
meaningful?) and returns a short verdict in a fixed format.

**One unit per session.** Every piece of work – the concept, each work package,
the PR preparation, a review, a bug analysis, a fix – runs in a fresh session of
its own and ends with a handoff. No session runs its context window full (see
[Units and sessions](#units-and-sessions)).

**Files carry the state.** Every unit writes its result and its handoff to a file
in your project (`concept.md`, `progress.md`, `bug.md`, review reports). So the
next unit starts from the files – in a new session, on another day, or started by
the orchestrator `feature-run` – nothing important lives only in the chat.

**Only the process is fixed.** Commands, paths, tools and locations in the skills
are defaults. `.workflow/project.md` always takes precedence, and its section
"Project-specific rules" can extend or change the process per project.

**Gates instead of trust.** A work package or bugfix is only "done" when every
point of its definition of done is met – tests, checks, independent reviews.
When a gate fails twice, the workflow stops and asks you instead of going in
circles.

---

## Units and sessions

A session does one **unit**, writes a **handoff** into the unit's state file
(status, step reached, start and end commit, open decisions, context peak, next
command) and stops. The next unit starts in a fresh session from the files, and
every session can be continued with `claude --resume <session-id>`.

| Unit | Command | Ends when | State file |
|---|---|---|---|
| setup | `/dev-workflow:workflow-setup` | `project.md` written | `.workflow/project.md` |
| concept | `/dev-workflow:feature-concept <f>` | concept approved, `progress.md` created | `concept.md` |
| work package | `/dev-workflow:feature-implement <f> [WP-n]` | WP `done` or `blocked`, waiting for you, or handed over | `progress.md` |
| finish | `/dev-workflow:feature-implement <f> finish` | traceability and `pr-description.md` written | `progress.md` |
| review | `/dev-workflow:pr-review <PR> [depth]` | report written; for your own PR with findings: you selected what gets fixed | `.workflow/reviews/<PR id>.md` |
| review fix | `/dev-workflow:pr-review <PR> fix <numbers>` | the selected findings are fixed | `.workflow/reviews/<PR id>.md` |
| bug analysis | `/dev-workflow:bugfix <id>` | root cause and fix plan await your approval | `bug.md` |
| bug fix | `/dev-workflow:bugfix <id> approved` | fixed, gates passed, PR text written | `bug.md` |

Each unit ends by naming the command for the next one. Run it in a **new**
session: a skill never starts the next unit in the session it is in, not even
when you answer "continue" there.

### Orchestrated: `feature-run`

`/dev-workflow:feature-run <feature>` runs the open work packages and then
`finish`, each in a fresh **headless** session (`claude -p`, started through the
plugin's `scripts/run_unit.py`); with `Mode: orchestrated` in `project.md` every
unit names it as the next command. The orchestrator does no feature work itself:
per unit it keeps one summary line (result, session id, cost, context peak) and
the WP's status, and appends a line to the "Orchestrator log" in `progress.md`.

- A WP handed over by the [context guard](#context-guard) is continued in a new
  session automatically, at most `Continuations after a handover` times
  (default 2). Then the run stops and reports the WP as too large – cut it
  smaller in the concept.
- A unit that needs you (an open decision, an HW test result, `blocked`, a
  failed run, a reached usage limit) stops the run. The report names what is
  needed and `claude --resume <session-id>` to answer in that unit's session;
  `/dev-workflow:feature-run <feature>` then continues the run.
- "After each work package: confirmation" asks before every next WP; a headless
  orchestrator ends with that question, and running `feature-run` again is the
  confirmation. `automatic` goes on unless the quality gate names a risk for
  following WPs.
- Headless units run with `Permission mode (headless)` (default `auto`, never
  `bypassPermissions`) and, if set, `Budget per unit (USD)`.
- A unit may run up to 2 hours, the longest a background command may take in
  Claude Code; a longer one stops the run.
- After `finish`, the last line of the Orchestrator log stays uncommitted – no
  unit follows to commit it. Take it along with your next commit.

The cost in the summary line is computed at list prices: with API-key billing
that is what the unit costs, with a subscription it counts against the plan's
usage limits instead. Every unit starts a fresh session of about 50–60k tokens
before it reads anything.

### Manual

With `Mode: manual`, run `/dev-workflow:feature-implement <feature>` once per
WP, each in a new session, then `/dev-workflow:feature-implement <feature> finish`.
Without a WP id it takes the WP `in progress` first (resuming it at the step its
handoff names), then the next `open` one, then `finish`. PR review and bugfix
always run this way.

### Context guard

A hook of the plugin watches how full the main session's context is. At
`Context threshold (%)` (default 70) of `Context window (tokens)` (default
1,000,000) – both in the section "Sessions" of `project.md` – the session gets
this line after its tool calls:

```
Context 72 % (threshold 70 %): finish the current step, write the handoff, end the session.
```

It finishes its current step, writes the handoff with status `in progress` and
the step to resume at, commits what the Git rules allow and ends. The same
command in a new session continues at that step; `feature-run` does that on its
own. Handing over is not a failure.

- Set the window to the model in use, e.g. 200,000 for a 200k model – otherwise
  the guard fires too late.
- The hook runs asynchronously: Claude Code does not wait for it, and the line
  reaches the model one tool call later.
- It is active only in projects with `.workflow/project.md`. Elsewhere it ends
  without starting Python; it adds a few tens of milliseconds per tool call.
- It writes each session's peak to `.workflow/runs/context-<session-id>.txt`.
  The skills copy it into the handoff and the `Context peak` column of
  `progress.md`, which `feature-concept` uses to size the WPs of later features.
  The file misses the session's last request, so it is a lower bound.
- Before an automatic compaction it tells the summary to keep unit, step, start
  commit and open decisions, and marks the session as `compacted`.
- It fails open: without Python 3.10+, or if the transcript format changes, the
  workflow runs without the warning (handoffs then say `peak unknown`).

---

## Setup

### Prerequisites

- [Claude Code](https://claude.com/claude-code) (CLI or desktop app), logged in
  with any plan that includes Claude Code
- Git
- Python 3.10 or later as `python3` or `python` in `PATH`, for the context guard
  and `feature-run`. Without it the skills still run, but sessions get no warning
  before their context runs full and `feature-run` does not start. On Windows,
  the Microsoft Store stub `python3` does not count.
- The toolchain of the project you want to work on (compiler, build system, test
  framework)
- Optional: PR CLI (`gh`, `glab`, `az` …) to read PR data, a ticket CLI to read
  tickets, environment variables for reading remote CI results (e.g. Jenkins)

### 1. Get the plugin

**From the Git server (recommended)** – no clone needed:

```powershell
claude plugin marketplace add git@code.go-merkur.local:Daniel.Lauer/workflow-plugin.git
```

The machine needs SSH access to the repository (your SSH key in your account on
`code.go-merkur.local`); `git ls-remote` with the same URL checks it.

**From a local folder** (clone or copy of this repository):

```powershell
claude plugin marketplace add "C:\path\to\workflow"
```

A marketplace added from a folder serves that folder's working tree: every new
session loads the plugin straight from it, uncommitted changes included. In a
clone, the branch checked out there is the plugin all your new sessions use.

### 2. Install

```powershell
claude plugin install dev-workflow@entwicklung-workflow
```

`entwicklung-workflow` is the marketplace name from
`.claude-plugin/marketplace.json`, `dev-workflow` the plugin name.

**Try without installing** (loads the plugin for one session only; see
[Working on the plugin](#working-on-the-plugin) if it is also installed):

```powershell
claude --plugin-dir "C:\path\to\workflow\plugins\dev-workflow"
```

### 3. Verify

```powershell
claude plugin list
```

Then, in a Claude Code session:

- `/agents` lists the six agents: `concept-reviewer`, `doc-checker`,
  `hw-researcher`, `quality-gate`, `requirements-checker`, `test-runner`.
- Typing `/dev-workflow:` suggests the skills `workflow-setup`,
  `feature-concept`, `feature-run`, `feature-implement`, `pr-review`, `bugfix`.

### 4. Set up a project

Open Claude Code in the project and run:

```
/dev-workflow:workflow-setup
```

It inspects the repository (build system, tests, linters, CI files, Git history,
documentation) and fills in `.workflow/project.md`. You only confirm and answer
what it cannot find out itself – how hardware tests are run, how remote CI
results can be read, whether Claude may commit, where PRs are reviewed, the
session settings, and so on. It checks for Python 3.10+, adds `.hwtest/`,
`.workflow/reviews/` and `.workflow/runs/` to `.gitignore` (after asking), and
has the `test-runner` run the build and test commands once to verify them.

Re-run it any time to change settings, or edit `.workflow/project.md` directly.

---

## Usage

```
/dev-workflow:feature-concept uart-dma            plan a feature
/dev-workflow:feature-run uart-dma                run all open work packages, then finish
/dev-workflow:feature-implement uart-dma          implement the next work package (manual mode)
/dev-workflow:feature-implement uart-dma WP-2     implement a specific work package
/dev-workflow:feature-implement uart-dma finish   prepare the PR once all work packages are done
/dev-workflow:pr-review 123                       review PR 123 (depth is proposed)
/dev-workflow:pr-review 123 light                 review with a given depth
/dev-workflow:pr-review 123 fix 1, 3              fix findings 1 and 3 of the review of your PR
/dev-workflow:pr-review 123 requests              judge the changes reviewers requested on your PR 123
/dev-workflow:bugfix PROJ-456                     analyze a bug from a ticket
/dev-workflow:bugfix "RX loses bytes at 1 Mbaud"  analyze a bug from a description
/dev-workflow:bugfix PROJ-456 approved            fix it once you approved the fix plan
```

Each command starts one unit – run it in a new session. Skills also trigger from
plain language ("let's plan the CAN bootloader feature", "please review Anna's
PR 87", "the UART drops bytes, find out why"). `feature-implement … all` no
longer exists: `feature-run` replaces it.

A typical feature:

1. `feature-concept` – answer questions, approve the concept.
2. `feature-run` in a new session – runs every WP and `finish` in a session of
   its own; it stops when a unit needs you. Manual mode: `feature-implement`
   once per WP, then with `finish`.
3. Push and open the PR yourself (the commands are suggested to you).
4. `pr-review <PR>` – once CI has run, if the project has remote CI; without it,
   the review has the `test-runner` check the head commit instead.

---

## The processes in detail

### Process 1 – feature

**Phase 1: `feature-concept`** – no production code is written.

1. Clarify requirements and give them ids (`REQ-1`, …), or state deliberately
   that there are no formal requirements.
2. Decide on research: none, code (Explore agent) or hardware (`hw-researcher`
   for datasheets, registers, errata).
3. Write `concept.md`: goal, requirements, constraints, architecture with a clear
   hardware boundary (so logic is unit-testable), interfaces, error handling,
   documentation impact, test strategy, and **work packages (WP)** – each with
   requirements, testable acceptance criteria, test type (`unit` | `hw` | `none`)
   and documentation to update. Each WP must fit into one session; their size
   follows the context peaks earlier features measured (`Context peak` in their
   `progress.md`).
4. `requirements-checker` (mode `concept`) checks coverage and testability.
5. **You approve.** The session ends with the next command (`feature-run` or
   `feature-implement`); implementation starts in a new session.

**Phase 2: `feature-implement`** – one work package per session:

1. Feature branch, record the start commit (or resume a handed-over WP at its
   step).
2. Implement and write the documentation alongside; commit at logical steps.
3. Tests per test type: `unit` → `test-runner` builds, runs tests and local
   checks (only *new* findings count); `hw` → test in `.hwtest/`, you flash and
   run it and report the result.
4. In parallel: `concept-reviewer`, `requirements-checker` (mode `wp`),
   `doc-checker` (mode `wp`).
5. `quality-gate` (scope `WP`).
6. Update `progress.md` (result, handoff, status row), report, name the next
   command, stop.

Build, tests and checks run only through the `test-runner`, so their output
never fills the session.

**Definition of done per work package:**

1. implemented, including the planned documentation
2. tests and local checks passed
3. concept-conformant
4. requirements respected (changes decided by you)
5. documentation correct (if the project has documentation)
6. quality gate passed

**Unit `finish`**, once all WPs are done: requirements traceability for the
whole branch, `pr-description.md`, suggested push and PR commands.

### Process 2 – PR review

Three entry points:

| | A – own feature or bugfix | B – colleague's review request | C – changes requested on your PR |
|---|---|---|---|
| Reference | `concept.md` / `bug.md` | PR description, ticket, commits | the open review threads |
| Depth | `full` | proposed, you confirm | none – the requests set the scope |
| Findings | shown to you, you select what gets fixed; the fixes run in a new session | copy-ready comments (English) | each request judged (implement or argue against), you select; the fixes run in a new session, then one reply per thread |

Depths:

| Depth | Checks |
|---|---|
| `light` | read the diff, quality gate without building, CI result |
| `standard` | + build, tests, local checks, requirements, documentation |
| `full` | + concept conformance, gate re-runs tests, HW regression / HW evidence |

The review runs in a separate environment (worktree, separate folder or custom
script – configurable, including sibling repos or source includes), so your
working copy is never touched. Comments are never posted for you.

**Discussion and evidence.** The review reads the PR's description and
discussion (reviews, line threads, open or resolved) read-only, with the access
configured in `project.md`; without it, you paste the description. A point
already raised is not raised again, an author's counter-argument is checked, and
settled threads are listed for you to resolve. Every finding is checked before
it goes into the report – context in the head, callers, origin, dependency
sources, a compiled snippet for language facts – and what could not be proven
is phrased as a question. Findings that only cover an absolute edge case (a
scenario the system rules out) are left out, with the reason, under
"Deliberately left out".

**Comments.** Each comment has a severity (🔴 must be fixed before merge, 🟠
should be changed, 🟡 please check or consider, ⚪ minor), a `file:line` inside
the diff the platform shows, and the parts Problem, Background and Suggestion. It
sits in a code block of its own, ready to paste, in the report and in the chat:
every session that writes comments or replies prints all of them in full at its
end. A commit a comment or reply names is a link to it on the platform. After
the report you can ask about a single point ("is this change OK?"); the answer
starts with a verdict and gives comment text only where a comment makes sense.

**Requested changes (C).** On your own PR, `pr-review <PR> requests` takes the
open threads, checks each request like a finding (reproduced with a test where
it is about behavior) and proposes to implement it or to argue against it. You
select; the fix session first checks that the PR still merges, then implements
one commit per request, test first, merges up through stacked branches and
writes one reply per thread plus the list of threads to resolve once pushed. The
replies are written once the fix commits exist; if you commit yourself, they wait
for your commits.

**CI.** Without a green CI result on the reviewed head commit a PR is never
rated "ready to merge". A project without remote CI (no check in `project.md`
runs `remote` or `both`) gets a passing `test-runner` run of build, tests and
checks on the head commit instead, at every depth – `light` then also gets the
review environment. The report says which of the two the recommendation rests
on.

**Report and sessions.** The report `.workflow/reviews/<PR id>.md` is the
review's state and holds its handoff, so a long review handed over by the
context guard continues in a new session. For your own PR (entries A and C) the
review session ends once you have selected the findings to fix – answer there,
or give the selection to a new session right away
(`/dev-workflow:pr-review 123 fix 1, 3`).
The fixes run in that new session, as new commits. Running `pr-review` again on
a finished report is a re-review of the delta; the previous report is kept as
`<PR id>-<head commit>.md`.

### Process 3 – bugfix

Two sessions, cut at your approval.

**Analysis** (`/dev-workflow:bugfix <id>`):

1. Record the symptom in `bug.md` (observed vs. expected, environment, frequency).
2. Reproduce – host (unit test, run by the `test-runner`) or hardware
   (`.hwtest/bugs/<id>/`, you run it). Not reproducible → stop, with diagnostic
   proposals; you decide.
3. Root cause with explicit hypotheses and evidence (code, `git bisect`, logs,
   measurements, errata via `hw-researcher`); look for the same pattern elsewhere.
4. Fix plan – status `awaiting approval`; the session ends here.

**You approve** root cause and fix plan: start a new session with
`/dev-workflow:bugfix <id> approved` (add the option and your decisions on
similar places if the plan leaves them open) – it records the approval and runs
the fix. Approving in the analysis session also works; it records the approval
and names the command for the new session.

**Fix** (new session):

5. Regression test first – it must **fail** before the fix, for the reason found.
6. Fix – regression test passes, full suite and local checks pass.
7. `requirements-checker` and `doc-checker` (mode `fix`) where applicable,
   `quality-gate` (scope `FIX`: root cause really fixed, not just the symptom?).
8. `pr-description.md`, ticket update as an open item, push/PR commands, then
   `pr-review <PR>` – once CI has run, if the project has remote CI.

---

## The agents

| Agent | Question | Used in | Model |
|---|---|---|---|
| `concept-reviewer` | Does the change match the concept? | each WP; PR review (full) | inherit |
| `requirements-checker` | Are requirements covered, met, violated – or need to change? | concept, each WP, bugfix, PR review | inherit |
| `doc-checker` | Is the documentation complete and does it match the code? | each WP, bugfix, PR review – only if the project has documentation | sonnet |
| `quality-gate` | Is it good, does the concept hold, do the tests prove anything? | end of each WP, bugfix, PR review | inherit |
| `test-runner` | Build, tests, local checks; read remote CI results – report failures only | whenever something is built or tested | sonnet |
| `hw-researcher` | What do datasheets, errata and existing drivers say? | only for new or unclear hardware | sonnet |

All agents are read-only except `hw-researcher` (writes `research.md`). None of
them flashes hardware, starts CI jobs, pushes or posts anything.

---

## Configuration and customization

`.workflow/project.md` (template:
`plugins/dev-workflow/skills/workflow-setup/templates/project.md`) contains:

| Section | Examples |
|---|---|
| Languages | conversation language (default German), everything else English |
| General | locations of feature and bug documents, commit them or not, ticket CLI, conventions |
| Git | base branch, branch naming, commit convention, commits by Claude yes/no, PR CLI, read access to the PR discussion |
| Build / Unit tests | commands, test location, framework |
| Checks | any number of checks (clang-tidy, MISRA, warnings, formatting, docs build), each local/remote/both, command, how to fetch remote results, blocking or advisory |
| Hardware tests | automated HW test command (optional), location of temporary HW tests, setup notes |
| PR review: environment | worktree / separate folder / current checkout / custom command, location, preparation (submodules, sibling repos, source includes), clean up or keep |
| Documentation | what exists in the repo, external documents, docs build, changelog |
| Hardware documentation | datasheets, schematics |
| Approvals | after the concept: always confirmation; after each work package: confirmation or automatic (applied by `feature-run`) |
| Sessions | see below |
| Project-specific rules | anything that deviates from or extends the default process |

The section "Sessions" is read by the context guard and `feature-run`: keep its
heading and field names. A missing line means the default.

| Field | Default | Meaning |
|---|---|---|
| `Mode` | `manual` | `orchestrated`: units name `feature-run` as the next command; `manual`: `feature-implement` |
| `Permission mode (headless)` | `auto` | permission mode of the units `feature-run` starts; never `bypassPermissions` |
| `Budget per unit (USD)` | `none` | a number stops a headless unit at that estimated list price – for API-key billing or as a brake |
| `Context threshold (%)` | `70` | fill level at which the session hands over |
| `Context window (tokens)` | `1,000,000` | window of the model in use, e.g. `200,000` |
| `Continuations after a handover` | `2` | how often `feature-run` continues a handed-over WP before it stops |

Rules for customizing:

- **Change behavior per project** → `.workflow/project.md`, ideally under
  "Project-specific rules". The skills stay the same for all projects.
- **Change behavior for all projects** → edit the skills/agents in this
  repository, commit, and update the plugin on each machine (see below).
- Never put passwords or tokens into `project.md` – reference environment
  variables or CLIs that are already logged in.

---

## Files in your project

```
.workflow/project.md                 project configuration
.workflow/reviews/<PR id>.md         review reports with their handoff (gitignored)
.workflow/runs/                      run logs, context peaks, long command output (gitignored)
  <feature>/<unit>-<k>.jsonl         log of the k-th run of a unit started by feature-run
  context-<session-id>.txt           peak context of a session (context guard)
docs/features/<feature>/
  research.md                        only if research was done
  concept.md                         requirements, concept, WPs, change log
  progress.md                        status table, handoff and result per WP, finish, orchestrator log, pending external updates
  pr-description.md                  draft of the PR description
docs/bugs/<bug-id>/
  bug.md                             symptom, reproduction, analysis, root cause, fix plan, verification, handoff
  pr-description.md                  draft of the PR description
.hwtest/<feature>/<WP>/              temporary HW tests (gitignored, repeatable by hand)
.hwtest/bugs/<bug-id>/               HW reproduction/regression tests for bugs
```

Whether `docs/features` and `docs/bugs` are committed is set in `project.md`.
For a branch without a PR, `<PR id>` is the branch name with `/` replaced by `-`.

---

## Ground rules

- **Only the process is fixed** – `project.md` takes precedence over all defaults.
- **One unit per session** – a skill never starts the next unit in the session it
  is in; it names the command.
- **Languages** – the conversation is in German; everything else (documents,
  code, code comments, commit messages, PR texts, review reports) in English.
- Claude **never flashes**, **never pushes**, **never posts** PR comments,
  **never approves or merges** – commands and texts are suggested to you.
- Concept, requirement, fix-plan and review-selection decisions are always yours.
- Review agents do not overrule each other; objections against a gate come to you.
- Build, test and check commands run only through the `test-runner`.
- Commit messages describe the content, not the work package.
- Things that can only be updated by hand (tickets, requirement sources,
  external documents) are tracked as "pending external updates" until you
  confirm them.

---

## Updating and troubleshooting

**Update the plugin after changes to this repository:**

```powershell
claude plugin marketplace update entwicklung-workflow
```

```powershell
claude plugin update dev-workflow@entwicklung-workflow
```

Restart Claude Code afterwards. An update is only picked up when `version` in
`plugins/dev-workflow/.claude-plugin/plugin.json` was raised. With a marketplace
added from a local folder, new sessions already load the folder's working tree
(checked with Claude Code 2.1.341: the session's `init` event names the folder as
the plugin path); the two commands then only bring the installed version that
`claude plugin list` shows in line.

**Common problems:**

| Symptom | Cause / fix |
|---|---|
| Skills do not appear | plugin not installed or not enabled – `claude plugin list`, then `claude plugin enable dev-workflow@entwicklung-workflow`; restart Claude Code |
| A skill cannot start an agent (`dev-workflow:<name>` not found) | check the agent names with `/agents`; if they appear without the `dev-workflow:` prefix, adjust the agent references in the skills |
| Marketplace from the Git server cannot be added | no SSH access – add your SSH key on `code.go-merkur.local` and check with `git ls-remote git@code.go-merkur.local:Daniel.Lauer/workflow-plugin.git`, or add the marketplace from a local clone |
| Adding fails with "source doesn't match its extraKnownMarketplaces entry" | the marketplace was added before from another source (GitHub, a local folder) and is recorded under `extraKnownMarketplaces` in `~/.claude/settings.json` – change that entry's `source` to the new URL or delete it, then add the marketplace again |
| No guard line, handoffs say `peak unknown` | no Python 3.10+ as `python3` or `python` (the Windows Store stub does not count) – install Python and check `python --version` |
| Sessions reach automatic compaction | `Context window (tokens)` larger than the model's window – set it in `project.md` |
| `feature-run` does not start | no `progress.md` (approve the concept first) or no Python 3.10+ |
| `feature-run` stops without a summary line | the unit ran longer than 2 hours – continue it with `claude --resume <session-id>` from its handoff, and cut such WPs smaller |
| A headless unit stops with a question | headless sessions end when they ask – answer with `claude --resume <session-id>` in the project directory |
| Build fails in PR review | the review environment lacks sibling repos/source includes – configure "PR review: environment" in `project.md` |
| Remote CI result "NOT RETRIEVABLE" | no fetch command or missing credentials – add a fetch command under "Checks" or report the result manually |
| Usage limits reached quickly | up to five agents run per work package, and every unit starts a fresh session – use smaller work packages, `light` reviews, or a larger plan; `feature-run` stops at the limit and continues when run again |

On Windows, Claude Code runs hook commands in Git Bash when it finds it, else in
Windows PowerShell 5.1; the guard works in both. `CLAUDE_CODE_GIT_BASH_PATH`
points Claude Code to a Git Bash it does not find on its own.

---

## Working on the plugin

**Your installation follows the checkout.** If the marketplace was added from
this clone, every new session runs the branch checked out here, with its
uncommitted changes – not the version `claude plugin list` shows. To keep a
stable version live while you work on a branch, install from the Git server or
from a second clone that stays on `master`.

**Test a branch without installing it.** Load the plugin from the working tree
with `--plugin-dir`, and disable the installed copy in the test project so the
session does not load both. Put it in the project's
`.claude/settings.local.json`, not in a `--settings` file: `feature-run` passes
`--plugin-dir` on to the headless units it starts, but not `--settings`.

```json
{ "enabledPlugins": { "dev-workflow@entwicklung-workflow": false } }
```

```powershell
claude --plugin-dir "C:\path\to\workflow\plugins\dev-workflow"
```

**Check a change** from the repository root:

```powershell
python -m unittest discover -s tests -t .
```

```powershell
claude plugin validate plugins/dev-workflow
```

The tests cover the scripts and the hook commands (in sh and PowerShell). Skill
changes are checked by headless runs in a sandbox repository outside this
repository, which `python tests/sandbox/make_sandbox.py <dir>` creates; run a
unit there with `plugins/dev-workflow/scripts/run_unit.py --prompt "<command>"
--log <file> --plugin-dir <plugin dir>`. A change meant to reach installed
copies raises `version` in `plugins/dev-workflow/.claude-plugin/plugin.json`.

---

## Repository structure

```
.claude-plugin/marketplace.json      marketplace "entwicklung-workflow"
plugins/dev-workflow/
  .claude-plugin/plugin.json         plugin manifest
  skills/
    workflow-setup/                  SKILL.md + templates/project.md
    feature-concept/                 SKILL.md + templates/concept.md, research.md
    feature-run/                     SKILL.md (orchestrator)
    feature-implement/               SKILL.md + templates/progress.md, hwtest-readme.md
    pr-review/                       SKILL.md + templates/review.md
    bugfix/                          SKILL.md + templates/bug.md
  agents/
    concept-reviewer.md
    requirements-checker.md
    doc-checker.md
    quality-gate.md
    test-runner.md
    hw-researcher.md
  hooks/hooks.json                   context guard (PostToolUse, PreCompact)
  scripts/
    context_guard.py                 the guard: fill level, peak file, compaction notes
    run_unit.py                      runs one unit headless, prints its summary line
tests/                               unittest tests of the scripts and hook commands
  sandbox/make_sandbox.py            sandbox repository for acceptance runs
doc/concept/                         design documents
```
