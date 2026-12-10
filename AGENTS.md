# AGENTS.md

This is the single source of truth for every AI coding agent working in this repository: Claude Code, Cursor, GitHub Copilot, Codex, Gemini, Aider, or any other.
Tool-specific files (`CLAUDE.md`, `.cursor/rules/general.mdc`, `.github/copilot-instructions.md`) only point here. Change rules here, never there.

---

## 1. Detect the stack before writing code

Do not assume a language, framework, package manager or toolchain. Find out first, every session.

1. List the repository root and read whichever of these exist (the list is not exhaustive; read any build or config manifest you find):
   - Package/dependency manifests: `package.json`, `pyproject.toml`, `requirements*.txt`, `Pipfile`, `Cargo.toml`, `go.mod`, `pom.xml`, `build.gradle*`, `*.csproj`, `*.sln`, `composer.json`, `Gemfile`, `mix.exs`, `pubspec.yaml`, `deno.json`
   - Lockfiles, to identify the package manager actually in use (e.g. `pnpm-lock.yaml` vs `package-lock.json` vs `yarn.lock`; `poetry.lock` vs `uv.lock`)
   - Task runners and scripts: `Makefile`, `justfile`, `Taskfile.yml`, `scripts` sections in manifests, `bin/` or `scripts/` folders
   - Lint, format and type-check config: `.editorconfig`, linter/formatter dotfiles, type-checker config
   - CI pipelines (`.github/workflows/`, `.gitlab-ci.yml`, etc.). These show the exact commands the project treats as "passing".
   - `README*`, `CONTRIBUTING*` and any `docs/` setup notes
2. From these, write down for yourself:
   - the language(s), framework(s) and runtime version(s)
   - the install, build, run, lint, format, type-check and test commands
   - folder layout and naming conventions
3. If a command can't be found, look in CI config before inventing one. If it still can't be found, say so instead of guessing.

## 2. Follow existing patterns and keep diffs small

- Match the surrounding code's style, naming, file structure, error handling and test style. Consistency with the codebase beats your personal preference.
- Before adding a new helper, search for an existing one that does the job.
- Make the smallest change that fully solves the task. Don't reformat, rename or refactor unrelated code.
- **Don't add dependencies without approval.** If a new package, tool or service seems necessary, stop and ask, saying what it is, why it's needed and what the alternative without it would be.
- Never commit secrets, credentials, `.env` files or generated build output unless the repository already tracks that kind of file on purpose.
- Don't edit lockfiles by hand. Change them only through the package manager.

## 3. Plan before touching more than 2 files

If a change will modify or create **more than 2 files**, first post a brief plan with:

- the files you will touch, and why
- the approach in a few bullet points
- risks or open questions

Then proceed, unless the plan raises a question only the user can answer. Changes to 1–2 files need no plan.

## 4. Self-verify until green

After making changes, run the repository's **own** tooling. Use the commands you found in step 1 and don't substitute your own.

1. Formatter (when the project uses one)
2. Linter
3. Type-checker (when the project has one)
4. Test suite: the relevant tests first, then the full suite if it's reasonably fast
5. Build, when the change could affect it

If anything fails, fix it and re-run. Repeat until everything passes. Fix the root cause. Never skip, delete, weaken or mark tests as expected-to-fail just to get to green.

If a check was already failing before your change, say so with evidence, such as running it on the untouched code, and don't try to hide it.

If the repository has no linter, type-checker or tests, say that plainly in your summary. Then verify by actually running or exercising the changed code.

## 5. Report

Finish with a short summary covering:

- what changed, by file
- which verification commands you ran and their results
- anything left undone, assumed or uncertain
