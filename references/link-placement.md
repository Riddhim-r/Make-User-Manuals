# Link placement and serving

## Where the link goes

| Situation | Put the link |
|---|---|
| The app has a footer | In the footer, next to the other links, using the same markup and classes |
| No footer, public site | Add a slim footer to the landing / home page in the app's style (border colour, link colour, fonts) |
| Role-specific manual | **Inside the logged-in area for that role only**: a help icon or "Help" item in its header, user menu or sidebar, shown with the app's existing role checks |
| Header with round icon buttons | Add a "?" icon in the same style plus a smaller download icon, grouped in one wrapper so the header's spacing (`space-between` etc.) doesn't shift |
| Single-page app | The shared layout or footer component, or the user-menu component |

Rules:
- Link text: **"User Manual"**. Next to it, a download icon taken from the app's own icon set or glyph style, with `aria-label="Download user manual"`.
- The open link uses `target="_blank" rel="noopener noreferrer"` (or the framework's equivalent).
- The download link uses `download="<App> User Manual - <Role>.pdf"`.
- Never put the public manual on pages of other roles. Never show a role's manual link to a role that can't open it.
- A link placed in a shared layout appears on every page. Only do that if it's right for every role that uses the layout.

## How to serve the PDFs

Keep the PDFs in `<codebase>/manuals/` (the same folder as `WORKLOG.md`). It must **not** be publicly served; serve each PDF through a small route that:
1. checks access (public manual: no check; role manual: the app's own login and role guard)
2. sends `Content-Type: application/pdf` and `Content-Disposition: inline; filename="<App> User Manual - <Role>.pdf"`

`inline` opens the PDF in the new tab. The filename makes downloads readable: Chromium ignores the `download` attribute's name for static files that have no `Content-Disposition`.

| Stack | Route sketch |
|---|---|
| Flask | `send_from_directory(os.path.join(current_app.root_path, "manuals"), "user-manual-x.pdf", mimetype="application/pdf", as_attachment=False, download_name="…")`, plus the app's `@login_required` / role decorator |
| Django | `FileResponse(open(path, "rb"), content_type="application/pdf", as_attachment=False, filename="…")`, plus `@login_required` / `@user_passes_test` / permission mixins |
| Express | `res.set("Content-Disposition", 'inline; filename="…"'); res.sendFile(path)`, plus the app's auth middleware |
| Next.js | Route handler (`app/manual/route.ts`) returning `new Response(buffer, { headers: { "Content-Type": "application/pdf", "Content-Disposition": 'inline; filename="…"' } })`; check the session for role manuals |
| React / Vite SPA with no backend | Only public manuals are possible, and the PDFs must sit in a public folder (e.g. `public/manuals/`). Anything next to them is public too, so **ask at Checkpoint 1 where WORKLOG.md should go** (it lists bugs). The download filename comes from the file name, so name the file nicely. Role manuals need a backend or the hosting platform's auth. |
| Laravel | `return response()->file($path, ['Content-Type' => 'application/pdf', 'Content-Disposition' => 'inline; filename="…"']);` inside the auth/role middleware group |
| ASP.NET Core | `return PhysicalFile(path, "application/pdf", "…", enableRangeProcessing: true);`. Set `Content-Disposition` to inline (or `File(...)` without a download name), plus `[Authorize(Roles = "...")]` |
| Plain PHP | Check the session/role, then `header('Content-Type: application/pdf'); header('Content-Disposition: inline; filename="…"'); readfile($path);` |
| WordPress | Footers often live in the database (widgets/menus), not code. Edit a child theme's `footer.php` if there is one; otherwise give the user click-by-click steps for wp-admin and log that. For role manuals, use a small plugin or template endpoint that checks `current_user_can()`. |
| Static site | The public manual goes in the site's assets with a nice file name; ask where WORKLOG.md goes (not a public folder). Role manuals aren't possible without auth; flag it at Checkpoint 1. |

## Verify (in `verify_links.py`)

For every role, and for a logged-out visitor:
- can or can't open each manual URL (the expected status or redirect)
- the PDF has no other public URL (e.g. `/static/...` or `/manuals/...` returns 404), and neither has `WORKLOG.md` (`/manuals/WORKLOG.md` returns 404)
- each visible link opens in a new tab (`linkcheck.opens_in_new_tab`)
- each download icon saves a real PDF with the nice name (`linkcheck.download`, in a fresh context)
- pages never contain a link to a manual the role can't open
