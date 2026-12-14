# Progress: <feature name>

- Branch: <feature/...>

| WP | Title | Requirements | Test type | Status | Tests/checks | Concept | Requirements checked | Documentation | Quality gate | Session | Context peak |
|---|---|---|---|---|---|---|---|---|---|---|---|
| WP-1 | <title> | REQ-1 | unit | open | – | – | – | – | – | – | – |

Status: open | in progress | blocked | done
Session: id of the WP's last session (`claude --resume <id>`). Context peak: highest
peak of its sessions, `<n> %` of the window, plus `handed over` or `compacted` if
a session hit the guard or auto compaction.

## Pending external updates

Requirement sources and external documents that must be updated by hand.
An item stays open until the user confirms it is done.

| Kind | Item (REQ / document) | What needs to change | Source/location | Done? |
|---|---|---|---|---|

## Log

### WP-1 – <date>

#### Handoff

- Status: in progress | blocked | done
- Resume at: preparation | implement | tests | reviews | gate | finish-up | –
- Start commit: <sha>
- End commit: <sha>
- Open decisions: <… | none>
- Sessions: <session id: peak <tokens> of <window> (<n> %), ended | handed over | compacted>, one per session
- Next command: </dev-workflow:feature-implement <feature> | /dev-workflow:feature-run <feature> | what the user has to do first>

#### Result

- Commits: <sha short description, …>
- Unit tests: <n passed / command>
- Local checks: <name: clean | n new findings (advisory)>
- HW test: <test in .hwtest/<feature>/WP-1/, run by <user|command>, result: passed/failed, observation>
- Concept check: OK | deviations: <…>
- Requirements: OK | violated: <…> | change: <REQ-x, decided on …> | no formal requirements
- Documentation: updated <files> | checked: OK | incorrect/incomplete: <…> | external to-dos: <…> | n/a
- Quality gate: passed | failed (attempt <n>) – blockers/notes: <…> – risk for following WPs: <…>
- Next: confirmed by user | automatic
- Open / notes: <…>

### Finish – <date>

#### Handoff

- Status: open | in progress | done
- Resume at: <step> | –
- End commit: <sha>
- Open decisions: <… | none>
- Sessions: <session id: peak <tokens> of <window> (<n> %), ended | handed over | compacted>, one per session
- Next command: <push and PR commands for the user | /dev-workflow:feature-implement <feature> finish>

## Orchestrator log

`feature-run` appends one line per unit it ran; stays empty in manual mode.

- <date time> <WP-n | finish> run <k>: <summary line of run_unit.py> → <status after the run>
