---
name: workflow-setup
description: Creates or updates the project-specific workflow configuration (.workflow/project.md) – languages, build and test commands, checks (local/remote CI), documentation, hardware test procedure, Git conventions, PR review environment, locations, approvals, sessions (mode, context threshold and window) and project-specific rules. Use when a project is used with the dev-workflow (feature-concept, feature-implement, pr-review, bugfix) for the first time, when .workflow/project.md is missing, or when the user wants to define build/test commands or workflow settings for a project.
argument-hint: "[optional: notes about the project]"
---

# Workflow setup

> Commands, paths and tools in this skill are defaults only. What
> `.workflow/project.md` says – including "Project-specific rules" – takes
> precedence. Only the process is fixed.
>
> **Languages:** talk to the user in the conversation language from `project.md`
> (default: German). Write everything else in English – documents, code, code
> comments, commit messages, PR texts, review reports.

The skills `feature-concept`, `feature-implement`, `pr-review` and `bugfix` are deliberately
independent of programming language and tooling. Everything that depends on the
project lives in `.workflow/project.md` in the project root. This file is the
single place where build, test, check and hardware test procedures are defined –
so it has to be right.

## Procedure

1. **Check for an existing file.** If `.workflow/project.md` exists, read it and
   ask only about what the user wants to change.

2. **Look at the project before asking.** Determine yourself what can be read
   from the repo, so the user only has to confirm:
   - Build system (CMakeLists.txt, Makefile, package.json, pyproject.toml, Cargo.toml, west.yml, platformio.ini …)
   - Test framework and test directory
   - Existing conventions (CLAUDE.md, .clang-tidy, .editorconfig, linter configs)
   - Checks: linter/analysis configs and CI definitions (Jenkinsfile,
     .gitlab-ci.yml, .github/workflows …) – which checks run locally, which only
     in CI, and with which commands?
   - Git: branch names and commit style from `git log --oneline -20` and
     `git branch -a`, PR platform from `git remote -v`
   - Documentation: in-code API docs (Doxyfile, doc comment conventions),
     docs/, README, CHANGELOG, docs build (mkdocs.yml, conf.py …), references to
     external documentation (wiki, Confluence)
   - Folders with datasheets / hardware documentation
   - Script runtime: the context guard hook and `feature-run` need Python 3.10
     or later. Run `python3 --version`, then `python --version`; a command
     counts only if it exits with 0 and prints `Python 3.10` or later. On
     Windows `python3` may be the Microsoft Store stub, which prints an install
     hint and exits with 9009 – that does not count. If neither counts, tell the
     user: the workflow still runs, but sessions get no warning before their
     context window runs full.

3. **Fill in the template.** Take `templates/project.md` from this skill folder,
   enter what you found and mark assumptions as such.

4. **Align with the user.** Show the filled-in file and ask specifically about
   the gaps – above all:
   - How are hardware tests run? Flashing is always done by the user. Is there an
     automated HW test command that can also be repeated by hand? Only then may
     `feature-implement` start it itself.
   - Remote checks (e.g. Jenkins): is there a way to read the result via a
     command (CLI, script, REST API with credentials from environment
     variables)? If not, the user reports the result. Never write credentials
     into the file.
   - Which check findings block, which are advisory only?
   - May Claude commit? Pushing is always done by the user.
   - PR platform: how can a PR's description and discussion (reviews, line
     threads) be read – CLI, script or API with a token from an environment
     variable? Read-only; comments are always posted by the user.
   - Ticket system: is there a CLI to read tickets (read-only)? Updating tickets
     is always done by the user.
   - Should `.workflow/project.md` and the feature/bug documents be committed
     (visible to colleagues) or stay local?
   - After each work package: wait for confirmation (default) or continue
     automatically once the quality gate passed? The concept always needs
     confirmation.
   - PR review: where should a PR be checked (worktree, separate folder at a
     specific location, current checkout, custom script)? Does the build need
     other sources at fixed locations (sibling repos, source includes,
     submodules)?
   - Documentation: which kinds exist in the repo, which external documents
     have to be kept up to date by hand, is there a changelog? Is there a
     documentation build/check that should run as a check?
   - Sessions: every unit runs in a session of its own. Ask for the mode
     (`orchestrated`: `feature-run` chains the work packages in headless
     sessions; `manual`: each unit names the next command), the permission
     mode for headless units (default `auto`, never `bypassPermissions`), a
     budget per unit in USD (default none; for API-key billing or as a brake),
     the context threshold (default 70 %) and the context window (default
     1,000,000 tokens; the window of the model in use, e.g. 200,000).
   - Are there project-specific rules that deviate from the default process?
     They go into the section of the same name.

5. **Write.** Create `.workflow/project.md`. Add the HW test folder (default
   `.hwtest/`), `.workflow/reviews/` and `.workflow/runs/` to `.gitignore` if
   the project is a Git repo – temporary hardware tests, local review reports,
   run logs and context peaks must not be committed. Ask first if `.gitignore`
   is part of a shared repo and the user may prefer to solve it locally
   (`.git/info/exclude`).

6. **Verify the commands** once through the agent `dev-workflow:test-runner`
   (what to run: `build`, `unit`; it reads them from the file just written).
   Never run build or test commands in this session yourself – not even once to
   try them: their output would fill the context. A command that fails or
   cannot run → show the test-runner's result to the user and fix the line
   together.

Keep the file short. It is read at every workflow step.
