# Review: <PR id> – <title>

- Date: <…>
- Author: <…>
- Base / head: <base branch> @ <merge-base sha> … <head sha>   ← reviewed head commit
- Entry: A (own feature) | B (colleague request)
- Depth: light | standard | full – <reason>
- Kind: first review | re-review (previous: <file>, head <sha>)
- Reference: concept.md | PR description/ticket

## Handoff

- Status: in progress | done
- Resume at: preparation | depth | environment | checks | report | selection | fix | –
- Review environment: <path | none>
- Selection (entry A): <finding numbers to fix, decisions on concept/requirements, given in <session | invocation> | none | open | –>
- Open decisions: <… | none>
- Sessions: <session id (review | fix): peak <tokens> of <window> (<n> %), ended | handed over | compacted>, one per session
- Next command: </dev-workflow:pr-review <PR> | what the user has to do first>

## Recommendation

**<ready to merge | ready once CI/HW evidence is in | changes required | needs fundamental discussion>**

<2–3 sentences of reasoning>

## Blockers

1. **<short title>** — `<file:line>`
   <problem, why it matters> → suggestion: <…>

## Notes

- `<file:line>` <…>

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

## Not checked

- <e.g. due to depth, missing access, missing HW evidence>

## Re-review: status of previous findings

- <finding> — fixed | open | no longer relevant

---

## Comments to copy (entry B only)

### Summary comment

<short summary for the PR: overall impression, key points, request for HW evidence if needed>

### `<file>` line <n>

<comment: what, why, suggestion>

### `<file>` line <n>

<…>
