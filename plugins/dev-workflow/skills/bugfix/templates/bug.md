# Bug: <id> – <title>

- Status: reported | reproduced | not reproducible | root cause found | awaiting approval | fix approved | fixed | blocked
- Source: <ticket link / reporter>
- Affected feature / area: <e.g. docs/features/uart-dma, module path>
- Branch: <fix/...>
- Start commit: <sha>

## Handoff

- Resume at: preparation | symptom | reproduce | root cause | fix plan | regression test | fix | checks | finish | –
- End commit: <sha>
- Open decisions: <… | none>
- Next command: </dev-workflow:bugfix <id> | what the user has to do first, e.g. approve the fix plan>

| Unit | Session | Context peak | Ended |
|---|---|---|---|
| analysis | <session id> | <tokens> of <window> (<n> %) | awaiting approval \| fix approved \| waiting for user \| handed over \| compacted \| blocked |
| fix | <session id> | <tokens> of <window> (<n> %) | fixed \| waiting for user \| handed over \| compacted \| blocked |

One row per session; a unit handed over gets a row for each of its sessions.

## Symptom

- Observed: <what happens>
- Expected: <what should happen>
- Environment: <HW revision, firmware/SW version, build config, tools>
- Frequency: always | sporadic (<rate>) | once
- Since: <version/commit if known>

## Reproduction

- Where: host (unit test) | hardware | both
- Steps: <…>
- Result: reproduced | not reproduced | sporadic (<n of m>)
- Evidence: <log excerpt, measurement, test output>

## Analysis

| # | Hypothesis | Evidence for | Evidence against | Status |
|---|---|---|---|---|
| H1 | <…> | <…> | <…> | open / confirmed / rejected |

Diagnostics used: <code reading, git log/blame/bisect, logs, temporary instrumentation in .hwtest/, measurements, errata>

## Root cause

- What: <the actual defect, not the symptom>
- Where: <file:line>
- Why it happens: <mechanism, trigger, conditions>
- Introduced by: <commit/version | unknown>
- Same pattern elsewhere: <file:line … | none found>

## Fix plan

- Options: <minimal fix vs. proper fix, trade-offs>
- Chosen: <option and reason>
- Changes: <files/modules>
- Similar places: <fixed too | out of scope (reason)>
- Requirements impact: <none | REQ-x of <feature> …>
- Documentation impact: <none | …>
- Risk / side effects: <…>
- Regression test: <unit test name | HW test in .hwtest/bugs/<id>/ | not testable because …>
- Approved by user: <date>

## Verification

- Regression test before fix: <failed as expected – output excerpt>
- Regression test after fix: <passed>
- Full test suite: <n passed / command>
- Local checks: <clean | n new findings (advisory)>
- HW test: <run by <user|command>, result, observation>
- Requirements: <OK | violated … | change … | no requirements affected>
- Documentation: <updated <files>, checked OK | n/a>
- Quality gate: <passed | failed (attempt n) – blockers/notes>

## Pending external updates

| Kind | Item | What needs to change | Location | Done? |
|---|---|---|---|---|
| ticket | <id> | root cause + fix summary | <link> | |

## Log

- <date> – <what happened, decisions>
