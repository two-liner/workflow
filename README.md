# dev-workflow – development workflows for Claude Code

A Claude Code plugin that turns three development processes into repeatable,
checked workflows:

| Process | Command | What it does |
|---|---|---|
| 1 – Feature | `/dev-workflow:feature-concept` → `/dev-workflow:feature-implement` | requirements and concept first, then implementation work package by work package, each one checked before the next starts |
| 2 – PR review | `/dev-workflow:pr-review` | reviews your own PR or a colleague's, with a depth that fits the PR |
| 3 – Bugfix | `/dev-workflow:bugfix` | reproduce, prove the root cause, regression test first, then fix |

It is independent of programming language, build system and CI. Everything
project-specific lives in one file per project: `.workflow/project.md`.

---

## Contents

1. [How it works](#how-it-works)
2. [Setup](#setup)
3. [Usage](#usage)
4. [The processes in detail](#the-processes-in-detail)
5. [The agents](#the-agents)
6. [Configuration and customization](#configuration-and-customization)
7. [Files in your project](#files-in-your-project)
8. [Ground rules](#ground-rules)
9. [Updating and troubleshooting](#updating-and-troubleshooting)
10. [Repository structure](#repository-structure)

---

## How it works

**Skills** define the process. You call them as slash commands. They run in your
main Claude Code session, talk to you and orchestrate the work.

**Agents** are independent reviewers and helpers. A skill starts them with a
fresh context, so code is never waved through by the same session that wrote it.
Each agent answers exactly one question (does it match the concept? are the
requirements met? is the documentation correct? is it good and are the tests
meaningful?) and returns a short verdict in a fixed format.

**Files carry the state.** Every phase writes its result to a file in your
project (`concept.md`, `progress.md`, `bug.md`, review reports). So a phase can be
continued in a new session, on another day, or started by an orchestrator –
nothing important lives only in the chat.

**Only the process is fixed.** Commands, paths, tools and locations in the skills
are defaults. `.workflow/project.md` always takes precedence, and its section
"Project-specific rules" can extend or change the process per project.

**Gates instead of trust.** A work package or bugfix is only "done" when every
point of its definition of done is met – tests, checks, independent reviews.
When a gate fails twice, the workflow stops and asks you instead of going in
circles.

---

## Setup

### Prerequisites

- [Claude Code](https://claude.com/claude-code) (CLI or desktop app), logged in
  with any plan that includes Claude Code
- Git
- The toolchain of the project you want to work on (compiler, build system, test
  framework)
- Optional: PR CLI (`gh`, `glab`, `az` …) to read PR data, a ticket CLI to read
  tickets, environment variables for reading remote CI results (e.g. Jenkins)

### 1. Get the plugin

**From GitHub (recommended)** – no clone needed:

```powershell
claude plugin marketplace add two-liner/workflow
```

If the repository is private, the machine needs access to it (e.g. log in with
`gh auth login` first).

**From a local folder** (clone or copy of this repository):

```powershell
claude plugin marketplace add "C:\path\to\workflow"
```

### 2. Install

```powershell
claude plugin install dev-workflow@entwicklung-workflow
```

`entwicklung-workflow` is the marketplace name from
`.claude-plugin/marketplace.json`, `dev-workflow` the plugin name.

**Try without installing** (loads the plugin for one session only):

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
  `feature-concept`, `feature-implement`, `pr-review`, `bugfix`.

### 4. Set up a project

Open Claude Code in the project and run:

```
/dev-workflow:workflow-setup
```

It inspects the repository (build system, tests, linters, CI files, Git history,
documentation) and fills in `.workflow/project.md`. You only confirm and answer
what it cannot find out itself – how hardware tests are run, how remote CI
results can be read, whether Claude may commit, where PRs are reviewed, and so on.
It also adds `.hwtest/` and `.workflow/reviews/` to `.gitignore` (after asking).

Re-run it any time to change settings, or edit `.workflow/project.md` directly.

---

## Usage

```
/dev-workflow:feature-concept uart-dma            plan a feature
/dev-workflow:feature-implement uart-dma          implement the next open work package
/dev-workflow:feature-implement uart-dma WP-2     implement a specific work package
/dev-workflow:feature-implement uart-dma all      work through all work packages
/dev-workflow:pr-review 123                       review PR 123 (depth is proposed)
/dev-workflow:pr-review 123 light                 review with a given depth
/dev-workflow:bugfix PROJ-456                     fix a bug from a ticket
/dev-workflow:bugfix "RX loses bytes at 1 Mbaud"  fix a bug from a description
```

Skills also trigger from plain language ("let's plan the CAN bootloader
feature", "please review Anna's PR 87", "the UART drops bytes, find out why").

A typical feature:

1. `feature-concept` – answer questions, approve the concept.
2. `feature-implement` – one work package per run (or `all`); confirm after
   each, or set "automatic" in `project.md`.
3. Push and open the PR yourself (the commands are suggested to you).
4. `pr-review <PR>` once CI has run.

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
   and documentation to update.
4. `requirements-checker` (mode `concept`) checks coverage and testability.
5. **You approve.** Only then does implementation start.

**Phase 2: `feature-implement`** – per work package:

1. Feature branch, record the start commit.
2. Implement and write the documentation alongside; commit at logical steps.
3. Tests per test type: `unit` → `test-runner` builds, runs tests and local
   checks (only *new* findings count); `hw` → test in `.hwtest/`, you flash and
   run it and report the result.
4. In parallel: `concept-reviewer`, `requirements-checker` (mode `wp`),
   `doc-checker` (mode `wp`).
5. `quality-gate` (scope `WP`).
6. Report, update `progress.md`, then the next WP – after your confirmation or
   automatically.

**Definition of done per work package:**

1. implemented, including the planned documentation
2. tests and local checks passed
3. concept-conformant
4. requirements respected (changes decided by you)
5. documentation correct (if the project has documentation)
6. quality gate passed

At the end: requirements traceability for the whole branch, `pr-description.md`,
suggested push and PR commands.

### Process 2 – PR review

Two entry points:

| | A – own feature or bugfix | B – colleague's review request |
|---|---|---|
| Reference | `concept.md` / `bug.md` | PR description, ticket, commits |
| Depth | `full` | proposed, you confirm |
| Findings | shown to you, you pick what gets fixed | copy-ready comments (English) |

Depths:

| Depth | Checks |
|---|---|
| `light` | read the diff, quality gate without building, CI result |
| `standard` | + build, tests, local checks, requirements, documentation |
| `full` | + concept conformance, gate re-runs tests, HW regression / HW evidence |

The review runs in a separate environment (worktree, separate folder or custom
script – configurable, including sibling repos or source includes), so your
working copy is never touched. The report is stored in `.workflow/reviews/`; a
second run on the same PR becomes a re-review of the delta. Without a green CI
result a PR is never rated "ready to merge". Comments are never posted for you.

### Process 3 – bugfix

1. Record the symptom in `bug.md` (observed vs. expected, environment, frequency).
2. Reproduce – host (unit test) or hardware (`.hwtest/bugs/<id>/`, you run it).
   Not reproducible → stop, with diagnostic proposals; you decide.
3. Root cause with explicit hypotheses and evidence (code, `git bisect`, logs,
   measurements, errata via `hw-researcher`); look for the same pattern elsewhere.
4. Fix plan – **you approve** root cause and plan.
5. Regression test first – it must **fail** before the fix, for the reason found.
6. Fix – regression test passes, full suite and local checks pass.
7. `requirements-checker` and `doc-checker` (mode `fix`) where applicable,
   `quality-gate` (scope `FIX`: root cause really fixed, not just the symptom?).
8. `pr-description.md`, ticket update as an open item, push/PR commands.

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
| Git | base branch, branch naming, commit convention, commits by Claude yes/no, PR CLI |
| Build / Unit tests | commands, test location, framework |
| Checks | any number of checks (clang-tidy, MISRA, warnings, formatting, docs build), each local/remote, command, how to fetch remote results, blocking or advisory |
| Hardware tests | automated HW test command (optional), location of temporary HW tests, setup notes |
| PR review: environment | worktree / separate folder / current checkout / custom command, location, preparation (submodules, sibling repos, source includes) |
| Documentation | what exists in the repo, external documents, docs build, changelog |
| Approvals | after each work package: confirmation or automatic |
| Project-specific rules | anything that deviates from or extends the default process |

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
.workflow/reviews/<PR>.md            review reports (gitignored)
docs/features/<feature>/
  research.md                        only if research was done
  concept.md                         requirements, concept, WPs, change log
  progress.md                        status, commits, review results, HW logs, pending external updates
  pr-description.md                  draft of the PR description
docs/bugs/<bug-id>/
  bug.md                             symptom, reproduction, analysis, root cause, fix plan, verification
  pr-description.md                  draft of the PR description
.hwtest/<feature>/<WP>/              temporary HW tests (gitignored, repeatable by hand)
.hwtest/bugs/<bug-id>/               HW reproduction/regression tests for bugs
```

Whether `docs/features` and `docs/bugs` are committed is set in `project.md`.

---

## Ground rules

- **Only the process is fixed** – `project.md` takes precedence over all defaults.
- **Languages** – the conversation is in German; everything else (documents,
  code, code comments, commit messages, PR texts, review reports) in English.
- Claude **never flashes**, **never pushes**, **never posts** PR comments,
  **never approves or merges** – commands and texts are suggested to you.
- Concept, requirement and fix-plan decisions are always yours.
- Review agents do not overrule each other; objections against a gate come to you.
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

Restart Claude Code afterwards.

**Validate after editing skills or agents:**

```powershell
claude plugin validate plugins/dev-workflow
```

**Common problems:**

| Symptom | Cause / fix |
|---|---|
| Skills do not appear | plugin not installed or not enabled – `claude plugin list`, then `claude plugin enable dev-workflow@entwicklung-workflow`; restart Claude Code |
| A skill cannot start an agent (`dev-workflow:<name>` not found) | check the agent names with `/agents`; if they appear without the `dev-workflow:` prefix, adjust the agent references in the skills |
| Marketplace from GitHub cannot be added | private repo without access – log in (`gh auth login`) or add the marketplace from a local clone |
| Build fails in PR review | the review environment lacks sibling repos/source includes – configure "PR review: environment" in `project.md` |
| Remote CI result "NOT RETRIEVABLE" | no fetch command or missing credentials – add a fetch command under "Checks" or report the result manually |
| Usage limits reached quickly | up to five agents run per work package – use smaller work packages, `light` reviews, or a larger plan |

---

## Repository structure

```
.claude-plugin/marketplace.json      marketplace "entwicklung-workflow"
plugins/dev-workflow/
  .claude-plugin/plugin.json         plugin manifest
  skills/
    workflow-setup/                  SKILL.md + templates/project.md
    feature-concept/                 SKILL.md + templates/concept.md, research.md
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
```
