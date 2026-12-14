---
name: feature-implement
description: Phase 2 of the feature workflow – implements one work package (WP) of an approved concept.md per session, or the finish unit that prepares the pull request once all WPs are done; continues a WP handed over by the context guard at the step its handoff names. Writes the documentation alongside, commits sensibly, has build, tests and checks run by the test-runner, has the WP checked against concept, requirements and documentation and released by an independent quality gate, then writes the handoff and names the next command. Use when a designed feature is to be implemented, a work package implemented, "the next WP" or a handed-over WP worked on, the pull request of a finished feature prepared, or when the user asks about a feature's progress.
argument-hint: "<feature-name> [WP-x | finish]"
---

# Implement feature (process 1, phase 2)

> Commands, paths and tools in this skill are defaults only. What
> `.workflow/project.md` says – including "Project-specific rules" – takes
> precedence. Only the process is fixed.
>
> **Languages:** talk to the user in the conversation language from `project.md`
> (default: German). Write everything else in English – documents, code, code
> comments, commit messages, PR texts, review reports.

A session runs exactly **one unit**: one work package (WP), or the unit `finish`
that prepares the pull request once all WPs are done. The next unit runs in a
fresh session – chained by `/dev-workflow:feature-run <feature>` or started by
the user with the command this unit names at its end. Everything a session needs
is in `concept.md` and `progress.md`, not in an earlier chat.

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

The review agents have separate questions so none of them checks too much at
once: concept check "does it match the concept?", requirements check "is a
requirement violated or does one need to change?", documentation check "does
the documentation say what the code does?", quality gate "is it good, and do the
tests prove it?". All run with a fresh context so your own code is not
waved through by yourself.

The value of this workflow is that "done" is reliable. So never report a WP as
done if a point is missing – not even "except for minor things". Then it is
`in progress` or `blocked`, with a clear statement of what is missing.

## Rules for every session

They hold whatever the invocation or `project.md` says:

- **One unit, then stop.** When the unit has ended (section "End of the unit"),
  the session does nothing more: no next WP, no `finish` – also not on "all",
  "continue" or "After each work package: automatic" (that setting is applied by
  `feature-run`). Name the next command instead. If this session already ended a
  unit and is invoked again, do not start another one: name the command for a
  new session.
- **Build, tests and checks only through `dev-workflow:test-runner`.** Never run
  a build, test, check, linter, formatter or documentation build command
  yourself – not as a quick check, not for a single test, not to look at a
  failure, and not as a snippet that runs the code under test (`python -c`, a
  REPL, a scratch script). Every such run goes to the test-runner, with a test
  filter if one test is enough: their output would fill this session's context,
  the test-runner returns only the failures.
- **Long output into files.** Other commands with possibly long output (a full
  `git diff`, logs, generated files) write to a file under `.workflow/runs/`,
  which you read selectively; `git status`, `git log --oneline` and
  `git diff --stat` are fine. Agents get paths and diff commands, not contents.
- **Handoff before waiting.** Before you ask the user something the unit waits on
  (a decision, an HW test result, a blocker), write the handoff (status, step,
  open decision): in a headless session the question ends the session.

## When the context guard fires

The plugin's hook adds this line after a tool call once the session's context
reaches the threshold from `project.md`:
`Context <n> % (threshold <t> %): finish the current step, write the handoff, end the session.`
Then:

1. Finish the step you are in, but do not start the next one. If the step cannot
   be finished in the room left (e.g. `implement` with several acceptance
   criteria open), stop at a consistent point inside it.
2. Commit what the Git rules allow.
3. End the unit (section "End of the unit") with status `in progress` and
   `Resume at` set to the next step – or to the current one if you stopped
   inside it, with what of it is done and what is left under "Open / notes".
4. End the session. Handing over is not a failure: a new session continues from
   the handoff. The line repeats on every tool call until then; keep wrapping up.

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
- **Handing over:** commit what builds on its own. WP changes left uncommitted
  are listed in the handoff (`End commit: <sha> + uncommitted: <files>`).
- **Never commit:** `.hwtest/`, `.workflow/runs/`, build artifacts, credentials.
  Feature documents only if `project.md` says so.
- **Orchestrator log:** lines `feature-run` appended to it in `progress.md` are
  not unrelated changes; they go with the next `progress.md` commit.
- **Never push.** When a push makes sense (backup, remote CI should run, PR),
  suggest the command to the user, e.g. `git push -u origin <branch>`. They run
  it themselves.

## 0. Preparation (`preparation`)

1. Read `.workflow/project.md` (missing → skill `workflow-setup`), including the
   section "Sessions".
2. Read `concept.md` and `progress.md` in the feature folder. If the concept is
   not `approved`, stop and refer to `feature-concept`.
3. If `progress.md` is missing, create it from `templates/progress.md`.
4. Pick the unit:
   - **`all`:** answer that `all` was removed because every WP runs in a session
     of its own: `/dev-workflow:feature-run <feature>` runs the open WPs and
     `finish`, each in a fresh session; without it, run
     `/dev-workflow:feature-implement <feature>` once per WP. Change nothing, stop.
   - **Only a question about progress:** answer from `progress.md` (table,
     handoffs, pending external updates); change nothing.
   - **`WP-x`:** that WP. `done` → say so and stop. Dependencies not `done` →
     name them and stop. Another WP `in progress` → ask before starting this one.
   - **`finish`:** the unit `finish` (step 6). WPs not `done` → name them and stop.
   - **Nothing given:** the WP `in progress`; else the first `open` WP whose
     dependencies are `done`; else `finish` if all WPs are `done` and the Finish
     entry is not; else report the feature as finished. If only `blocked` WPs or
     WPs depending on them remain, name what they need and stop.
5. **Resume** a WP `in progress` (handed over or waiting for the user) or a
   `blocked` WP the user named – do not restart it:
   - Take start commit, `Resume at` and open decisions from its handoff. Keep
     the start commit; status `in progress`, Session `${CLAUDE_SESSION_ID}`.
   - Check the state with `git log --oneline <start-commit>..HEAD` and
     `git status`. Uncommitted changes belong to the WP if the handoff lists them
     or Claude does not commit; other changes → ask.
   - An open decision the user has not answered (in the invocation or in
     `progress.md`) → ask; never decide it yourself.
   - Read `research.md` only where the step needs it and continue at the step in
     `Resume at`. Steps before it are finished – their results are in the WP's
     "Result"; do not repeat them.
6. **New WP:**
   1. Read `research.md` only in the sections relevant to the WP.
   2. Check the branch (Git rules). The working directory must be clean; if there
      are unrelated uncommitted changes, ask the user instead of taking them along.
   3. Add the WP's log entry from the template and record the **start commit**
      (`git rev-parse HEAD`) in its handoff. All reviews see exactly
      `git diff <start-commit>..HEAD` – so commit before the reviews (without
      commits by Claude: see Git rules).
   4. Set the WP's status to `in progress` and its Session to `${CLAUDE_SESSION_ID}`.

**Keep the handoff current:** when a step is finished, write its result into the
WP's "Result" and set `Resume at` to the next step. Then even a session that ends
unexpectedly can be continued.

## 1. Implement (`implement`)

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

## 2. Tests and checks (`tests`)

### Test type `unit`
- Write tests for the acceptance criteria (including error cases), in the test
  folder and framework from `project.md`. Mock hardware via the interface defined
  in the concept.
- Have build, tests and local checks run by the agent `dev-workflow:test-runner`
  (commands from `project.md`, base commit = start commit for comparing check
  findings). It reports only failures and new findings.
- On failures: fix the cause, run again. After three unsuccessful rounds stop,
  set the WP `blocked` and report to the user instead of guessing further. Do
  not weaken or disable tests and do not suppress check findings to get green –
  a suppression only with a justification in the code and a note to the user.

### Test type `hw`
Flashing is always done by the user. Hardware test code does not stay in the project.
- Create the test under `<HW test location>/<feature>/<WP>/` (default `.hwtest/`,
  gitignored), with a README following `templates/hwtest-readme.md`: setup,
  build, flash, run, **expected result = passed**. The test must be repeatable by
  hand.
- If `project.md` has an automated HW test command, you may start it via
  `dev-workflow:test-runner`.
- Otherwise: build what is possible without hardware (through the test-runner),
  write the handoff (`Resume at: tests`, open decision: HW test result) and ask
  the user to flash, run and report the result. An HW test only counts as passed
  once the result is in.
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

## 3. Check concept, requirements and documentation (`reviews`)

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

## 4. Quality gate (`gate`)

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
- If a WP fails the gate a **second** time – attempts count across sessions, see
  the WP's "Result" – stop, status `blocked`, report the open blockers to the user.

## 5. Finish up the WP (`finish-up`)

1. Check the definition of done point by point. Everything committed?
2. Update the WP's "Result" in `progress.md`: commits, tests, checks, review
   results, documentation, pending external updates.
3. Set the WP's status to `done` and end the unit.

## End of the unit

Every unit ends like this – done, blocked, waiting for the user, handed over by
the guard, or stopped on an error:

1. **Peak context:** read `.workflow/runs/context-${CLAUDE_SESSION_ID}.txt`. Line 1
   is `peak=<tokens> window=<tokens> percent=<n>`, a line `compacted` follows
   after an auto compaction. No file → `peak unknown` (the hook needs Python 3.10+).
2. **Handoff** in the unit's log entry (the WP's, or "Finish"):
   - Status: `done`, `in progress` (handed over or waiting for the user) or `blocked`
   - Resume at: the step to continue, `–` when done
   - Start commit (WPs only); End commit: `git rev-parse HEAD` before the
     `progress.md` commit, plus uncommitted WP changes (Git rules)
   - Open decisions: what only the user can decide, or `none`
   - Sessions: one more entry for this session:
     `${CLAUDE_SESSION_ID}: peak <tokens> of <window> (<n> %), <how it ended>` –
     `handed over` if the guard fired, `compacted` if the peak file says so,
     else `ended`
   - Next command: see below
3. **Table row** (WPs only): status and the check columns, Session
   `${CLAUDE_SESSION_ID}`, Context peak = the highest `<n> %` of the WP's
   sessions, plus `handed over` or `compacted` if any of them was.
4. **Commit** according to the Git rules (`progress.md` only if feature documents
   are committed).
5. **Report** to the user, briefly (for `finish`: traceability result and the
   path of `pr-description.md`):
   - what was implemented (commits with short description)
   - documentation updated (files)
   - tests and checks (unit: count; HW: result + where the test is)
   - concept check, requirements, documentation check, quality gate (including
     notes, risk for following WPs)
   - open points, especially pending external updates (requirement sources,
     external documents)
   - context peak, and for a handover the step the next session resumes at
   - the next command; if useful, a push command
6. **Stop.** The session ends here.

Next command – `<run>` is `/dev-workflow:feature-run <feature>` if `Mode` in
"Sessions" is `orchestrated`, else `/dev-workflow:feature-implement <feature>`:

| The unit ended with | Next command |
|---|---|
| WP `done`, WPs left | `<run>` |
| WP `done`, all WPs `done` | `<run>`; manual: `/dev-workflow:feature-implement <feature> finish` |
| handed over by the guard | `<run>` – it picks the WP `in progress` first |
| waiting for the user, `blocked` | what the user has to do or decide, then `claude --resume ${CLAUDE_SESSION_ID}` (this session) or `/dev-workflow:feature-implement <feature> WP-x` (a new one) |
| Finish `done` | push and PR commands (step 6), then `/dev-workflow:pr-review <PR>` |

## 6. Unit `finish`: prepare the pull request

Runs in a session of its own once all WPs are `done`; its state is the "Finish"
entry in the log of `progress.md` (template). Steps: `traceability`,
`pr-description`.

1. Add the "Finish" entry if it is missing, status `in progress`. A Finish entry
   `in progress` continues at its `Resume at`.
2. `traceability`: run `dev-workflow:requirements-checker` in mode `pr` over the
   whole branch (`git diff <merge-base>..HEAD`, merge base with the base branch
   from `project.md`) – this yields the traceability requirement → WP → evidence.
3. `pr-description`: draft the PR description in English and store it in the
   feature folder as `pr-description.md`: purpose, main changes, documentation
   changes, requirements matrix (or "no formal requirements"), test evidence
   (unit, HW logs), checks, open points, pending external updates (requirement
   sources, external documents).
4. End the unit with Finish status `done`. Its next commands are for the user to
   run:
   - push, e.g. `git push -u origin <branch>`
   - create the PR with the platform CLI from `project.md`, e.g.
     `gh pr create --title "<title>" --body-file <feature folder>/pr-description.md`
   - then the **PR review** process (`/dev-workflow:pr-review <PR>`): it runs
     once the PR exists – if a check in `project.md` runs `remote` or `both`,
     once CI has run on the head commit; without remote CI the review has the
     `test-runner` check the head commit instead – and checks the feature as a
     whole including that result and HW regression.
