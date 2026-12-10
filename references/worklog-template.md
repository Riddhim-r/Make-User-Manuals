# User Manual: Work Log (<App name>)

<!-- Lives in the codebase at manuals/WORKLOG.md, in the same folder as the PDFs. Write it AS YOU GO, not at the end.
     It is the only manual-related document committed to the codebase. That folder is not publicly served. On a re-run, read it first. -->

| | |
|---|---|
| Skill | `make-user-manuals` (not stored in this codebase) |
| Repository / folder | `<owner/repo or path>`, base commit `<sha>` |
| Branch | `add-user-manuals` |
| Prepared by | <answer from Checkpoint 1> |
| Status | <current phase / complete> |

## 1. Summary
| Manual | Pages | Covers | File | URL | Who can open it |
|---|---|---|---|---|---|

Where the links are: …

## 2. User answers (as given)
**Checkpoint 1 (<date>):** quote each answer.
**Checkpoint 2 / Iteration N (<date>):** quote each request, and say where it was handled (decision number).

## 3. Inspected
### 3.1 Code and configuration
| What | What I learned (with file:line) |
|---|---|
### 3.2 The running app
How it was run (stubs, throwaway copies) and every flow driven:
| Flow | Observed result (and how it was confirmed: DB query, page re-read) |
|---|---|
### 3.3 Environment
Network hosts blocked or allowed, access problems.

## 4. Roles and screens
| Role | How the code tells them apart | Screens |
|---|---|---|
Merges and folds (visitor → customer; near-identical roles), with the reason.

## 5. Decisions
| # | Decision | Why | Alternatives considered |
|---|---|---|---|
Cover at least: the role list, the palette (with usage counts), fonts, shapes, page format, layout approach, screenshot method, content rules, credentials policy, link placement, serving and protection, the version line, and what is and isn't in the codebase.

## 6. Unsure / assumptions
| # | Item | Current assumption | How to confirm |
|---|---|---|---|

## 7. Test accounts (local only)
| Username | Password | Role | Created by |
|---|---|---|---|
State that they exist only in throwaway data.

## 8. Verification
### 8.1 The PDFs (build checks + verify_pdf.py + every page looked at)
| Check | <Manual 1> | <Manual 2> |
|---|---|---|
### 8.2 The links in the app (link-check script against the running app): N/N passed
### 8.3 Repository tooling (lint, type-check, tests, build, or "none exist")

## 9. Bugs and quirks found (not fixed unless asked)
| # | Severity | Where | What happens | Evidence | Likely cause | How the manual handles it |
|---|---|---|---|---|---|---|
Severity: High = data loss, security or a crash on a common action · Medium = a feature doesn't work · Low = cosmetic or an edge case.

## 10. Files changed
| File | Purpose |
|---|---|
**Not in the codebase (by design):** the manual's source and tooling, stubs, throwaway data.
**To update the manuals later:** run the skill on this codebase again; it reads this log first.

## 11. Open items
