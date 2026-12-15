# CLAUDE.md

## What this is

Claude Code plugin marketplace `entwicklung-workflow` with one plugin, `dev-workflow`
(`plugins/dev-workflow/`): skills and agents for the feature, PR review and bugfix workflows.
Users install it with `claude plugin marketplace add` and
`claude plugin install dev-workflow@entwicklung-workflow`; `README.md` is the user guide.

Active plan: `doc/plans/session-per-work-unit.md`. Read it before the next work package.

## Build and test

- Nothing to build. Check the plugin with `claude plugin validate plugins/dev-workflow`.
- Script tests: `python -m unittest discover -s tests -t .` (from WP1 of the plan on).
- Skill changes are checked by headless runs in a sandbox repository outside this repository,
  with the plugin loaded through `--plugin-dir plugins/dev-workflow` (see the plan).

## Rules for Claude

### General

- Everything that lands in the repository is English: code, comments, commit messages, docs.
  The chat follows the user's language.
- Before implementing, read how the surrounding code already solves the same kind of thing
  (structure, naming, error handling, patterns, tests, comments) and follow it. Don't bring in a
  new pattern or library unasked; if one seems better, propose it. Written rules (this file,
  the skills) win where they explicitly decide.
- A feature without a concept: ask whether to work one out together before writing code.
- A larger feature (several steps, sessions or repositories) with a concept but no
  implementation plan: ask whether to write the plan first (skill `concept-and-plan`).
- Implementation plans are working material. When the work is done, before the merge, remind
  the developer to remove the plan from the repository.
- Concepts and docs that describe how the project or library behaves follow the
  implementation: when the behaviour changes, update them in the same change.
- Change only what the task names. Report other findings instead of fixing them. Remove debug
  code before handing over.
- Comments: what the reader needs to use the code correctly, nothing more. In a body only the
  non-obvious why (skill `code-comments`).
- Git: Claude does not commit, push, tag or merge into remote branches. It proposes the commit
  message (skill `commit-message`) and the exact commands.
- Claude may configure, build and run tests in a build tree of its own; it does not
  reconfigure or wipe a developer's build tree.

### Project

- Agents that need a shell list both `Bash` and `PowerShell` in `tools:`: Windows CLI sessions
  only have `PowerShell`.
- A change meant to reach installed copies raises `version` in
  `plugins/dev-workflow/.claude-plugin/plugin.json`, so `claude plugin update` picks it up.
- Concepts in `doc/concept/` and plans in `doc/plans/` are Markdown working documents; the
  user guide is `README.md`.
