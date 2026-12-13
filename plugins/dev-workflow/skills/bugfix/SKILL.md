---
name: bugfix
description: Process 3 – fixes a bug systematically – record the symptom, reproduce it (host or hardware), find and prove the root cause, get the fix plan approved by the user, write a regression test that fails before the fix, fix, then check with tests, local checks, requirements, documentation and an independent quality gate; finally prepare the PR. Use when the user reports a bug, defect, crash, wrong behavior or regression, names a bug ticket, or asks to find out why something does not work and fix it – even if they do not say "bugfix". Not for new functionality (use feature-concept) or pure refactoring.
argument-hint: "<ticket id | short description>"
---

# Bugfix (process 3)

> Commands, paths and tools in this skill are defaults only. What
> `.workflow/project.md` says – including "Project-specific rules" – takes
> precedence. Only the process is fixed.
>
> **Languages:** talk to the user in the conversation language from `project.md`
> (default: German). Write everything else in English – documents, code, code
> comments, commit messages, PR texts, review reports.

Most of the work in a bugfix is finding the **root cause**, not writing the fix.
A fix for the symptom makes the bug come back elsewhere or later. So this
process separates three things strictly: what is observed (symptom), why it
happens (root cause, with evidence) and what is changed (fix).

A bugfix is only **done** when all points are met:

1. **Root cause proven and approved** – documented with evidence in `bug.md`;
   the user approved root cause and fix plan.
2. **Regression test** – fails before the fix and passes after it. If the bug is
   not testable that way: a repeatable HW test in `.hwtest/` with a logged
   result, or a written justification why no test is possible.
3. **Fixed as planned** – full test suite and local checks pass without new
   blocking findings.
4. **Requirements and documentation** – `dev-workflow:requirements-checker` (if
   the affected area has requirements) reports no violation;
   `dev-workflow:doc-checker` (if the project has documentation) reports no
   incorrect or missing documentation.
5. **Quality gate passed** – `dev-workflow:quality-gate` with scope `FIX`.

Never report a bug as fixed if a point is missing.

## 0. Preparation

1. Read `.workflow/project.md` (missing → skill `workflow-setup`).
2. Bug id: ticket id if there is one, otherwise a short kebab-case name. Read the
   ticket read-only with the ticket CLI from `project.md` if available;
   otherwise take the description from the user.
3. Bug folder: `<bug documents location>/<bug-id>/` (default
   `docs/bugs/<bug-id>/`). If a `bug.md` exists there, continue from its state.
   Otherwise create it from `templates/bug.md`.
4. Branch and commits follow the Git rules of `feature-implement` (fix branch per
   convention, commit messages in English describing the content, never push).
   Record the start commit in `bug.md`.

## 1. Record the symptom

Fill in "Symptom": observed vs. expected, environment (HW revision, SW version,
build configuration), frequency, since when. Ask the user only for what the
ticket or report does not say. Vague reports ("sometimes hangs") need concrete
questions: what exactly, how often, under which conditions, what changed recently.

## 2. Reproduce

Reproduce before analyzing – otherwise you cannot know whether the fix works.

- **Host:** write a minimal unit test or a small reproduction that shows the bug
  (this often becomes the regression test).
- **Hardware:** write the reproduction steps (and test code, if needed) under
  `<HW test location>/bugs/<bug-id>/` with a README following the
  `feature-implement` HW test template. The user flashes and runs it, or an
  automated HW test command from `project.md` via `dev-workflow:test-runner`.
  Wait for the result.

Log result and evidence under "Reproduction".

**Not reproducible:** stop and ask the user. Present what is missing, your
current hypotheses and concrete diagnostic measures (additional logging,
assertions, trace points, measurements with scope or logic analyzer, different
build configuration, stress conditions). The user decides how to continue.
Temporary instrumentation goes into `.hwtest/` or is removed again – it is not
part of the fix.

## 3. Find the root cause

Work with explicit hypotheses in the "Analysis" table – each with evidence for
and against. Do not stop at the first plausible explanation; confirm it.

Means, depending on the bug:
- Read the code path from trigger to symptom; check error paths, concurrency
  (ISR vs. main loop, threads), timing, resource limits, integer ranges,
  initialization order.
- `git log` / `git blame` on the affected code; if a version is known to work,
  narrow down with `git bisect` (with the repro test; on hardware the user runs
  each step).
- Logs, traces, measurements provided by the user.
- Hardware behavior or errata unclear → agent `dev-workflow:hw-researcher` with
  precise questions, target `research.md` in the bug folder.
- Code research in unfamiliar areas → Explore agent.

The root cause is found when you can explain the mechanism from trigger to
symptom and the evidence supports it (ideally: the repro test fails exactly
because of it). Search for the **same pattern elsewhere** in the code and note
the places.

If the analysis shows that the "bug" is actually missing functionality or a
design problem that needs larger changes, tell the user and suggest switching to
the feature workflow (`feature-concept`).

## 4. Fix plan – approval by the user

Write the "Fix plan": options (minimal vs. proper fix, with trade-offs), the
recommended one, changed places, how to handle similar places, impact on
requirements and documentation, risk/side effects, regression test.

Present root cause (with evidence) and fix plan to the user and **wait for
approval**. The user also decides about similar places (fix too, or out of
scope) and about requirement changes. Record the approval date in `bug.md`.

## 5. Regression test first

Before changing production code, write the regression test according to the plan
and run it via `dev-workflow:test-runner`: it must **fail**, and for the reason
found in the root cause. Log the failing output in "Verification". A test that
passes before the fix proves nothing – rework it.

- Unit test in the project's test location and framework (the bug becomes a
  permanent test case).
- HW-only bug: the HW test from step 2, extended to a clear pass/fail criterion.
- Not testable at all: write down why; the quality gate will judge the reason.

## 6. Fix

- Implement the approved plan – no more. Anything else you notice goes into the
  log or open points, not into the fix.
- Update documentation alongside if the plan says so.
- Have build, the **full** test suite and local checks run by the
  `dev-workflow:test-runner` (base commit = start commit). The regression test
  must now pass, nothing else may break.
- HW bug: the user runs the HW test again on the fixed state; log the result.
- Commit (test and fix together, or separately – but no commit with a failing
  test on the branch unless `project.md` allows it), message describes the
  content, e.g. `uart: fix lost bytes when DMA half-transfer IRQ races with RX timeout`.

## 7. Checks

In parallel (all read-only), with `git diff <start-commit>..HEAD`:
- `dev-workflow:requirements-checker`, mode `fix` – only if the affected area has
  requirements (concept of the feature): path to that `concept.md` and to `bug.md`.
- `dev-workflow:doc-checker`, mode `fix` – only if the project has documentation:
  path to `bug.md`.

Then `dev-workflow:quality-gate` with scope `FIX`: paths to `bug.md` and
`project.md`, diff, results of tests/checks, requirements and documentation
checks, regression test output before and after, HW test result if any.

Handle results as in `feature-implement`: fix and re-check; requirement changes
and concept questions are the user's decision; do not overrule the gate
yourself; after a second failed gate stop with status `blocked`.

## 8. Finish and PR

1. Check the definition of done point by point; update `bug.md` (status
   `fixed`, verification, log).
2. Pending external updates: at least the ticket (root cause and fix summary for
   the user to enter), plus requirement sources or external documents if
   affected. They stay open until the user confirms.
3. Short report to the user: root cause, fix, evidence (regression test before/
   after, HW result), check results, open points.
4. Draft the PR description in English as `pr-description.md` in the bug folder:
   symptom, root cause, fix, regression test, evidence, risk, pending external
   updates.
5. Suggest the commands – the user runs them: push, PR creation with the
   platform CLI from `project.md`.
6. Point to the PR review (`/dev-workflow:pr-review <PR>`), entry A, once CI has
   run on the head commit.
