# Development workflow

Skills and agents for Claude Code that model my development processes.
Everything is independent of programming language and tooling: whatever is
project-specific (build, tests, local/remote checks, hardware tests, Git
conventions, locations) lives per project in `.workflow/project.md`.

## Structure

```
.claude-plugin/marketplace.json      local marketplace (for installation)
plugins/dev-workflow/
  skills/
    workflow-setup/                  creates .workflow/project.md in the project
    feature-concept/                 process 1, phase 1: requirements, research (optional), concept
    feature-implement/               process 1, phase 2: implement work packages, prepare PR
    pr-review/                       process 2: review a PR (own feature/bugfix or colleague request)
    bugfix/                          process 3: reproduce, prove root cause, regression test, fix
  agents/
    concept-reviewer.md              does it match the concept?                     (each WP, PR with concept)
    requirements-checker.md          requirements covered / violated / to change?   (concept, each WP, PR)
    doc-checker.md                   documentation complete and matching the code?  (each WP, PR – if the project has docs)
    quality-gate.md                  sensibly implemented? meaningful tests?        (end of each WP, bugfix, PR)
    test-runner.md                   build, tests, local checks + read remote result (whenever building/testing)
    hw-researcher.md                 understand datasheets/hardware                 (only when needed)
```

## Process 1 – implement a feature

```
/feature-concept <name>
  ├─ clarify requirements → REQ ids (or deliberately "no formal requirements")
  ├─ decide on research: none | code (Explore) | hardware (hw-researcher)
  ├─ concept.md: architecture, documentation impact, WPs with REQ mapping,
  │    acceptance criteria, test type, documentation per WP
  ├─ requirements-checker (concept): everything covered, testable, consistent?
  └─ APPROVAL by me
/feature-implement <name> [WP-x | all]
  ├─ feature branch, remember start commit
  ├─ implement WP + write documentation alongside, commits named by content
  ├─ test-runner: build, tests (unit), local checks – only new findings count
  │    hw → .hwtest/, I flash/run, result into the log
  ├─ in parallel: concept-reviewer + requirements-checker (wp) + doc-checker (wp)
  │    change a requirement? → I decide; table, change log
  │    external sources/documents → "pending external updates" until I confirm
  ├─ quality-gate (WP)   failed → back, 2nd failure → blocked
  └─ DoD met → progress.md, report, suggested push command
        → next WP: after confirmation or automatically (per project.md)
  End: requirements-checker (pr), pr-description.md, commands for push + PR
```

## Process 2 – PR review

Two entry points: **A** own feature (after I pushed and opened the PR) · **B** review request from a colleague

```
/pr-review <PR | branch> [light | standard | full]
  ├─ read PR data, merge base, detect re-review (.workflow/reviews/)
  ├─ fetch CI result (e.g. Jenkins) for the head commit
  ├─ depth: A → full · B → proposal, I confirm
  │    light:    quality-gate (read only) + CI
  │    standard: + review environment per project.md, test-runner, requirements-checker, doc-checker
  │    full:     + concept-reviewer (all), gate re-runs tests, HW regression/evidence
  ├─ one report → .workflow/reviews/<PR>.md with recommendation
  ├─ A: show findings → I select → fix commits → push command → re-review
  └─ B: comments as text to copy (English); approve/merge is up to me
```

## Process 3 – bugfix

```
/bugfix <ticket | description>
  ├─ bug.md: symptom (observed vs. expected, environment, frequency)
  ├─ reproduce: host (unit test) or hardware (.hwtest/bugs/<id>/, I flash/run)
  │    not reproducible → stop: missing info, hypotheses, diagnostic proposals → I decide
  ├─ root cause: hypotheses with evidence (code, git bisect, logs, measurements,
  │    hw-researcher for errata) → mechanism trigger → symptom; same pattern elsewhere?
  ├─ fix plan (minimal vs. proper, similar places, REQ/doc impact, risk)
  ├─ APPROVAL by me (root cause + plan)
  ├─ regression test first: must FAIL for the found reason
  ├─ fix → regression test passes, full suite + local checks (test-runner); HW: I re-run
  ├─ in parallel: requirements-checker (fix) + doc-checker (fix), if applicable
  ├─ quality-gate (FIX): root cause really fixed, not just the symptom?
  └─ pr-description.md, ticket update as pending external update, push/PR commands → pr-review (A)
```

## Ground rules

- **Only the process is fixed.** All commands, paths, tools and locations in
  skills and agents are defaults; `.workflow/project.md` takes precedence.
  Deviations and additions go into "Project-specific rules" there – the skills
  themselves stay the same for all projects.
- **Languages:** the conversation with me is in German; everything else –
  documents, code, code comments, commit messages, PR texts, review reports – is
  in English.
- Claude **never flashes** and **never pushes** – commands are suggested.
- Concept and requirement changes are always my decision.
- Review agents run with a fresh context and do not overrule each other;
  objections against a gate come to me.
- Commit messages describe the content, not the work package.
- Credentials (e.g. Jenkins) never in files, only via environment variables.

## Files in the target project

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

Because every phase stores its result in files, each phase can be started in a
new session (or by an orchestrator such as Orca).

## Installation

In Claude Code (terminal):

```
/plugin marketplace add "C:\Users\lauer\Programming\Entwicklung Workflow"
/plugin install dev-workflow@entwicklung-workflow
```

To try it without installing:

```
claude --plugin-dir "C:\Users\lauer\Programming\Entwicklung Workflow\plugins\dev-workflow"
```

Then invoke e.g. `/dev-workflow:feature-concept uart-dma` or `/dev-workflow:pr-review 123`.
