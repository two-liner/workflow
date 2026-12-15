---
name: feature-concept
description: Phase 1 of the feature workflow – clarify requirements, research if needed (code and/or hardware) and develop a software concept with testable work packages, sized by the measured context peaks of earlier features, until the user approves it; the session then ends with the command that runs the work packages in fresh sessions. Use when a new feature is to be planned, designed or prepared, when the user wants to understand hardware/datasheets for a feature, or needs a concept or work packages for an implementation – even if they do not explicitly say "concept". Not for the implementation itself (use feature-implement).
argument-hint: "<feature-name> [short description]"
---

# Feature concept (process 1, phase 1)

> Commands, paths and tools in this skill are defaults only. What
> `.workflow/project.md` says – including "Project-specific rules" – takes
> precedence. Only the process is fixed.
>
> **Languages:** talk to the user in the conversation language from `project.md`
> (default: German). Write everything else in English – documents, code, code
> comments, commit messages, PR texts, review reports.

The goal of this phase is a `concept.md` that every work package (WP) can later
be checked against. What matters most here: concrete interfaces and **testable**
acceptance criteria. A vague concept makes the later concept check worthless.

No production code is written in this phase.

The concept is one **unit**: its session ends when the concept is approved and
`progress.md` exists. Every work package then runs in a fresh session of its
own; everything they need is in the feature folder, not in this chat.

## When the context guard fires

The plugin's hook adds this line after a tool call once the session's context
reaches the threshold from `project.md`:
`Context <n> % (threshold <t> %): finish the current step, write the handoff, end the session.`
Then finish the step you are in without starting the next one, and hand over in
`concept.md`: status stays `draft`; under "Open points" add
`Handoff <date>: resume at step <n> (<name>); done: <…>; open: <…>; session ${CLAUDE_SESSION_ID}, peak <n> %`
(peak from `.workflow/runs/context-${CLAUDE_SESSION_ID}.txt`). Commit if
feature documents are committed, name `/dev-workflow:feature-concept <feature-name>`
as the next command and end the session. Handing over is not a failure.

## 0. Preparation

- Read `.workflow/project.md`. If it is missing, run the `workflow-setup` skill
  first – without it you know neither the locations nor the test options.
- Feature folder: `<feature documents location>/<feature-name>/` (default
  `docs/features/<feature-name>/`). Name in kebab-case.
- If a `concept.md` already exists there, continue from its state instead of
  starting over – at the step a handoff under "Open points" names, which you
  remove once that step is done.

## 1. Clarify requirements

Ask the user only what you cannot answer from the ticket, code or docs. Typical:
goal and use case, scope (what does not belong to it), hard constraints (timing,
memory, real-time), acceptance criterion from the user's point of view.

Record requirements with ids (`REQ-1`, …) so they can later be traced to work
package and test – otherwise one gets lost unnoticed. Take existing requirements
from the ticket or specification as literally as possible and name the source;
mark requirements you derived as "derived".

If there are no formal requirements (small feature, internal improvement), that
is fine: write that into the concept instead of inventing artificial ones. Goal
and constraints are then the reference.

## 2. Decide on research – only as much as needed

Decide consciously and justify it in one sentence in the concept. Research costs
time and context; it is only worth it if it resolves a real uncertainty.

| Type | When | How |
|---|---|---|
| **none** | Known area, small extension, hardware already understood | go straight to step 3 |
| **code** | Feature depends on existing architecture, drivers or APIs you do not know yet | Explore agent with concrete questions; summarize the results |
| **hardware** | New or unclear hardware, registers, timing, protocols, errata | agent `dev-workflow:hw-researcher` |

Code and hardware research can be combined. Propose your choice to the user
before starting hardware research – they often know whether the hardware is
already understood.

**Calling hw-researcher:** give it precise questions (not "understand the chip",
but e.g. "Which registers and which order does the UART's DMA mode need? Which
errata affect it?"), the sources from `project.md` or from the user, and the
target path for `research.md`. It writes the file itself and returns only a
short summary; read `research.md` selectively afterwards if needed.

Also record code research results relevant to the concept in `research.md`
(template `templates/research.md`), so a later session does not have to redo them.

If points remain unclear that can only be resolved on the board: note them under
"Unclear / to be verified" and plan them in the concept as an early work package
with test type `hw`, instead of guessing.

## 3. Write the concept

Use `templates/concept.md`. What matters:

- **Define the hardware boundary.** Put a narrow interface (HAL or similar)
  between logic and hardware. Everything above it can be unit-tested with mocks;
  only the thin layer below remains untestable without hardware. If that does
  not make sense in the project, justify briefly.
- **Cut work packages.** Each WP can be implemented and checked on its own and
  runs in one session, which hands over at the context threshold from
  `project.md`. Prefer several small WPs over one big one. Order them so that
  uncertainties (unclear hardware) are resolved early.
- **Size them by measured peaks.** Search `^\| WP-` in the `progress.md` files
  of earlier features (`<feature documents location>/*/progress.md`): the
  column `Context peak` shows how much of the window each WP took, `handed over`
  or `compacted` marks one that was cut too large. Compare each planned WP
  (files, acceptance criteria, tests, documentation) with those and cut one
  that resembles a handed-over WP smaller. No earlier peaks → rule of thumb:
  one WP per interface or module, with its tests and documentation.
- **Map requirements.** Each WP names the REQ ids it contributes to. Every valid
  requirement must appear in at least one WP.
- **Plan the documentation.** If the project has documentation (`project.md`):
  which documents does the feature affect (in-code API docs, README, manuals,
  changelog, external documents)? Fill in "Documentation impact" and give each
  WP its "Documentation" field, so documentation is written together with the
  code and not at the end. External documents are noted – they are updated by
  hand.
- **Make acceptance criteria testable.** "Function X returns `ERR_TIMEOUT` on
  timeout" instead of "robust error handling".
- **Set the test type per WP:**
  - `unit` – tests stay in the project and run with the test command from `project.md`.
  - `hw` – temporary test on real hardware. The test code is not committed but
    stored under `.hwtest/`; the user flashes and runs it (or an automated HW
    test command from `project.md` that can be repeated by hand). Describe what
    is observed/measured and what counts as passed.
  - `none` – only with a reason (e.g. pure configuration, documentation).
  - Combinations are allowed (`unit + hw`).
  If `project.md` has no test command, `unit` is only possible after clarification.

## 4. Have the requirements checked

Call the agent `dev-workflow:requirements-checker` in mode `concept` (path to
`concept.md`). It checks whether every requirement is testably worded and covered
by WPs and evidence, and whether there are contradictions. Fix gaps in the
concept before presenting it to the user; include anything only the user can
decide in the summary.

## 5. Align and approve

Give the user a short summary: architecture in 3–5 sentences, requirements (or
"no formal requirements"), list of WPs with requirements, test type and
documentation, the peaks the WP sizes are based on (or "no earlier peaks"),
affected external documents, result of the requirements check, open points.
Revise until they are satisfied. In a headless session the question ends the
session: the concept stays `draft`, and `/dev-workflow:feature-concept <feature-name>`
with the approval or the changes continues from it.

Only on explicit approval:
- Set `Status: approved` in `concept.md`.
- Create `progress.md` in the feature folder: one row per WP with status `open`
  (template in the `feature-implement` skill).
- If feature documents are to be committed according to `project.md`: create
  the feature branch (convention from `project.md`) and commit the concept.
- Name the next command and stop – the session ends here, without starting a
  WP: `/dev-workflow:feature-run <feature-name>` if `Mode` in "Sessions" is
  `orchestrated`, else `/dev-workflow:feature-implement <feature-name>` (it
  starts with WP-1). Mention this session's context peak
  (`.workflow/runs/context-${CLAUDE_SESSION_ID}.txt`, `peak unknown` without it).

Do not start implementing without approval, even if it seems obvious: the
concept is the yardstick for all following checks.
