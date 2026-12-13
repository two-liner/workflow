---
name: pr-review
description: Process 2 – reviews a pull request as a whole. Two entry points – the user's own feature or bugfix, once it is finished with feature-implement or bugfix, pushed and opened as a PR, or a review request from a colleague. The review depth is proposed per PR (light, standard, full) and confirmed by the user; depending on depth it covers code quality, CI result (e.g. Jenkins), build, tests, local checks, requirements, documentation, concept conformance and HW evidence. The result is a report with a recommendation and copy-ready review comments in English. Use when the user wants to review, double-check or accept a PR/merge request, names a PR number, PR link or branch to check, or was asked for a review by a colleague.
argument-hint: "<PR number | PR URL | branch> [light | standard | full]"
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

## Two entry points

| | **A – own feature or bugfix** | **B – review request from a colleague** |
|---|---|---|
| When | after `feature-implement` or `bugfix`, once the user has pushed and opened the PR | a colleague asks for a review |
| Reference | feature: `concept.md`, `progress.md`, `pr-description.md`; bugfix: `bug.md`, `pr-description.md` | PR description, ticket, commit messages; `concept.md` if present |
| Depth | `full` (default) | propose, user confirms |
| HW | HW regression: the user re-runs tests | ask for HW evidence in the PR |
| Findings | show first, user selects, then fix | as copy-ready review comments |

Detect: are there feature or bug documents from this workflow for the PR branch
(in the diff or locally in the user's working copy) and is the user the author → A.
For a bugfix PR, give the quality gate the path to `bug.md` as well; it then
adds the bugfix checks (root cause, regression test, side effects) to the PR checks.
Otherwise B. If in doubt, ask.

## 0. Preparation

1. Read `.workflow/project.md` if it exists. If it is missing, determine build,
   test and check commands from the repo and confirm them briefly with the user –
   or run `workflow-setup` if the project will be reviewed like this more often.
2. Fetch the PR data read-only with the platform CLI from `project.md` (e.g.
   `gh pr view <n> --json title,body,author,baseRefName,headRefName,headRefOid,commits,files`,
   `glab mr view`, `az repos pr show`). Without a CLI: branch, base and
   description from the user.
3. Determine the merge base (`git merge-base <base> <head>`); the review covers
   `<merge-base>..<head>`.
4. **Re-review?** If `.workflow/reviews/` already holds a report for this PR, this
   is a re-review: focus on the changes since the head commit reviewed back then
   (recorded in the report) and on the status of the previous findings.
5. **CI status:** fetch the result of the remote checks (e.g. Jenkins) for the
   current head commit (`test-runner`, fetch command from `project.md`) or ask
   the user. If CI is still running, tell the user – continue and add the result
   later, or wait; they decide.

## 1. Choose the depth

| Depth | What is checked | Agents |
|---|---|---|
| **light** | read the diff, quality and integration, CI result | `quality-gate` (scope `PR`, self-run `no`) |
| **standard** | + review environment, build, tests, local checks; requirements against description/ticket/concept; documentation complete and correct | + `test-runner`, `requirements-checker` (mode `pr`), `doc-checker` (mode `pr`, if the project has documentation) |
| **full** | + concept conformance of the whole feature, HW regression or HW evidence, gate re-runs tests itself | + `concept-reviewer` (WP id `all`, only with a concept), `quality-gate` with self-run `yes` |

Entry A: `full`, unless the user says otherwise.

Entry B: propose a depth with a one-sentence reason and let the user confirm it.
Guidance:
- **light:** small, clearly bounded change (docs, configuration, small fix), CI
  green, not close to hardware; re-reviews with a small delta.
- **standard:** typical feature or fix PRs.
- **full:** close to hardware (drivers, ISRs, timing, DMA), safety-relevant,
  shared interfaces or architecture, large scope, CI red or missing.

If the user gave a depth when invoking, it applies.

## 2. Review environment (from `standard`)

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

## 3. Checks – in parallel

Call the agents of the chosen depth in parallel. Each gets: merge base, head,
diff command, path of the review environment (if any), reference (concept or PR
description/ticket), CI result; for a re-review also the previous report and the
head commit reviewed back then.

**HW (only `full`):** does the PR touch hardware-related code or behavior?
- **A:** list the HW tests from `progress.md` / `bug.md` or `.hwtest/<feature>/`
  / `.hwtest/bugs/<bug-id>/` and propose which should run again on the final
  state (at least those whose code changed after their test). The user flashes
  and runs them; automated HW test commands from `project.md` may be started by
  the `test-runner`. Log the results in `progress.md` / `bug.md`. For valuable tests, ask whether they should become permanent
  tests in the project.
- **B:** does the PR contain HW test evidence? If it is missing, that becomes a
  finding (request for evidence) – not a HW test of your own.

## 4. Report

Merge all results into **one** report (template `templates/review.md`), without
duplicates – several agents often find the same thing. The report is written in
English; summarize it for the user in the conversation language.

- **Recommendation:** `ready to merge` | `ready once CI/HW evidence is in` |
  `changes required` | `needs fundamental discussion`. Never `ready to merge`
  without a green CI result.
- Blockers first, each with file:line, reasoning and suggestion.
- What was not checked (depth, missing access, no HW evidence) is stated
  explicitly in the report.
- **Entry B – comments to copy:** one comment per finding with file and line,
  factual and concrete (what, why, suggestion), never judging the person; plus a
  short summary comment. **Always in English.** Formatted so the user can paste
  each block directly into the PR.

Save the report as `.workflow/reviews/<PR id>.md` (local, not committed),
including the reviewed head commit and the depth – a re-review builds on it.
Give the user the summary; for B show the comments in full.

## 5. Afterwards

**Entry A – fix findings:**
1. Show the findings; the user decides which ones get fixed (and whether concept
   or requirements change – always their decision).
2. Fix the selected findings as new commits following the rules from
   `feature-implement` or `bugfix`: commit messages by content, in English; tests and checks;
   affected review agents again (concept, requirements if needed).
3. Suggest the push command; the user pushes.
4. Offer a re-review (delta since the reviewed head commit) once CI has run on
   the new state.
5. Before the merge, mention pending external updates from `progress.md` again
   (requirement sources, external documents).

**Entry B:** nothing further. Approve, "request changes" and merge are done by
the user. When the colleague comes back with changes → re-review.

**Clean up** according to `project.md`: remove the review environment (e.g.
`git worktree remove <path>`) or keep it for a re-review; with the current
checkout, switch back to the remembered branch.
