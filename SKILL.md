---
name: make-user-manuals
description: Creates interactive, on-brand PDF user manuals (one per user role) for a web app or website from its codebase (a GitHub repo or a local folder), links them inside the app (opens in a new tab, downloadable) and writes a WORKLOG.md of every decision. Use when asked for a user manual, user guide, help PDF or handbook for an app or site.
---

# Make User Manuals

You get a **codebase** (a GitHub repo or a folder on the computer). You produce interactive PDF user manuals that look like the app, link them inside the app, and document everything you did in the codebase.

`SKILL_DIR` = the folder this file is in. Its `scripts/` and `templates/` are your tooling.

## Non-negotiables

1. The output is **PDF**.
2. The PDF is **very interactive** (see "Interactivity").
3. It is **aesthetic, and its aesthetic matches the app**: fonts, colours, shapes, borders, shadows, icons, logo and tone of voice all come from the app's own code.
4. **One manual per user role.** If there's one role, make one manual. With several roles:
   - A **logged-out visitor is not a role.** Fold the logged-out experience into the customer / end-user manual.
   - **Near-identical roles merge** into one manual (e.g. Admin + Super Admin), with the differences in `role` callouts ("Super Admin only").
5. A **link to each manual is placed in the app** at an appropriate spot. Prefer the footer, next to the other links. If there's no footer, you choose the spot (see `references/link-placement.md`).
6. Clicking the link opens the manual **in a new tab**.
7. The manual is **downloadable**: put a download icon next to the link.
8. A **`manuals/WORKLOG.md`** in the codebase, next to the PDFs, documents what you inspected, what you decided and why, what you were unsure about, and the user's answers. Write it as you go (see `references/worklog-template.md`).

## House rules (from the user's feedback; follow them every time)

- **Ask every time who the manual is "Prepared by"** (a company, a person, or no credit line). Never reuse an earlier answer.
- **The codebase only gets what the app needs:** the PDFs, the code for the links and the routes that serve the PDFs, and `WORKLOG.md`. **The PDFs and WORKLOG.md live together in one folder, `<codebase>/manuals/`**, and nowhere else (no `docs/` folder). That folder must **not** be publicly served, because WORKLOG.md lists bugs, including security issues. The routes serve only the named PDFs. If the stack can only serve the PDFs from a public folder (e.g. a static site or an SPA with no backend), raise it at Checkpoint 1 and ask where WORKLOG.md should go. **Never** put this skill's tooling or the manual's source (templates, CSS, screenshots, fonts, capture or check scripts, the agent itself) in the codebase. That all lives in the WORK folder.
- **Deliverables go into the repo** (branch, commit, push, PR), **not as chat attachments.** Show progress with short text and paths.
- **App version on the cover = the app's name and version only** (e.g. "Quizles V1"). No commit hashes on the manual; record the base commit in WORKLOG.md instead.
- **Screenshot markers are plain bold numbers. No circles or badges.**
- **No big empty space at the bottom of pages.** `build.py` auto-fits every page. If it still reports a page as sparse, **add genuinely useful content** (quick-reference table, checklist, worked example, FAQ, cheat sheet) or merge pages. Never pad.
- **Don't fix the app's bugs** unless asked. Document how the app actually behaves, and list every bug in WORKLOG.md with severity, evidence, likely cause, and how the manual handles it.
- **Never print default or real credentials** in a manual. Never put real people's data in screenshots.

## Folders

| Name | What | Where |
|---|---|---|
| CODEBASE | The app. You change only what the house rules allow. | The repo clone or the user's folder |
| WORK | Everything needed to *make* the manuals | **Outside** the codebase: `~/user-manual-work/<project>/` |

WORK layout (start from `templates/` and `examples/quizles/`):

```
manual.config.json      copy of templates/manual.config.example.json, filled in
capture.py              this app's screenshot flows (uses scripts/shots.py)
verify_links.py         this app's link checks (uses scripts/linkcheck.py)
src/theme.css           the app's look: tokens + overrides (start from templates/theme.example.css)
src/fonts/              the app's font files (when the licence allows bundling)
src/<role>.html.j2      one template per manual (start from templates/manual.example.html.j2)
src/screens/            screenshots + figures.json (written by capture.py)
dist/                   built PDFs
app-run/                throwaway copy of the app/DB used for running and screenshots (optional)
```

Setup, once per machine: `pip install -r SKILL_DIR/scripts/requirements.txt`, then `python -m playwright install chromium`.

Project scripts (`capture.py`, `verify_links.py`) find the skill's helpers through `SKILL_DIR/scripts`: set the environment variable `MAKE_USER_MANUALS_DIR` to SKILL_DIR, or write the path into the script (see `examples/quizles/capture.py`).

## Workflow: three phases, two checkpoints

At a checkpoint, **stop and wait for the user's answers.** If you're running as a subagent and can't ask, return the checkpoint report as your result; you'll be resumed with the answers. Never guess checkpoint answers.

If the codebase already has `manuals/WORKLOG.md`, read it first. It's a re-run: keep the earlier answers and decisions unless the user changes them, and update the manuals instead of starting over.

### Phase 1: Inspect, then Checkpoint 1

1. **Get the code.** For a GitHub repo, clone it. Create the branch `add-user-manuals` (add a suffix if it exists) before changing anything; never work on the default branch.
2. **Detect the stack.** Read the manifests, lockfiles, task runners, CI and README to find the install, run, seed, lint, test and build commands. Don't assume a framework.
3. **Find the roles.** Look at auth middleware and guards, role enums, RBAC tables and migrations, seeds, policies, conditional UI and admin-only routes. Record each role's screens and actions with file:line evidence. Apply the merge rules.
4. **Extract the look from the source:**
   - fonts actually loaded (and fonts that are referenced but never loaded)
   - colours (count usages; the most-used ones are the palette)
   - radii, borders, shadows
   - the icon set or glyphs
   - the logo
   - the tone of the UI copy

   These become `src/theme.css`.
5. **Map the content** per manual: quick start → task chapters → screen-by-screen reference → FAQ → quick reference → glossary.
6. **Plan link placement and serving** (`references/link-placement.md`): which file, which spot, the link text, who sees it, and the route that serves each PDF.
7. **Checkpoint 1.** Start WORKLOG.md, then report and ask:
   - the stack and run commands
   - the roles found (with evidence) and the proposed manuals
   - the extracted look (palette, fonts, shapes)
   - each manual's table of contents
   - the link placements
   - how you'll get screenshots (staging URL plus test accounts, or run locally with seed data and fake accounts)
   - anything missing (env vars, external services, blocked network hosts)
   - **"Who should the manual be Prepared by?"**
   - bugs noticed so far, and whether they're to be documented or fixed (default: document)
   - push access, if the code is on GitHub

### Phase 2: Capture, write, build, verify, then Checkpoint 2

1. **Run the app.**
   - A staging URL with test accounts is used as given.
   - A local folder runs locally with its own seed data.
   - A repo with no staging site runs locally, and you create **fake** accounts, one per role, through the app's own registration or admin flows.

   Run from a throwaway copy (`WORK/app-run`) when the run changes the database or needs local-only stubs. Stubs and test data never reach the codebase. **Stop the server before swapping its database file** (an open SQLite handle ends up "read-only").
2. **Verify behaviour before describing it.** Drive each flow (add, edit, delete, error cases) and check the result, by querying the database or re-reading the page. Every claim in a manual must trace to code you read or behaviour you observed. Mark anything inferred as inferred in WORKLOG.md.
3. **Screenshots.** Write `WORK/capture.py` with `scripts/shots.py` (`Shooter.capture`, `union_clip`, `narrow`).
   - Use a 1280×860 viewport at `device_scale_factor=2`.
   - Use **one marker per element you'll explain, in the order you'll explain it.**
   - Crop tight around small forms (`union_clip`).
   - Use `full_page=True` so fixed headers stay at the top. Use `narrow()` when fixed side elements end up far from centred content.
   - Re-run the script after the links go in, so the screenshots show them.
4. **Write the manuals** in `WORK/src/<role>.html.j2` using `macros.html.j2` (see "Page recipe").
5. **Build:** `python SKILL_DIR/scripts/build.py --work WORK`. It fails on overflow or broken links and reports sparse pages. Fix the template, then rebuild.
6. **Verify the PDFs:**
   - `python SKILL_DIR/scripts/verify_pdf.py WORK/dist/*.pdf`: no broken links, all fonts embedded, sensible bookmarks.
   - `python SKILL_DIR/scripts/contact_sheet.py <pdf> WORK/sheets`: **look at every page** for empty space, misplaced numbers, clipped text and stray fonts. Use `--pages 4-6 --dpi 80` for close-ups.
7. **Checkpoint 2.** Report the page counts, the verification results, and anything you're unsure of. The manuals are reviewed in the repo or from WORK paths, not as chat attachments. Apply the user's change requests (each round is an "Iteration"; log it in WORKLOG.md) until they approve.

### Phase 3: Integrate, verify, deliver

1. `python SKILL_DIR/scripts/build.py --work WORK --publish` copies the PDFs to their `publish` paths: `<codebase>/manuals/`, the same folder as WORKLOG.md.
2. Add the routes and link markup, following the app's own conventions (`references/link-placement.md`). Add no new dependencies.
3. Write `WORK/verify_links.py` with `scripts/linkcheck.py` and run it against the running app. For **each role**, check:
   - which manuals that role can open, and that the others are refused
   - `WORKLOG.md` (and every PDF) has no public URL, e.g. `/manuals/WORKLOG.md` returns 404
   - each link opens in a new tab (`target="_blank" rel="noopener noreferrer"`)
   - each download icon saves a real PDF with a readable name
   - no page shows a link that role mustn't see
4. Run the codebase's own linter, type-checker, tests and build. If it has none, say so.
5. Finish WORKLOG.md (answers, decisions, bugs, verification, files changed). Commit on the branch, push, and open a PR (on GitHub: `gh api repos/<owner>/<repo>/pulls`). For a local folder, commit on the branch and don't merge.
6. Final report: the manuals, where each link is, the verification results, and open items. Keep it short.

## Interactivity (only what works in browser PDF viewers)

The manual opens in a browser tab, so use only features that Chrome, Edge, Firefox and Safari's viewers support. **Don't** rely on PDF JavaScript, video, layers or animation.

`build.py` and `macros.html.j2` already provide:
- a bookmark panel that opens by default (headings become bookmarks: h1 chapter, h2 section, h3 sub-section)
- a clickable Contents page and an **"I want to…" task index**, with page numbers filled in automatically
- a **nav bar on every page** (brand → cover, Contents, I want to…, Glossary)
- **annotated screenshots** where each number links to its explanation and back
- **real fillable checkboxes** on checklists
- "See also" cross-links

Add deep links to the live app only when there's a public URL.

## Page recipe

Every page is a fixed A4 sheet: `{% call u.page('Chapter name') %} … {% endcall %}`. This gives a per-page nav bar that names the current chapter.

1. **Cover**: brand or logo, "User Manual", role, the app's tagline, a "Start here" link, chapter chips, and a meta box (who it's for, Prepared by, manual version and date, app version)
2. **Contents** + "I want to…" task index (+ a journey strip or capability table if there's room)
3. **Quick start**: 3–6 steps + a checklist + key rules
4. **Chapters**: screenshot + legend + steps + callouts (`tip`, `good` = "Good to know", `warn`, `role`)
5. **FAQ & troubleshooting**: from real error messages and the quirks you found
6. **Quick reference** table + **Glossary**
7. **Back cover** with the Prepared-by details

Writing:
- Match the app's tone, and use its exact UI labels and messages.
- Describe broken or odd behaviour neutrally ("In this version, …"), with a workaround.
- Keep security holes out of the manuals; they go in WORKLOG.md.

## Pitfalls already solved (don't rediscover them)

- **Headings with `text-shadow` print doubled in bookmarks.** `build.py` rewrites the bookmark titles from the real heading text.
- **Headless Chromium has no PDF viewer.** It downloads the PDF instead of loading it, so `linkcheck.opens_in_new_tab` checks the new tab's request.
- **Download filename:** Chromium ignores `download="Nice Name.pdf"` for a static file served without `Content-Disposition`. Serve PDFs through a small route with `Content-Disposition: inline; filename="<App> User Manual - <Role>.pdf"`. This also keeps role-restricted manuals off public URLs.
- **Download tests** must run in a fresh browser context, or a download from an earlier new-tab test is picked up.
- **Markers on wide elements** are placed using the box of the element's text (built in). Markers that would overlap are nudged apart (built in).
- **Fixed headers and timers** land in the middle of full-page captures unless the viewport is grown first (`full_page=True` does this).
- **Fonts:** embed the app's real font files (woff2, latin subset). Symbols outside the subset (→, emoji, kaomoji) fall back to system fonts; wrap decorative ones in `<span class="k">`.
- **Network:** CDNs, Google Fonts and hot-linked images the app loads may be blocked in a sandbox. Ask the user to allow the hosts rather than faking assets, and re-take the screenshots once they load.
- **GitHub:** "push refused" means the Claude GitHub App needs access to that repo. Ask the user. Don't work around it.
