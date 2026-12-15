---
name: pr-review
description: Process 2 – reviews a pull request as a whole. Two entry points – the user's own feature or bugfix, once it is finished with feature-implement or bugfix, pushed and opened as a PR, or a review request from a colleague. The review depth is proposed per PR (light, standard, full) and confirmed by the user; depending on depth it covers code quality, CI result (e.g. Jenkins), build, tests, local checks, requirements, documentation, concept conformance and HW evidence. The result is a report with a recommendation and copy-ready review comments in English; the report also holds the handoff, so a long review handed over by the context guard continues in a new session, and for the user's own PR the findings they select are fixed in a new session. Without remote CI, a local test-runner run on the head commit stands in for the CI result. Use when the user wants to review, double-check or accept a PR/merge request, names a PR number, PR link or branch to check, or was asked for a review by a colleague.
argument-hint: "<PR number | PR URL | branch> [light | standard | full] [findings to fix]"
---

# PR review (process 2)

> Commands, paths and tools in this skill are defaults only. What
> `.workflow/project.md` says – including "Project-specific rules" – takes
> precedence. Only the process is fixed.
>
> **Languages:** talk to the user in the conversation language from `project.md`
> (default: German). Write everything else in English – documents, code, code
> comments, commit messages, PR texts, review reports.

This process is the check at feature level: work packages were checked one by
one, here it is about the whole – does everything fit together, is every
requirement met and evidenced, has nothing broken?

You never write anything to the outside: no push, no comment in the PR, no
approve, no merge. You deliver comments as text that the user transfers themselves.

A review runs as **units**, each in a session of its own:

| Unit | Steps | Ends when |
|---|---|---|
| review | `preparation`, `depth`, `environment`, `checks`, `report`, `selection` (0–5) | report written; entry A with findings: the user has selected the findings to fix |
| fix (entry A only) | `fix` (6) | the selected findings are fixed |

Their state is the report `.workflow/reviews/<PR id>.md` (template
`templates/review.md`; for a branch without PR, the branch name with `/`
replaced by `-`): create it once the depth is settled (step 1), write each
check's results into it as soon as they are in, and keep its "Handoff" current
– status, `Resume at` (the step names below), selection, open decisions, one
Sessions entry per session, next command. A new session continues from the
report, not from this chat.

**Remote CI:** the project has it when `project.md` lists a check that runs
`remote` or `both` (without `project.md`: a CI definition in the repository,
confirmed by the user). Without remote CI, a passing `test-runner` run of build,
tests and checks on the reviewed head commit takes the place of the green CI
result – at every depth and wherever this skill says CI.

## Rules for every session

They hold whatever the invocation or `project.md` says:

- **One unit, then stop.** When the unit has ended (section "End of the
  unit"), the session does nothing more. The fixes never run in a session that
  ran the review – not after a selection given there, not on "fix them". A
  session ran the review if the handoff has a Sessions entry `review` with its
  id `${CLAUDE_SESSION_ID}`. A re-review of new commits runs in a new session.
- **Build, tests and checks only through `dev-workflow:test-runner`.** Never run
  a build, test, check or linter command yourself, nor a snippet that runs the
  code under review – also not in the fix unit: their output would fill this
  session's context, the test-runner returns only the failures.
- **Long output into files.** The full diff, logs and other long output go to a
  file under `.workflow/runs/`, which you read selectively; `git log --oneline`
  and `git diff --stat` are fine. Agents get the diff command, not the diff.
- **Handoff before waiting.** Before you ask the user something the review waits
  on (depth for entry B, CI still running, HW results, which findings to fix),
  write the handoff into the report: in a headless session the question ends
  the session.

## When the context guard fires

The plugin's hook adds this line after a tool call once the session's context
reaches the threshold from `project.md`:
`Context <n> % (threshold <t> %): finish the current step, write the handoff, end the session.`
Then:

1. Finish the step you are in, but do not start the next one. Wait for agents
   already running and write their results into the report; start no new ones.
2. In the fix unit, commit finished fixes according to the Git rules.
3. End the unit (section "End of the unit") with status `in progress` and
   `Resume at` set to the next step – or to the current one, with what of it is
   done (e.g. which checks ran, which findings are fixed) under "Open decisions".
4. End the session. Handing over is not a failure: a new session continues from
   the report. The line repeats on every tool call until then; keep wrapping up.

## Two entry points

| | **A – own feature or bugfix** | **B – review request from a colleague** |
|---|---|---|
| When | after `feature-implement` or `bugfix`, once the user has pushed and opened the PR | a colleague asks for a review |
| Reference | feature: `concept.md`, `progress.md`, `pr-description.md`; bugfix: `bug.md`, `pr-description.md` | PR description, ticket, commit messages; `concept.md` if present |
| Depth | `full` (default) | propose, user confirms |
| HW | HW regression: the user re-runs tests | ask for HW evidence in the PR |
| Findings | show first, user selects; the fixes run in a new session | as copy-ready review comments |

Detect: are there feature or bug documents from this workflow for the PR branch
(in the diff or locally in the user's working copy) and is the user the author → A.
For a bugfix PR, give the quality gate the path to `bug.md` as well; it then
adds the bugfix checks (root cause, regression test, side effects) to the PR checks.
Otherwise B. If in doubt, ask.

## 0. Preparation (`preparation`)

1. Read `.workflow/project.md` if it exists. If it is missing, determine build,
   test and check commands from the repo and confirm them briefly with the user –
   or run `workflow-setup` if the project will be reviewed like this more often.
2. Fetch the PR data read-only with the platform CLI from `project.md` (e.g.
   `gh pr view <n> --json title,body,author,baseRefName,headRefName,headRefOid,commits,files`,
   `glab mr view`, `az repos pr show`). Without a CLI: branch, base and
   description from the user.
3. Determine the merge base (`git merge-base <base> <head>`); the review covers
   `<merge-base>..<head>`.
4. **Existing report?**
   - `Status: in progress` → this review was handed over or waits for the user.
     Take `Resume at`, selection, open decisions and the results so far from it.
     A selection in the invocation (e.g. `/dev-workflow:pr-review 42 fix 1, 3`)
     answers an open selection: record it first (step 5). An open decision the
     user has not answered (in the invocation or the report) → ask.
     At `Resume at: fix`, if this session ran the review (e.g. after
     `claude --resume`), end the unit: the fixes run in a new session.
     Otherwise add a Sessions entry for `${CLAUDE_SESSION_ID}` – unit `fix` at
     `Resume at: fix`, else `review` – and continue at that step.
   - A finished report (`Status: done`, or no "Handoff") → **re-review**: rename
     it to `<PR id>-<its reviewed head commit, short>.md`, the previous report.
     Focus on the changes since that head commit and on the status of the
     previous findings.
5. **CI status:** with remote CI, fetch the result of the remote checks (e.g.
   Jenkins) for the current head commit (`test-runner`, fetch command from
   `project.md`) or ask the user. If CI is still running, tell the user –
   continue and add the result later, or wait; they decide. Without remote CI,
   plan the `test-runner` run on the head commit instead (step 3), whatever the
   depth.

## 1. Choose the depth (`depth`)

| Depth | What is checked | Agents |
|---|---|---|
| **light** | read the diff, quality and integration, CI result | `quality-gate` (scope `PR`, self-run `no`) |
| **standard** | + review environment, build, tests, local checks; requirements against description/ticket/concept; documentation complete and correct | + `test-runner`, `requirements-checker` (mode `pr`), `doc-checker` (mode `pr`, if the project has documentation) |
| **full** | + concept conformance of the whole feature, HW regression or HW evidence, gate re-runs tests itself | + `concept-reviewer` (WP id `all`, only with a concept), `quality-gate` with self-run `yes` |

Without remote CI, `light` also gets the review environment and the
`test-runner` run on the head commit: it stands in for the CI result.

Entry A: `full`, unless the user says otherwise.

Entry B: propose a depth with a one-sentence reason and let the user confirm it.
Guidance:
- **light:** small, clearly bounded change (docs, configuration, small fix), CI
  green, not close to hardware; re-reviews with a small delta.
- **standard:** typical feature or fix PRs.
- **full:** close to hardware (drivers, ISRs, timing, DMA), safety-relevant,
  shared interfaces or architecture, large scope, CI red or missing.

If the user gave a depth when invoking, it applies.

Once the depth is settled, create the report from the template: header (base,
head, entry, depth, kind) and "Handoff" (`Status: in progress`, a Sessions entry
`review` for `${CLAUDE_SESSION_ID}`).

## 2. Review environment (`environment`, from `standard`; always without remote CI)

According to `project.md` ("PR review: environment"):
- `worktree` (default if nothing is configured): `git fetch` the PR head,
  `git worktree add <location> <head>`.
- `separate folder`: clone or checkout at the configured location – e.g. if the
  build needs a specific position relative to other sources (sibling repos,
  source includes, fixed paths).
- `current checkout`: only with a clean working directory; remember the current
  branch to switch back at the end.
- `custom command`: run the configured script.

Then run the configured **preparation** (submodules, dependent repos,
environment variables …). If the build obviously fails because of missing
sources or paths and nothing is configured, ask the user where they need to be
and offer to record it in `project.md`. The user's working state is never changed.
Write the environment's path into the handoff, so a new session reuses it.

## 3. Checks – in parallel (`checks`)

Call the agents of the chosen depth in parallel. Each gets: merge base, head,
diff command, path of the review environment (if any), reference (concept or PR
description/ticket), CI result; for a re-review also the previous report and the
head commit reviewed back then. Without remote CI, the `test-runner` builds,
tests and checks the head commit in the review environment, and the others get
"no remote CI, local run by the test-runner" instead of a CI result. Write each
agent's results into the report as soon as it returns (findings under
"Blockers" or "Notes", results under "Tests and checks"); a handed-over review
runs only the agents still missing.

**HW (only `full`):** does the PR touch hardware-related code or behavior?
- **A:** list the HW tests from `progress.md` / `bug.md` or `.hwtest/<feature>/`
  / `.hwtest/bugs/<bug-id>/` and propose which should run again on the final
  state (at least those whose code changed after their test). The user flashes
  and runs them; automated HW test commands from `project.md` may be started by
  the `test-runner`. Log the results in `progress.md` / `bug.md`. For valuable tests, ask whether they should become permanent
  tests in the project.
- **B:** does the PR contain HW test evidence? If it is missing, that becomes a
  finding (request for evidence) – not a HW test of your own.

## 4. Report (`report`)

Merge all results into **one** report, without duplicates – several agents
often find the same thing. The report is written in English; summarize it for
the user in the conversation language.

- **Recommendation:** `ready to merge` | `ready once CI/HW evidence is in` |
  `changes required` | `needs fundamental discussion`. Never `ready to merge`
  without a green CI result on the reviewed head commit – without remote CI,
  without a passing `test-runner` run of build, tests and checks on it. "Tests
  and checks" names which of the two the recommendation rests on; a missing
  local run is named like missing CI.
- Blockers first, each with file:line, reasoning and suggestion.
- What was not checked (depth, missing access, no HW evidence) is stated
  explicitly in the report.
- **Entry B – comments to copy:** one comment per finding with file and line,
  factual and concrete (what, why, suggestion), never judging the person; plus a
  short summary comment. **Always in English.** Formatted so the user can paste
  each block directly into the PR.

The report (local, not committed) holds the reviewed head commit and the depth –
a re-review builds on it. Entry B, and entry A without findings, end the unit
here with status `done`. Entry B: approve, "request changes" and merge are done
by the user; when the colleague comes back with changes → re-review.

## 5. Selection (`selection`) – end of the review, entry A

Show the findings; the user decides which ones get fixed (and whether concept or
requirements change – always their decision). Write the handoff first:
`Resume at: selection`, open decision: which findings to fix.

**Record a selection** – from the answer in this session or from the
invocation of a new one (e.g. `/dev-workflow:pr-review 42 fix 1, 3`): under
"Selection" in the handoff the finding numbers, the decisions on concept and
requirements, and where it was given; `Open decisions: none`.

- Selection `none` → status `done`; end the unit.
- Selection given in the session that ran the review → `Resume at: fix`, next
  command `/dev-workflow:pr-review <PR>` for a new session; end the unit. The
  fixes do not start here.
- Selection given in the invocation of a new session → `Resume at: fix`; that
  session is a `fix` session (step 0.4) and continues with step 6.

## 6. Fix the selected findings (`fix`) – a session of its own

Runs in a session that did not run the review.

1. Fix the selected findings as new commits following the rules from
   `feature-implement` or `bugfix`: commit messages by content, in English;
   tests and checks through the `test-runner`; affected review agents again
   (concept, requirements if needed). Mark each fixed finding in the report
   (`→ fixed in <sha>`) as soon as it is committed, so a handed-over fix
   continues with the rest.
2. Suggest the push command; the user pushes.
3. Offer a re-review (delta since the reviewed head commit) – with remote CI,
   once CI has run on the new state.
4. Before the merge, mention pending external updates from `progress.md` /
   `bug.md` again (requirement sources, external documents).

Then end the unit with status `done`.

## End of the unit

Every unit ends like this – done, selection recorded, waiting for the user,
handed over by the guard, or stopped on an error:

1. **Peak context:** read `.workflow/runs/context-${CLAUDE_SESSION_ID}.txt`. Line 1
   is `peak=<tokens> window=<tokens> percent=<n>`, a line `compacted` follows
   after an auto compaction. No file → `peak unknown` (the hook needs Python 3.10+).
2. **Handoff** in the report:
   - Status: `done` or `in progress` (handed over or waiting for the user)
   - Resume at: the step to continue, `–` when done
   - Selection (entry A): the recorded selection, `open` or `–`
   - Open decisions: what only the user can decide, or `none`
   - Sessions: this session's entry
     `${CLAUDE_SESSION_ID} (<review | fix>): peak <tokens> of <window> (<n> %), <how it ended>` –
     `handed over` if the guard fired, `compacted` if the peak file says so,
     else `ended`
   - Next command: see below
3. **Clean up** only when the review is `done`, according to `project.md`:
   remove the review environment (e.g. `git worktree remove <path>`) or keep it
   for a re-review; with the current checkout, switch back to the remembered
   branch. A review `in progress` keeps its environment for the next session.
4. **Report** to the user: the summary in the conversation language; for entry
   B the comments in full; context peak, and for a handover the step the next
   session resumes at; the next command.
5. **Stop.** The session ends here.

| The unit ended with | Next command |
|---|---|
| `done`, entry B | none – the user posts the comments; when the colleague pushes changes, `/dev-workflow:pr-review <PR>` in a new session (re-review) |
| `done`, entry A | if fixes were made: the push command, then `/dev-workflow:pr-review <PR>` (re-review) – with remote CI, once CI has run on the new state |
| waiting for the findings to fix (entry A) | `/dev-workflow:pr-review <PR> fix <numbers>` in a new session (it records the selection and fixes); the user may also answer here, then the fixes run in a new session |
| selection recorded in this session (entry A) | `/dev-workflow:pr-review <PR>` (a new session; it fixes the selected findings) |
| handed over by the guard | `/dev-workflow:pr-review <PR>` – it continues at the step in the report's handoff |
| waiting for the user (depth, CI, HW results) | what the user has to do, then `claude --resume ${CLAUDE_SESSION_ID}` (this session) or `/dev-workflow:pr-review <PR>` (a new one) |
