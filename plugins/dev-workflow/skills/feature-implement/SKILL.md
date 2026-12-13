---
name: feature-implement
description: Phase 2 of the feature workflow – implements the work packages (WP) of an approved concept.md one by one, commits sensibly, writes the documentation alongside, tests and analyzes, has each WP checked against concept, requirements and documentation and released by an independent quality gate before the next WP starts; at the end the pull request is prepared. Use when a designed feature is to be implemented, a work package implemented or "the next WP" worked on, or when the user asks about a feature's progress.
argument-hint: "<feature-name> [WP-x | all]"
---

# Implement feature (process 1, phase 2)

> Commands, paths and tools in this skill are defaults only. What
> `.workflow/project.md` says – including "Project-specific rules" – takes
> precedence. Only the process is fixed.
>
> **Languages:** talk to the user in the conversation language from `project.md`
> (default: German). Write everything else in English – documents, code, code
> comments, commit messages, PR texts, review reports.

A work package is only **done** when all six points are met:

1. **Implemented** – all acceptance criteria of the WP are met and the
   documentation planned for this WP is written.
2. **Tests and checks passed** – tests according to the WP's test type, local
   checks (static analysis, linters, warnings) without new blocking findings.
3. **Concept-conformant** – `dev-workflow:concept-reviewer` reports no open deviations.
4. **Requirements respected** – `dev-workflow:requirements-checker` reports no
   violation; necessary requirement changes have been decided by the user and
   carried through.
5. **Documentation correct** – `dev-workflow:doc-checker` reports no incorrect or
   missing documentation; external documents to update are tracked. Only if the
   project has documentation (`project.md`); otherwise this point is dropped.
6. **Quality gate passed** – `dev-workflow:quality-gate` has independently
   confirmed that implementation, concept and test setup are sensible and robust.

Only then does the next WP start – automatically or after confirmation,
depending on `project.md`.

The review agents have separate questions so none of them checks too much at
once: concept check "does it match the concept?", requirements check "is a
requirement violated or does one need to change?", documentation check "does
the documentation say what the code does?", quality gate "is it good, and do the
tests prove it?". All run with a fresh context so your own code is not
waved through by yourself.

The value of this workflow is that "done" is reliable. So never report a WP as
done if a point is missing – not even "except for minor things". Then it is
`in progress` or `blocked`, with a clear statement of what is missing.

## Git rules

Apply if the project is a Git repo and `project.md` allows commits by Claude.
Otherwise:
- **The user commits:** reviews see `git diff <start-commit>` (including
  uncommitted changes) plus new files from `git status --porcelain`. Suggest
  commit content and message when an intermediate state makes sense.
- **No Git:** list of changed and new files instead of a diff.

Rules:

- **Branch:** feature branch according to the convention in `project.md`. If the
  user is on the base branch, create the feature branch locally.
- **Commits:** several per WP are welcome if they are logically separate steps
  (e.g. interface, implementation, tests, fix from review). Each commit should
  build on its own. Corrections after reviews as new commits, not via
  amend/rebase – so it stays traceable what was reviewed.
- **The commit message describes the content**, not the workflow: what changes
  and why, in English and in the style from `project.md`. No WP numbers or
  workflow terms as content.
  - good: `uart: receive via DMA with ring buffer and timeout detection`
  - bad: `WP-3 implemented`, `fix review findings`
- **Never commit:** `.hwtest/`, build artifacts, credentials. Feature documents
  only if `project.md` says so.
- **Never push.** When a push makes sense (backup, remote CI should run, PR),
  suggest the command to the user, e.g. `git push -u origin <branch>`. They run
  it themselves.

## 0. Preparation

1. Read `.workflow/project.md` (missing → skill `workflow-setup`).
2. Read `concept.md` and `progress.md` in the feature folder. If the concept is
   not `approved`, stop and refer to `feature-concept`.
3. If `progress.md` is missing, create it from `templates/progress.md`.
4. Pick the WP: the one given, otherwise the first `open` one whose dependencies
   are `done`. With `all`: work through them in order, following the
   continuation rule from step 5.
5. Read `research.md` only in the sections relevant to the WP.
6. Check the branch (Git rules). The working directory must be clean; if there
   are unrelated uncommitted changes, ask the user instead of taking them along.
7. Record the **start commit** (`git rev-parse HEAD`) in the WP's log in
   `progress.md`. All reviews see exactly `git diff <start-commit>..HEAD` – so
   commit before the reviews (without commits by Claude: see Git rules).
8. Set the WP's status to `in progress`.

## 1. Implement

- Follow the concept: interfaces, error handling, hardware boundary.
- Follow the project conventions (`project.md`, CLAUDE.md, linter configs,
  applicable convention skills of the project).
- Stay within the WP's scope. Anything you notice outside of it goes into
  `progress.md` under "Open / notes" instead of being changed on the side.
- **Write the documentation alongside the code**, in the same WP – as planned in
  the WP's "Documentation" field, and wherever else the change affects
  documented behavior. In-code API docs together with the code; other documents
  in the same or a separate commit. Documentation that only gets written at the
  end is usually incomplete or wrong.
- Commit at logical intermediate states (Git rules).
- **If the concept turns out to be wrong or incomplete**, do not silently
  deviate: stop, propose the necessary change to the user, after approval update
  `concept.md` and record it in the change log. Check whether a **requirement**
  is affected (see step 3).

## 2. Tests and checks

### Test type `unit`
- Write tests for the acceptance criteria (including error cases), in the test
  folder and framework from `project.md`. Mock hardware via the interface defined
  in the concept.
- Have build, tests and local checks run by the agent `dev-workflow:test-runner`
  (commands from `project.md`, base commit = start commit for comparing check
  findings). It reports only failures and new findings.
- On failures: fix the cause, run again. After three unsuccessful rounds stop and
  report to the user instead of guessing further. Do not weaken or disable tests
  and do not suppress check findings to get green – a suppression only with a
  justification in the code and a note to the user.

### Test type `hw`
Flashing is always done by the user. Hardware test code does not stay in the project.
- Create the test under `<HW test location>/<feature>/<WP>/` (default `.hwtest/`,
  gitignored), with a README following `templates/hwtest-readme.md`: setup,
  build, flash, run, **expected result = passed**. The test must be repeatable by
  hand.
- If `project.md` has an automated HW test command, you may start it via
  `dev-workflow:test-runner`.
- Otherwise: build what is possible without hardware and ask the user to flash,
  run and report the result. Wait for their answer – an HW test only counts as
  passed once the result is in.
- Log result and observation in `progress.md`.
- If the WP changed production code only for the test (debug output, test
  hooks), remove it again unless the concept intends it.

### Test type `none`
No tests; build and local checks still run via the `test-runner`.

### Remote checks (e.g. Jenkins)
Only run after a push by the user and therefore belong to the PR (step 6 and
skill `pr-review`), not to the DoD of a single WP. If the user has pushed in
between and a fetch command is configured, the `test-runner` may read the
result; treat new blocking findings like test failures.

## 3. Check concept, requirements and documentation

Commit first (or diff according to the Git rules), then call **these agents in
parallel** (all read-only):

- `dev-workflow:concept-reviewer`: path to `concept.md`, WP id,
  `git diff <start-commit>..HEAD`, test location or HW test README.
- `dev-workflow:requirements-checker`, mode `wp`: paths to `concept.md` and
  `progress.md`, WP id, the same diff command.
- `dev-workflow:doc-checker`, mode `wp` – only if the project has documentation:
  WP id, the same diff command, path to `concept.md`, result of the
  documentation build/check from the `test-runner` if configured.

Results:
- **Deviations from the concept** → fix (new commit) and check again. If a
  deviation is intentional and better than the concept: present it to the user;
  after approval update `concept.md` + change log.
- **Requirement violated** → fix like a test failure.
- **Requirement change needed** → always the user's decision. Present the
  proposal. After approval:
  1. Update the requirements table (status `changed`/`dropped`, id stays).
  2. Change log entry (old and new wording, reason).
  3. If the requirement comes from an external source (ticket, specification,
     customer): add an entry to "Pending external updates" in `progress.md`.
     It stays open until the user confirms the source was updated, and appears
     in the report of every following WP and in the PR description – so it does
     not get lost.
  4. Check whether WPs already done are affected by the change; if so, tell the user.
- **No formal requirements** → no finding, continue.
- **Documentation incorrect, incomplete or stale** → fix (new commit) and check
  again. Documentation that contradicts the code counts like a failed test.
- **External documents to update** → add them to "Pending external updates" in
  `progress.md`; the user updates them by hand and confirms.

After code changes resulting from the reviews, run tests and checks again.

## 4. Quality gate

Only once points 1–5 of the definition of done are met, call the agent
`dev-workflow:quality-gate` with scope `WP`. It deliberately does not get your
assessment, only the facts:
- paths to `concept.md`, `progress.md`, `.workflow/project.md` and the WP id
- `git diff <start-commit>..HEAD` (or file list)
- results of tests/checks, concept check, requirements check and documentation
  check, path to the HW test if applicable

Result:
- **PASSED** → continue with step 5. Record notes in `progress.md`.
- **FAILED** → work through every blocker:
  - Implementation or test blocker: fix, rerun tests/checks, step 3 again, then
    the quality gate again.
  - Concept or requirement blocker: present to the user – always their
    decision. Then carry it through as in step 3.
  - If you think a blocker is unjustified, do not overrule it yourself; present
    it to the user with your reasoning. The gate must not be overruled by the
    party it checks.
- If a WP fails the gate a **second** time: stop, status `blocked`, report the
  open blockers to the user – regardless of whether work should continue
  automatically.

## 5. Finish and continue

1. Check the definition of done point by point. Everything committed?
2. Update `progress.md`: table and log entry (commits, tests, checks, review
   results, documentation, pending external updates).
3. Short report to the user:
   - what was implemented (commits with short description)
   - documentation updated (files)
   - tests and checks (unit: count; HW: result + where the test is)
   - concept check, requirements, documentation check, quality gate (including
     notes, risk for following WPs)
   - open points, especially pending external updates (requirement sources,
     external documents)
   - if useful: suggested push command
4. Continue according to `project.md` ("After each work package"):
   - **confirmation** (default): wait for the user before the next WP starts.
   - **automatic**: continue directly with the next WP – but only if the quality
     gate PASSED, reports no risk for following WPs and no requirement change is
     awaiting a decision. Otherwise stop and ask. A WP with test type `hw` waits
     for the user's result anyway.
   If the user said something else when invoking (e.g. "all without asking"),
   that applies for this run.

## 6. Feature done → prepare the pull request

Once all WPs are done:

1. Run `dev-workflow:requirements-checker` in mode `pr` over the whole branch
   (`git diff <merge-base>..HEAD`, merge base with the base branch from
   `project.md`) – this yields the traceability requirement → WP → evidence.
2. Draft the PR description in English and store it in the feature folder as
   `pr-description.md`: purpose, main changes, documentation changes,
   requirements matrix (or "no formal requirements"), test evidence (unit, HW
   logs), checks, open points, pending external updates (requirement sources,
   external documents).
3. Suggest the commands to the user – they run them:
   - push, e.g. `git push -u origin <branch>`
   - create the PR with the platform CLI from `project.md`, e.g.
     `gh pr create --title "<title>" --body-file <feature folder>/pr-description.md`
4. Point to the **PR review** process (`/dev-workflow:pr-review <PR>`): it runs
   once the PR exists and CI has run on the head commit, and checks the feature
   as a whole including CI result and HW regression.
