# Review: <PR id> – <title>

- Date: <…>
- Author: <…>
- Base / head: <base branch> @ <merge-base sha> … <head sha>   ← reviewed head commit
- Entry: A (own feature) | B (colleague request) | C (changes requested on own PR)
- Depth: light | standard | full – <reason> | – (entry C)
- Kind: first review | re-review | new round of requests (previous: <file>, head <sha>)
- Reference: concept.md | bug.md | PR description/ticket | review threads
- Discussion: read – <n> reviews, <n> line threads (<n> open) | not available – <reason>
- Merged: no | yes, as <sha> – comments are an addendum; later commits on the PR's files: <none | …>

## Handoff

- Status: in progress | done
- Resume at: preparation | depth | environment | checks | report | selection | fix | –
- Review environment: <path | none>
- Selection (entries A, C): <finding numbers to fix, decisions on concept/requirements, given in <session | invocation> | none | open | –>
- Open decisions: <… | none>
- Sessions: <session id (review | fix): peak <tokens> of <window> (<n> %), ended | handed over | compacted>, one per session
- Next command: </dev-workflow:pr-review <PR> | what the user has to do first>

## Recommendation (entries A, B)

**<ready to merge | ready once CI/HW evidence is in | changes required | needs fundamental discussion>**

<2–3 sentences of reasoning>

## Blockers

1. 🔴 **<short title>** — `<file:line>`
   <problem, why it matters, evidence> → suggestion: <…>

## Notes

- 🟠 | 🟡 | ⚪ `<file:line>` <…>

## Requested changes (entry C)

| # | Thread (`file:line`, by) | Request | Verdict | Evidence | Fixed in |
|---|---|---|---|---|---|
| 1 | `<file:line>`, <login> | <…> | implement \| argue against \| absolute edge case \| duplicate of <n> | <failing test, file:line, …> | <sha \| –> |

## Requirements

| REQ | Implemented in | Evidence | Status |
|---|---|---|---|

<or: No formal requirements – checked against <reference> | not checked (depth light)>

Requirement sources and external documents still to update: <…>

## Tests and checks

| What | Result |
|---|---|
| CI / remote checks (<job>, commit <sha>) – without remote CI: local test-runner run on <sha> | |
| Build | |
| Unit tests | |
| Local checks (new findings) | |
| HW regression / HW evidence | |
| Documentation (complete, correct) | |
| Snippets for language facts (compiler or runtime) | |

## Not checked

- <e.g. due to depth, missing access, missing HW evidence>

## Re-review: status of previous findings

- <finding> — fixed | open | no longer relevant

## Already discussed

- `<file:line>` <who>, open | resolved | contradicted — <assessment, e.g. counter-argument holds, fix missing in the head → no. 3>

## Resolve conversation

- `<file:line>` opened by <login> — <why it is settled> (after reply no. <n>)

## Outside the PR

- `<file:line>` <bug in untouched code> — for a separate ticket

## Deliberately left out

- <finding> — <harmless because … | absolute edge case: the condition that excludes it>

---

<!-- Every block below also goes into the chat, in full, at the end of the unit that wrote it. -->

## Comments to copy (entry B)

### Summary comment

````markdown
<short summary for the PR: overall impression, key points, request for HW evidence if needed>
````

### 🔴 1 — `<file:line>`

````markdown
**Problem:** <what is wrong, in one or two sentences>

**Background:** <why: a concrete scenario with values, the evidence (file:line, rule, language fact and what it was checked with), the consequences>

**Suggestion:** <concrete change; code as a fenced block>
````

### 🟡 2 — `<file:line>` ↩ reply in the thread by `<login>`

````markdown
<reply that addresses the open point or the counter-argument directly; a commit as [`<short sha>`](<commit URL>)>
````

## Replies to paste (entry C)

### 1 — `<file:line>` ↩ thread by `<login>`

````markdown
<implemented, once the fix commit exists: what changed, commit [`<short sha>`](<commit URL>), the new tests and that they fail without the change · argued against: the counter-argument with evidence · duplicate: Same comment as on line <n>; answered there ([`<short sha>`](<commit URL>)).>
````
