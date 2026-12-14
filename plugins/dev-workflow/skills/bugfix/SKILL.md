---
name: bugfix
description: Process 3 – fixes a bug systematically in two sessions. The analysis records the symptom, reproduces it (host or hardware), finds and proves the root cause and writes the fix plan; it ends when the plan awaits the user's approval. The fix starts from the approved bug.md in a new session – regression test that fails before the fix, fix, then tests, local checks, requirements, documentation and an independent quality gate via agents, and the PR text. Continues a unit handed over by the context guard at the step its handoff names. Use when the user reports a bug, defect, crash, wrong behavior or regression, names a bug ticket, approves a fix plan, or asks to find out why something does not work and fix it – even if they do not say "bugfix". Not for new functionality (use feature-concept) or pure refactoring.
argument-hint: "<ticket id | short description> [approval of the fix plan]"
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

A bugfix runs as **two units**, each in a session of its own, cut at the user's
approval:

| Unit | Steps | Ends when |
|---|---|---|
| analysis | `preparation`, `symptom`, `reproduce`, `root cause`, `fix plan` (0–4) | root cause and fix plan await the user's approval |
| fix | `regression test`, `fix`, `checks`, `finish` (5–8) | fixed, gates passed, PR text written |

`/dev-workflow:bugfix <id>` picks the unit from the state of `bug.md` (step 0).
Everything a session needs is in `bug.md`, not in an earlier chat.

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

## Rules for every session

They hold whatever the invocation or `project.md` says:

- **One unit, then stop.** The fix never runs in the session that ran the
  analysis – not after an approval given there, not on "continue" or "fix it".
  A session ran the analysis if the handoff table has an `analysis` row with its
  id `${CLAUDE_SESSION_ID}`. When the unit has ended (section "End of the
  unit"), name the next command instead.
- **Build, tests and checks only through `dev-workflow:test-runner`** – the
  reproduction included. Never run a build, test, check or linter command
  yourself, nor a snippet that runs the code under test (`python -c`, a REPL, a
  scratch script) – not to reproduce, not for a single test, not to look at a
  failure. Write the reproduction as a test or script and have the test-runner
  run it, with a test filter if one test is enough: it returns only the result
  and the failures.
- **Long output into files.** Other commands with possibly long output (a full
  `git diff`, logs, `git bisect` runs) write to a file under `.workflow/runs/`,
  which you read selectively; `git status`, `git log --oneline` and
  `git diff --stat` are fine. Agents get paths and diff commands, not contents.
- **Handoff before waiting.** Before you ask the user something the unit waits on
  (approval of the fix plan, a reproduction or HW test result, a decision),
  write the handoff: in a headless session the question ends the session.

## When the context guard fires

The plugin's hook adds this line after a tool call once the session's context
reaches the threshold from `project.md`:
`Context <n> % (threshold <t> %): finish the current step, write the handoff, end the session.`
Then:

1. Finish the step you are in, but do not start the next one. If the step cannot
   be finished in the room left (e.g. `root cause` with hypotheses still open),
   stop at a consistent point inside it and write what is done into its section
   of `bug.md`.
2. Commit what the Git rules allow.
3. End the unit (section "End of the unit"); the status in the header stays,
   `Resume at` is the next step – or the current one if you stopped inside it.
4. End the session. Handing over is not a failure: a new session continues from
   the handoff. The line repeats on every tool call until then; keep wrapping up.

## Git rules

Those of `feature-implement`: fix branch per convention, commit messages in
English describing the content, corrections as new commits, never push, never
commit `.hwtest/` or `.workflow/runs/`, bug documents only if `project.md` says
so. A reproduction or regression test that fails stays uncommitted until the fix
makes it pass (no commit with a failing test unless `project.md` allows it); the
handoff lists it as uncommitted.

## 0. Preparation (`preparation`)

1. Read `.workflow/project.md` (missing → skill `workflow-setup`), including the
   section "Sessions".
2. Bug id: ticket id if there is one, otherwise a short kebab-case name. Bug
   folder: `<bug documents location>/<bug-id>/` (default `docs/bugs/<bug-id>/`).
3. Pick the unit from `bug.md`:
   - **No `bug.md`:** a new analysis (step 0.4).
   - **Status `reported`, `reproduced`, `not reproducible`, `root cause found`:**
     the analysis, resumed (step 0.5).
   - **`awaiting approval`:** the fix plan waits for the user.
     - The invocation approves it (e.g. "approved", "plan approved, option B") →
       record the approval (below), then the fix (step 0.5) – unless this
       session ran the analysis: then end the unit.
     - Otherwise summarize root cause (with evidence) and fix plan from
       `bug.md` and ask for approval; the handoff already says what is open.
       An approval in the answer is recorded the same way.
   - **`fix approved`:** the fix, resumed (step 0.5).
   - **`fixed`:** say so and point to the PR review; change nothing, stop.
   - **`blocked`:** go on only if the invocation answers the handoff's open
     decisions; otherwise name them and stop.

   **Record an approval:** in "Fix plan" set `Approved by user: <date>` with the
   chosen option and the decisions on similar places and requirement changes;
   status `fix approved`, `Resume at: regression test`, `Open decisions: none`;
   a Log line saying where it was given (answer in or invocation of which
   session). If the approval leaves a decision of the plan open (several options
   and none recommended, similar places, a requirement change), ask for exactly
   that.
4. **New analysis:**
   1. Read the ticket read-only with the ticket CLI from `project.md` if
      available; otherwise take the description from the user.
   2. Create `bug.md` from `templates/bug.md`, status `reported`.
   3. Fix branch per Git rules; the working directory must be clean, unrelated
      uncommitted changes → ask. Record the **start commit**
      (`git rev-parse HEAD`): all checks of the fix see
      `git diff <start-commit>..HEAD`.
   4. Add an `analysis` row for `${CLAUDE_SESSION_ID}` to the handoff table.
5. **Resume** a unit – do not restart it:
   - Take `Resume at`, end commit and open decisions from the handoff; the start
     commit stays.
   - Check the state with `git log --oneline <start-commit>..HEAD` and
     `git status`. Uncommitted changes belong to the bug if the handoff lists
     them or Claude does not commit; other changes → ask.
   - An open decision the user has not answered (in the invocation or in
     `bug.md`) → ask; never decide it yourself.
   - Add a row for `${CLAUDE_SESSION_ID}` (`analysis` or `fix`) to the handoff
     table and continue at the step in `Resume at`. Steps before it are
     finished – their results are in `bug.md`; do not repeat them.

**Keep the handoff current:** when a step is finished, write its result into its
section of `bug.md`, set the status it reaches and move `Resume at` to the next
step. Then even a session that ends unexpectedly can be continued.

## 1. Record the symptom (`symptom`)

Fill in "Symptom": observed vs. expected, environment (HW revision, SW version,
build configuration), frequency, since when. Ask the user only for what the
ticket or report does not say. Vague reports ("sometimes hangs") need concrete
questions: what exactly, how often, under which conditions, what changed recently.

## 2. Reproduce (`reproduce`)

Reproduce before analyzing – otherwise you cannot know whether the fix works.

- **Host:** write a minimal unit test or a small reproduction that shows the bug
  (this often becomes the regression test) and have `dev-workflow:test-runner`
  run it.
- **Hardware:** write the reproduction steps (and test code, if needed) under
  `<HW test location>/bugs/<bug-id>/` with a README following the
  `feature-implement` HW test template. The user flashes and runs it, or an
  automated HW test command from `project.md` via `dev-workflow:test-runner`.
  Write the handoff (open decision: reproduction result), then wait.

Log result and evidence under "Reproduction"; status `reproduced`.

**Not reproducible:** status `not reproducible`; write the handoff and ask the
user. Present what is missing, your current hypotheses and concrete diagnostic
measures (additional logging, assertions, trace points, measurements with scope
or logic analyzer, different build configuration, stress conditions). The user
decides how to continue. Temporary instrumentation goes into `.hwtest/` or is
removed again – it is not part of the fix.

## 3. Find the root cause (`root cause`)

Work with explicit hypotheses in the "Analysis" table – each with evidence for
and against. Do not stop at the first plausible explanation; confirm it.

Means, depending on the bug:
- Read the code path from trigger to symptom; check error paths, concurrency
  (ISR vs. main loop, threads), timing, resource limits, integer ranges,
  initialization order.
- `git log` / `git blame` on the affected code; if a version is known to work,
  narrow down with `git bisect` (the test-runner runs the repro test at each
  step; on hardware the user runs it).
- Logs, traces, measurements provided by the user.
- Hardware behavior or errata unclear → agent `dev-workflow:hw-researcher` with
  precise questions, target `research.md` in the bug folder.
- Code research in unfamiliar areas → Explore agent.

The root cause is found when you can explain the mechanism from trigger to
symptom and the evidence supports it (ideally: the repro test fails exactly
because of it). Search for the **same pattern elsewhere** in the code and note
the places. Status `root cause found`.

If the analysis shows that the "bug" is actually missing functionality or a
design problem that needs larger changes, write the handoff (open decision:
switch to the feature workflow?) and suggest `feature-concept` to the user.

## 4. Fix plan (`fix plan`) – end of the analysis

Write the "Fix plan": options (minimal vs. proper fix, with trade-offs), the
recommended one, changed places, how to handle similar places, impact on
requirements and documentation, risk/side effects, regression test.

The analysis ends here: status `awaiting approval`, `Resume at: regression test`,
open decision: approval of root cause and fix plan, plus what the user decides
about similar places and requirement changes. End the unit (section "End of the
unit"); its report presents root cause (with evidence) and fix plan and asks for
the approval.

- **Approval in this session** (the user answers here) → record it (step 0.3)
  and update the handoff: next command `/dev-workflow:bugfix <id>` for a new
  session. Then stop – the fix does not start here.
- **Changes to the plan** → revise it, present it again.

## 5. Regression test first (`regression test`)

The first step of the fix, in a session that did not run the analysis. Before
changing production code, write the regression test according to the plan and
have `dev-workflow:test-runner` run it: it must **fail**, and for the reason
found in the root cause. Log the failing output in "Verification". A test that
passes before the fix proves nothing – rework it.

- Unit test in the project's test location and framework (the bug becomes a
  permanent test case).
- HW-only bug: the HW test from step 2, extended to a clear pass/fail criterion.
- Not testable at all: write down why; the quality gate will judge the reason.

## 6. Fix (`fix`)

- Implement the approved plan – no more. Anything else you notice goes into the
  log or open points, not into the fix.
- Update documentation alongside if the plan says so.
- Have build, the **full** test suite and local checks run by the
  `dev-workflow:test-runner` (base commit = start commit). The regression test
  must now pass, nothing else may break.
- HW bug: the user runs the HW test again on the fixed state; write the handoff
  (open decision: HW test result) before asking, then log the result.
- Commit (test and fix together, or separately – but no commit with a failing
  test on the branch unless `project.md` allows it), message describes the
  content, e.g. `uart: fix lost bytes when DMA half-transfer IRQ races with RX timeout`.

## 7. Checks (`checks`)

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
yourself; after a second failed gate – attempts count across sessions, see
"Verification" – stop with status `blocked`.

## 8. Finish and PR (`finish`)

1. Check the definition of done point by point; update "Verification".
2. Pending external updates: at least the ticket (root cause and fix summary for
   the user to enter), plus requirement sources or external documents if
   affected. They stay open until the user confirms.
3. Draft the PR description in English as `pr-description.md` in the bug folder:
   symptom, root cause, fix, regression test, evidence, risk, pending external
   updates.
4. Status `fixed`; end the unit.

## End of the unit

Every unit ends like this – plan awaiting approval, approval recorded, fixed,
blocked, waiting for the user, handed over by the guard, or stopped on an error:

1. **Peak context:** read `.workflow/runs/context-${CLAUDE_SESSION_ID}.txt`. Line 1
   is `peak=<tokens> window=<tokens> percent=<n>`, a line `compacted` follows
   after an auto compaction. No file → `peak unknown` (the hook needs Python 3.10+).
2. **Handoff** in `bug.md`:
   - Status in the header
   - Resume at: the step to continue, `–` when fixed
   - End commit: `git rev-parse HEAD` before the `bug.md` commit, plus
     uncommitted bug changes (Git rules)
   - Open decisions: what only the user can decide, or `none`
   - Next command: see below
   - This session's row: Context peak `<tokens> of <window> (<n> %)`, Ended
     `handed over` if the guard fired, `compacted` if the peak file says so,
     else how the unit ended (`awaiting approval`, `fix approved`, `fixed`,
     `waiting for user`, `blocked`)
3. **Log** line in `bug.md`: what happened, decisions.
4. **Commit** according to the Git rules (`bug.md` only if bug documents are
   committed).
5. **Report** to the user, briefly:
   - analysis: symptom, reproduction, root cause with evidence, fix plan with
     the recommended option, and what the user has to approve or decide
   - fix: root cause, fix, evidence (regression test before/after, HW result),
     check results and quality gate, open points (pending external updates),
     path of `pr-description.md`
   - context peak, and for a handover the step the next session resumes at
   - the next command
6. **Stop.** The session ends here.

| The unit ended with | Next command |
|---|---|
| `awaiting approval` | the user approves root cause and fix plan and decides what it leaves open, then `/dev-workflow:bugfix <id> approved` (a new session; add the option and decisions if needed); questions about the plan: `claude --resume ${CLAUDE_SESSION_ID}` |
| approval recorded in this session | `/dev-workflow:bugfix <id>` (a new session) |
| handed over by the guard | `/dev-workflow:bugfix <id>` – it resumes at the step in the handoff |
| waiting for the user, `not reproducible`, `blocked` | what the user has to do or decide, then `claude --resume ${CLAUDE_SESSION_ID}` (this session) or `/dev-workflow:bugfix <id>` (a new one) |
| `fixed` | push and PR creation with the platform CLI from `project.md` (the user runs them), then `/dev-workflow:pr-review <PR>` (entry A) – if a check in `project.md` runs `remote` or `both`, once CI has run on the head commit; without remote CI the review has the `test-runner` check the head commit instead |
