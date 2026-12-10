# Make-User-Manuals

Give it a codebase (a GitHub repo or a folder on your computer). It produces **interactive PDF user manuals that look like the app**, one per user role, **links them inside the app** (they open in a new tab and can be downloaded), and writes a `WORKLOG.md` of everything it inspected, decided and wasn't sure about.

It's packaged two ways from the same instructions:
- a **skill**: this whole folder (`SKILL.md` + `scripts/` + `templates/` + `references/` + `examples/`)
- a **Claude Code subagent**: `agents/user-manual-writer.md`, a thin wrapper that loads the skill

## What ends up where

| In the app's codebase (committed on an `add-user-manuals` branch + PR) | In a work folder outside the codebase (`~/user-manual-work/<project>/`) |
|---|---|
| **One folder, `manuals/`**: the PDFs (`user-manual-<role>.pdf`) and `WORKLOG.md` | Templates, theme, fonts, screenshots |
| The link markup + small routes that serve the PDFs | Screenshot and link-check scripts |
| | Built drafts, throwaway app copies, stubs |

Nothing from this skill is ever added to the app's codebase. `manuals/` isn't publicly served (the routes send only the named PDFs), so the work log's bug list stays private.

## Install

The folder **must be named `make-user-manuals`** (the name in `SKILL.md`).

**As a skill (Claude Code):**
```bash
git clone https://github.com/Riddhim-r/Make-User-Manuals ~/.claude/skills/make-user-manuals
```
On Windows that's `C:\Users\<you>\.claude\skills\make-user-manuals`. Any skills folder your AI tool reads works too, e.g. `C:\Users\<you>\coding_ai\skills\make-user-manuals`.

**As a Claude Code subagent** (install the skill as above too):
```bash
cp ~/.claude/skills/make-user-manuals/agents/user-manual-writer.md ~/.claude/agents/
```

**Python tools (once per machine):**
```bash
pip install -r ~/.claude/skills/make-user-manuals/scripts/requirements.txt
python -m playwright install chromium
```

## Use

In Claude Code, inside or next to the app:
- **Skill:** "Make user manuals for this app", or `/make-user-manuals`
- **Subagent:** "Use the user-manual-writer agent on https://github.com/<you>/<repo>"

It works in three phases and stops twice for your input:
1. **Inspect → Checkpoint 1.** You get the stack, the roles, the extracted look, a table of contents per manual, and the link placement. It asks who the manual is **Prepared by** (every time), how to get screenshots, and what to do about bugs it found.
2. **Capture + build → Checkpoint 2.** It runs the app, takes annotated screenshots, builds and verifies the PDFs, and you review them (iterate as much as you like).
3. **Integrate.** It adds the links, verifies them in the running app, commits, pushes and opens a PR.

## Use it in other AI tools

The instructions are plain Markdown. Point your tool at `SKILL.md`:

| Tool | How |
|---|---|
| Cursor | Add `.cursor/rules/make-user-manuals.mdc` with `alwaysApply: false`, a description like "Use when asked for a user manual", and the body `Follow @<path>/make-user-manuals/SKILL.md` |
| GitHub Copilot (VS Code) | Create a prompt file `.github/prompts/user-manual.prompt.md` that says "Follow <path>/make-user-manuals/SKILL.md", then run it from chat with `/user-manual` |
| Codex CLI, Gemini CLI and other `AGENTS.md` readers | Add to the project's `AGENTS.md`: "When asked for a user manual, follow `<path>/make-user-manuals/SKILL.md`" |
| Anything else | Paste `SKILL.md` as the task instructions; the scripts are plain Python |

Tools that can't pause mid-task just ask the checkpoint questions in chat.

## What's inside

```
SKILL.md                          the playbook: rules, phases, checkpoints, page recipe, solved pitfalls
agents/user-manual-writer.md      Claude Code subagent wrapper
scripts/
  build.py                        templates -> auto-fitted A4 pages -> interactive PDF (bookmarks, links, checkboxes)
  shots.py                        annotated screenshots of the running app (markers measured from the DOM)
  linkcheck.py                    helpers to test links in the app (new tab, download, access rules)
  verify_pdf.py                   link / font / bookmark / form-field report for finished PDFs
  contact_sheet.py                render pages to images to review every page
  requirements.txt
templates/
  base.css                        page frame + components, styled by tokens
  theme.example.css               the tokens a project sets from the app's own look
  macros.html.j2                  page, screenshot + legend, callouts, checklist, contents entries
  manual.example.html.j2          skeleton manual (cover -> back cover)
  manual.config.example.json      per-project settings
references/
  link-placement.md               where links go + how to serve PDFs per framework (Flask, Django, Express, Next.js, Laravel, ASP.NET, PHP, WordPress, static)
  worklog-template.md             the WORKLOG.md structure
examples/quizles/                 a complete real project (Flask, 2 roles)
AGENTS.md (+ CLAUDE.md, .cursor/, .github/)   rules for AI tools editing THIS repo
```
