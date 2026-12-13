# Workflow configuration

> Read by the dev-workflow skills and agents. Edit freely.
> **What is written here takes precedence over the skills' defaults.** The skills
> only define the process; commands, locations and tools come from here.
> Sections may be added, renamed or left out.
> Empty fields mean: does not exist in this project.
> Never put passwords or tokens here – only names of environment variables or
> CLIs that are already logged in.

## Languages

- Conversation with the user: German
- Everything else (documents, code, code comments, commit messages, PR texts, review reports): English

## General

- Feature documents location: docs/features
- Bug documents location: docs/bugs
- Commit feature/bug documents: yes | no
- Ticket system / CLI (read-only): <e.g. Jira + jira-cli, GitHub issues + gh, none>
- Conventions / style guide: <e.g. CLAUDE.md, .clang-tidy, path to coding guideline>

## Git

- Base branch: <e.g. main, develop>
- Feature branch: <e.g. feature/<feature-name>>
- Fix branch: <e.g. fix/<bug-id>>
- Commit convention: <e.g. Conventional Commits, ticket prefix, free>
- Commits by Claude: yes | no
- Push: always done by the developer (Claude suggests the command)
- PR platform / CLI: <e.g. GitHub + gh, GitLab + glab, Bitbucket, Azure DevOps + az, none>

## Build

- Build command: <e.g. cmake --build build>
- Preparation (one-time/optional): <e.g. cmake -B build -S .>

## Unit tests

- Test command: <e.g. ctest --test-dir build --output-on-failure>
- Test location: <e.g. tests/>
- Framework: <e.g. GoogleTest, pytest, Unity>

## Checks (static analysis, linters, warnings, formatting)

Any number of entries. Each check runs locally, remotely (CI) or both.

### <name, e.g. clang-tidy>
- Where: local | remote | both
- Local command: <e.g. run-clang-tidy -p build -quiet>
- Changed files only: <command/option, if available>
- Remote: <e.g. Jenkins job "project-pr">
- Fetch remote result: <command that reads status/report, e.g. script or curl with $JENKINS_USER/$JENKINS_TOKEN | empty = user reports the result>
- Rating: new findings block | advisory only

### <another check, e.g. compiler warnings / MISRA / formatting>
- …

## Hardware tests

- Flashing: always done by the developer. Claude never flashes on its own.
- Automated HW test command: <leave empty if there is none; otherwise a command that can also be repeated by hand>
- Location of temporary HW tests: .hwtest  (not committed)
- Notes: <board, debugger, serial port, measurement setup …>

## PR review: environment

- Checkout: worktree | separate folder | current checkout | custom command
- Location: <e.g. ../<repo>-review, C:\review\<repo>\pr-<n> – empty = temporary>
- Setup: <custom command/script, if checkout = custom command>
- Preparation: <e.g. git submodule update --init; required sibling repos/source includes
  and where they must be; environment variables; build directory>
- After the review: clean up | keep

## Documentation

- Exists: yes | no
- In the repo: <e.g. Doxygen comments in code, docs/, README.md, CHANGELOG.md, user manual>
- External (updated by hand): <e.g. Confluence space, wiki, customer specification – empty = none>
- Documentation build/check: <e.g. doxygen with WARN_AS_ERROR, mkdocs build --strict, link check – add it under "Checks">
- Changelog: <file and format | none>

## Hardware documentation

- Datasheets / schematics: <paths or URLs>

## Approvals

- After the concept: always confirmation
- After each work package: confirmation | automatic
  (automatic = the next WP only starts if the quality gate passed and reports no
  risk for following WPs; otherwise the user is asked anyway)

## Project-specific rules

> Applies to all skills and agents. Everything that deviates from or extends the
> default process goes here – e.g. additional review points, different locations,
> standards (MISRA, ISO 26262), things that must never be touched.

- <…>
