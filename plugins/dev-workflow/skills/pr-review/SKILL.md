---
name: pr-review
description: Process 2 – reviews a pull request as a whole. Three entry points – the user's own feature or bugfix once pushed as a PR, a review request from a colleague, or changes reviewers requested on the user's own PR. The depth is proposed per PR (light, standard, full) and confirmed by the user; it covers code quality, CI, build, tests, checks, requirements, documentation, concept and HW evidence, and reads the PR's description and discussion read-only. Every finding is backed by evidence, absolute edge cases are left out. The result is a report with a recommendation and copy-ready English comments and thread replies (file:line, severity) that the user posts; it holds the handoff, so a handed-over review continues in a new session, and on the user's own PR the selected findings or requests are fixed in a new session, one commit each. Use when the user wants a PR/merge request reviewed or accepted, names a PR number, link or branch, asks about a point of a review, or says changes were requested on their PR.
argument-hint: "<PR number | PR URL | branch> [light | standard | full | requests] [findings to fix]"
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

You never write anything to the outside: no push, no comment or reply in the PR,
no approve, no merge. The PR platform is read-only for you; never print a token
or write it to a file. You deliver comments and replies as text that the user
posts themselves.

A review runs as **units**, each in a session of its own:

| Unit | Steps | Ends when |
|---|---|---|
| review | `preparation`, `depth`, `environment`, `checks`, `report`, `selection` (0–5) | report written; entry A or C with findings: the user has selected the findings to fix |
| fix (entries A and C) | `fix` (6) | the selected findings are fixed |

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
  unit"), the session only answers questions on the report (section
  "Follow-up questions"). The fixes never run in a session that ran the review
  – not after a selection given there, not on "fix them". A session ran the
  review if the handoff has a Sessions entry `review` with its id
  `${CLAUDE_SESSION_ID}`. A re-review of new commits runs in a new session.
- **Build, tests and checks only through `dev-workflow:test-runner`.** Never run
  a build, test, check or linter command yourself, nor a snippet that runs the
  code under review – also not in the fix unit: their output would fill this
  session's context, the test-runner returns only the failures.
- **Long output into files.** The full diff, the PR discussion, logs and other
  long output go to a file under `.workflow/runs/<PR id>/`, which you read
  selectively; `git log --oneline` and `git diff --stat` are fine. Agents get the
  diff command, not the diff.
- **Handoff before waiting.** Before you ask the user something the review waits
  on (depth for entry B, CI still running, HW results, which findings to fix),
  write the handoff into the report: in a headless session the question ends
  the session.
- **Comments and replies in the chat.** Every comment and thread reply a unit
  wrote (entry B comments, entry C replies, the fix unit's replies) goes into
  the chat in full at the end of the unit, unasked, each in its own block with
  four backticks as in the report. A pointer to the report is not enough.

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

## Three entry points

| | **A – own feature or bugfix** | **B – review request from a colleague** | **C – changes requested on the user's own PR** |
|---|---|---|---|
| When | after `feature-implement` or `bugfix`, once the user has pushed and opened the PR | a colleague asks for a review | reviewers requested changes on a PR the user authored |
| Reference | feature: `concept.md`, `progress.md`, `pr-description.md`; bugfix: `bug.md`, `pr-description.md` | PR description, ticket, commit messages; `concept.md` if present | the open review threads; PR description, `concept.md` / `bug.md` if present |
| Depth | `full` (default) | propose, user confirms | none – the requests set the scope |
| HW | HW regression: the user re-runs tests | ask for HW evidence in the PR | a request on HW behaviour: the user re-runs the HW test after the fix |
| Findings | show first, user selects; the fixes run in a new session | as copy-ready review comments | each request judged, user selects; the fixes run in a new session, then one reply per thread |

Detect: are there feature or bug documents from this workflow for the PR branch
(in the diff or locally in the user's working copy) and is the user the author → A.
For a bugfix PR, give the quality gate the path to `bug.md` as well; it then
adds the bugfix checks (root cause, regression test, side effects) to the PR checks.
The user is the author and asks to work through the reviewers' requests ("changes
were requested", `requests` in the invocation) → C, also for a further round on
the same PR. Otherwise B – for the user's own PR without workflow documents the
comments then serve as a self-review. If in doubt, ask.

## 0. Preparation (`preparation`)

1. Read `.workflow/project.md` if it exists. If it is missing, determine build,
   test and check commands from the repo and confirm them briefly with the user –
   or run `workflow-setup` if the project will be reviewed like this more often.
   Where the session can be renamed (e.g. in the desktop app), name it
   `<repo> PR <n>`.
2. Fetch the PR data read-only with the platform access from `project.md`
   ("PR platform / CLI", "PR discussion (read-only)", e.g.
   `gh pr view <n> --json title,body,author,state,baseRefName,headRefName,headRefOid,commits,files`,
   `glab mr view`, `az repos pr show`): title, author, state, base, head commit,
   description, and the discussion – general comments, reviews with their
   state, line threads with file:line, diff context, open or resolved, and the
   commit each was made on. Write the discussion to
   `.workflow/runs/<PR id>/discussion.md`, threads in the order the platform's
   conversation view shows them. Without access: branch, base and description
   from the user; the report says that the discussion was not read, and points
   that depend on the author's intent become questions.
3. **Base and head.** The base is the PR's base from the platform, else the one
   the user names, else the remote's default branch (`origin/HEAD`) – never
   assume `main`: stacked PRs target the branch below. Fetch the base and the PR
   head (`git fetch origin <base> pull/<n>/head` on GitHub and Gitea,
   `merge-requests/<n>/head` on GitLab) and work with the head commit
   (`git show <head>:<path>`, `git grep -n <pattern> <head>`); it must match the
   platform's head commit, else fetch again. The review covers
   `<merge-base>..<head>` (`git merge-base origin/<base> <head>`). Write the
   diff, the commit list and the commentable lines to `.workflow/runs/<PR id>/`:
   the hunk ranges of `git diff -U3 <merge-base> <head>` – the change ± 3 lines
   the platform's diff view shows, the only lines a comment can be attached to.
4. **Already merged?** (The head is reachable from the base, or a squash commit
   names the PR, e.g. `(#<n>)`.) After a merge commit `git merge-base` returns
   the head itself: take the merge base of the merge's first parent and the
   head. Review the PR against it all the same, with the merge commit's message
   as the description if the platform has none. The report says that the
   comments are an addendum or the basis of a follow-up PR, and whether later
   commits on the base changed the PR's files (line numbers may differ there);
   findings those commits already fixed are dropped.
5. **Existing report?**
   - `Status: in progress` → this review was handed over or waits for the user.
     Take `Resume at`, selection, open decisions and the results so far from it.
     A selection in the invocation (e.g. `/dev-workflow:pr-review 42 fix 1, 3`)
     answers an open selection: record it first (step 5). An open decision the
     user has not answered (in the invocation or the report) → ask.
     At `Resume at: fix`, if this session ran the review (e.g. after
     `claude --resume`), end the unit: the fixes run in a new session.
     Otherwise add a Sessions entry for `${CLAUDE_SESSION_ID}` – unit `fix` at
     `Resume at: fix`, else `review` – and continue at that step.
   - A finished report (`Status: done`, or no "Handoff") → **re-review**, or for
     entry C a new round of requests: rename it to
     `<PR id>-<its reviewed head commit, short>.md`, the previous report. Focus
     on the changes since that head commit and on the status of the previous
     findings; entry C skips the threads answered in earlier rounds.
6. **CI status:** with remote CI, fetch the result of the remote checks (e.g.
   Jenkins) for the current head commit (`test-runner`, fetch command from
   `project.md`) or ask the user. If CI is still running, tell the user –
   continue and add the result later, or wait; they decide. Without remote CI,
   plan the `test-runner` run on the head commit instead (step 3), whatever the
   depth. Entry C skips this step.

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

Entry C: no depth – the requests set the scope.

If the user gave a depth when invoking, it applies.

Once the depth is settled (entry C: right away), create the report from the
template: header (base, head, entry, depth, kind, discussion) and "Handoff"
(`Status: in progress`, a Sessions entry `review` for `${CLAUDE_SESSION_ID}`).

## 2. Review environment (`environment`)

Needed from `standard`, always without remote CI, and for entry C when a request
is reproduced (step 3). According to `project.md` ("PR review: environment"):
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

**Entry C – judge the requests** instead of calling agents. Each request is a
finding:
- The requests are the open line threads without a reply by the PR author,
  older reviews included; threads under the user's own account (a self-review)
  count like any other. The same request on two lines is one request; a thread
  asking for two independent things is two. Number them consecutively in the
  order of the discussion.
- Judge each like any finding (step 4, "Verify before writing"), including its
  background claims (counts, "the only place", line numbers). A request about
  behaviour is reproduced where possible: a test in the review environment that
  fails on the head, run by the `test-runner`. Look past the named scenario: the
  same defect reached another way gets a test of its own.
- Verdict: `implement` (with the failing test, if any), `argue against` (the
  counter-argument with evidence – file:line, a test, the clause of a
  standard), `absolute edge case` (step 4; if the change is a free one-liner,
  say so – the user decides) or `duplicate of <n>`. Write each into the report
  as soon as it is judged.

## 4. Report (`report`)

Merge all results into **one** report, without duplicates – several agents
often find the same thing. The report is written in English; summarize it for
the user in the conversation language.

**Verify before writing.** A finding that turns out wrong costs the author time
and the review its credibility. Check every finding – an agent's or your own –
before it goes into the report, independent checks in parallel:
- Context in the head: the whole function or class, not just the hunk; compare
  with the base.
- Users and callers: `git grep` in the head and in the other remote branches.
  Users outside the repository cannot be seen – name the possible break instead
  of guessing.
- Origin: `git log -S"<code>" <merge-base>..<head>` shows the commit that
  introduced it and what else that commit changed.
- Dependencies: their behaviour from their own sources, searched narrowly – one
  package or file, never recursively over a whole package cache or SDK.
- Hardware behaviour: the documents under "Hardware documentation" in
  `project.md`, only when the finding depends on it.
- Language facts: a minimal snippet in `.workflow/runs/<PR id>/`, compiled or run
  by the `test-runner` – preferably with the project's own compiler or
  toolchain, since compilers differ in edge cases; the comment names what it
  was checked with.

What cannot be proven (exact rule text, behaviour on real hardware, the author's
intent) is phrased cautiously ("please double-check") or asked as a question. A
finding that turns out harmless is not dropped silently: it goes under
"Deliberately left out" with the reason, so the user can put it back.

**Absolute edge case.** A finding that holds can still not be worth raising:
when its scenario needs conditions the system rules out (a value range fixed by
construction, a configuration no build uses, a call order no caller makes, a
hardware state the hardware excludes), or when it is so improbable and harmless
that handling it costs more than it saves (code, memory, runtime, an API
change). It gets no comment and goes under "Deliberately left out" with the
condition that excludes it. Never an edge case: undefined behaviour, memory
corruption, safety or security impact, and anything reachable with valid input
or under field conditions (power loss, bus errors, a counter overflow after long
uptime) – rare is not unreachable. If reachability cannot be settled, ask it as
a 🟡 question.

**Against the discussion** (when it was read):
- Already raised: no comment of your own; a reply in that thread only with a
  substantial addition (evidence, scenario, better suggestion).
- Contradicted by the author: check the counter-argument like a finding. It
  holds → "Deliberately left out"; otherwise a reply that addresses it directly
  and names the evidence.
- Resolved: is the fix in the head? If not, a reply in the thread.
- Open but settled (fix in the head, counter-argument holds, question answered)
  → "Resolve conversation".
- Made on an older commit: check in the head whether it still applies; line
  numbers may have moved.
- Intent and design decisions stated in the description are taken into account,
  not asked about.

**Severity** of each finding:
- 🔴 must be fixed before merge: crash, undefined behaviour, memory corruption;
  an unintended build or API break for users; or the change misses the PR's
  purpose. These are the report's blockers.
- 🟠 should be changed: a clear bug with limited reach (one configuration, a time
  window), an uncoordinated breaking change, a silent behaviour change, a hidden
  design decision.
- 🟡 please check or consider: robustness, a latent bug that does not trigger
  today, a wrong justification of a suppressed finding, a question to the
  author, an old bug on a touched line.
- ⚪ minor, optional: formatting, readability, imprecise comments, nits.

The report:

- **Recommendation** (entries A and B): `ready to merge` |
  `ready once CI/HW evidence is in` | `changes required` |
  `needs fundamental discussion`. Never `ready to merge` without a green CI
  result on the reviewed head commit – without remote CI, without a passing
  `test-runner` run of build, tests and checks on it. "Tests and checks" names
  which of the two the recommendation rests on; a missing local run is named
  like missing CI.
- Blockers first, each with file:line, reasoning, evidence and suggestion.
- What was not checked (depth, missing access, no HW evidence) is stated
  explicitly in the report.
- "Already discussed", "Resolve conversation", "Outside the PR" (bugs in
  untouched code noticed while checking, for a separate ticket) and
  "Deliberately left out", as far as they have entries.
- **Entry B – comments to copy:** a short summary comment, then one comment per
  finding, numbered and sorted by severity (🔴 first), then the replies in
  existing threads in the order of the discussion, so the user finds them
  scrolling down the conversation once. **Always in English**, each in its own
  code block with four backticks, so code blocks inside it do not close it –
  never as a quote or running text. Form as in the template:
  - Heading: severity, number, `file:line` – a line inside the commentable
    ranges (step 0), or the platform cannot attach the comment there. If the
    cause lies outside, anchor at the nearest diff line that uses it and name
    the other place: `` `a.cpp:101` (helper at `a.hpp:176`) ``. A reply names
    the thread: `` `file:line` ↩ reply in the thread by `<login>` ``.
  - Body: **Problem** (what is wrong, one or two sentences), **Background** (why
    – a concrete scenario with values, the evidence, the consequences),
    **Suggestion** (a concrete change). ⚪ comments may be shorter but keep the
    reason.
  - Each comment stands alone: the author reads it without this review;
    cross-references only by number and file:line. The same pattern in several
    places is one comment naming the other places. Address the author directly
    and factually ("please …"), never judging the person. Code in a suggestion
    follows the repository's comment rules.
  - A commit named in a comment or reply – a fix, the author's commit in a
    re-review – is a link: ``[`<short sha>`](<commit URL>)``, the commit URL
    being the repository's web URL (from the PR's URL) plus
    `/commit/<full sha>` – Gitea and GitHub; GitLab `/-/commit/<full sha>`.
    Never a bare sha or a placeholder.
- **Entry C – requests:** per request its number, the thread's `file:line` as
  the platform shows it, who asked, the verdict and its evidence; for
  `argue against`, `absolute edge case` and `duplicate` the reply to paste, in
  the block form of the comments. The replies on implemented requests follow in
  step 6.

The report (local, not committed) holds the reviewed head commit and the depth –
a re-review builds on it. Entry B, and entry A without findings, end the unit
here with status `done`; entry C without open requests too. Entry B: approve,
"request changes" and merge are done by the user; when the colleague comes back
with changes → re-review.

## 5. Selection (`selection`) – end of the review, entries A and C

Show the findings – entry C: the requests with their verdicts; the user decides
which ones get fixed (and whether concept or requirements change – always their
decision). Write the handoff first: `Resume at: selection`, open decision: which
findings to fix.

**Record a selection** – from the answer in this session or from the
invocation of a new one (e.g. `/dev-workflow:pr-review 42 fix 1, 3`): under
"Selection" in the handoff the finding numbers, the decisions on concept and
requirements, and where it was given; `Open decisions: none`.

- Selection `none` → status `done`; end the unit.
- Selection given in the session that ran the review → `Resume at: fix`, next
  command `/dev-workflow:pr-review <PR>` for a new session; end the unit. The
  fixes do not start here.
- Selection given in the invocation of a new session → `Resume at: fix`; that
  session is a `fix` session (step 0.5) and continues with step 6.

## 6. Fix the selected findings (`fix`) – a session of its own

Runs in a session that did not run the review.

1. **Does the PR still merge?**
   `git merge-tree --write-tree --name-only origin/<base> <PR branch>`. On a
   conflict (typical: the PR below in a stack was squash-merged), merge the base
   into the PR branch – never rebase a pushed branch – and have the
   `test-runner` build and test the result.
2. Fix the selected findings as new commits following the rules from
   `feature-implement` or `bugfix`, **one commit per finding**, in the report's
   order: the fix, its tests and the comments and docs it makes stale, nothing
   else; commit messages by content, in English; each commit builds and passes
   on its own (tests and checks through the `test-runner`); affected review
   agents again (concept, requirements if needed). A behaviour fix starts with
   its test, which must fail on the unchanged code – if it does not, change
   nothing for that finding and ask the user (handoff first). Mark each fixed
   finding in the report (`→ fixed in <sha>`) as soon as it is committed, so a
   handed-over fix continues with the rest.
3. **Stacked branches:** merge the PR branch into the next branch up, have it
   built and tested, and so on to the top. In a conflict, keep the upper
   branch's newer logic and apply the fix to it; where an upper branch now
   contradicts docs a fix just updated, a separate commit there makes them true
   again.
4. Suggest one push command for every branch changed; the user pushes.
5. **Entry C – replies**, written only once the fix commits exist: one per
   thread in the order of the discussion, in the block form of step 4, headed
   `` `file:line` ↩ thread by `<login>` ``. If the user commits the fixes, write
   the handoff first (`Resume at: fix`, open decision: the commits for findings
   <numbers>) and wait; once they are in, mark the findings from `git log`.
   - implemented: what changed in one or two sentences, the commit as a link
     (step 4), the new tests and that they fail without the change;
   - an extra finding: a paragraph of its own, with its test;
   - a wrong background claim: one factual sentence that corrects it;
   - duplicate: "Same comment as on line <n>; answered there
     ([`<short sha>`](<commit URL>)).";
   - partly the business of a later branch: what this PR does and which branch
     changes it;
   - rejected and absolute edge cases: the reply from step 4.

   Then the "Resolve conversation" list: the implemented threads once they are
   pushed (also those of earlier rounds whose fix is now pushed) and the
   duplicates – not the rejected ones, which stay open until the reviewer
   agrees. Write replies and list into the report.
6. Entry A: offer a re-review (delta since the reviewed head commit) – with
   remote CI, once CI has run on the new state.
7. Before the merge, mention pending external updates from `progress.md` /
   `bug.md` again (requirement sources, external documents).

Then end the unit with status `done`.

## Follow-up questions

After the report the user may ask about a point or a line ("is this change
OK?", "what about X?"). Answering is not a new unit:

1. Look at the place in the head and at its users afresh, not from memory.
2. Judgement first ("Yes, that's fine." / "Correct, but …"), then the reasons,
   in the conversation language.
3. Comment text only where a comment makes sense, in the block form of step 4;
   otherwise say "No comment needed here." If it replaces or refines a comment,
   name its number and update the report.
4. An implementation proposal is checked like a language fact (step 4).

On request, give all comments again in full, not only the changes. Fixing
anything stays the fix unit's job.

## End of the unit

Every unit ends like this – done, selection recorded, waiting for the user,
handed over by the guard, or stopped on an error:

1. **Peak context:** read `.workflow/runs/context-${CLAUDE_SESSION_ID}.txt`. Line 1
   is `peak=<tokens> window=<tokens> percent=<n>`, a line `compacted` follows
   after an auto compaction. No file → `peak unknown` (the hook needs Python 3.10+).
2. **Handoff** in the report:
   - Status: `done` or `in progress` (handed over or waiting for the user)
   - Resume at: the step to continue, `–` when done
   - Selection (entries A and C): the recorded selection, `open` or `–`
   - Open decisions: what only the user can decide, or `none`
   - Sessions: this session's entry
     `${CLAUDE_SESSION_ID} (<review | fix>): peak <tokens> of <window> (<n> %), <how it ended>` –
     `handed over` if the guard fired, `compacted` if the peak file says so,
     else `ended`
   - Next command: see below
3. **Clean up** only when the review is `done`, according to `project.md`:
   remove the review environment (e.g. `git worktree remove <path>`) or keep it
   for a re-review; with the current checkout, switch back to the remembered
   branch. Remove the snippets in `.workflow/runs/<PR id>/`. A review
   `in progress` keeps its environment for the next session.
4. **Report** to the user: the summary in the conversation language; every
   comment and reply this unit wrote, in full (rule "Comments and replies in
   the chat"); context peak, and for a handover the step the next session
   resumes at; the next command.
5. **Stop.** The session ends here.

| The unit ended with | Next command |
|---|---|
| `done`, entry B | none – the user posts the comments; when the colleague pushes changes, `/dev-workflow:pr-review <PR>` in a new session (re-review) |
| `done`, entry A | if fixes were made: the push command, then `/dev-workflow:pr-review <PR>` (re-review) – with remote CI, once CI has run on the new state |
| `done`, entry C | the push command, if fixes were made; after the push the user posts the replies and resolves the threads on the list; on a further round of requests `/dev-workflow:pr-review <PR> requests` in a new session |
| waiting for the findings to fix (entries A and C) | `/dev-workflow:pr-review <PR> fix <numbers>` in a new session (it records the selection and fixes); the user may also answer here, then the fixes run in a new session |
| selection recorded in this session (entries A and C) | `/dev-workflow:pr-review <PR>` (a new session; it fixes the selected findings) |
| handed over by the guard | `/dev-workflow:pr-review <PR>` – it continues at the step in the report's handoff |
| waiting for the user (depth, CI, HW results, fix commits) | what the user has to do, then `claude --resume ${CLAUDE_SESSION_ID}` (this session) or `/dev-workflow:pr-review <PR>` (a new one) |
