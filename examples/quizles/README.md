# Example: Quizles (Flask quiz app, 2 roles)

The real project files behind the Quizles manuals ([Riddhim-r/Quizles](https://github.com/Riddhim-r/Quizles): see `manuals/` and `docs/user-manual/WORKLOG.md` there). Use them as a reference for what a finished WORK folder contains.

| File | What it shows |
|---|---|
| `manual.config.json` | Two manuals (Student, Quiz Master) and where each PDF is published in the codebase |
| `src/theme.css` | The Quizles look expressed as tokens, plus a few app-only overrides |
| `src/student.html.j2`, `src/quiz-master.html.j2` | Full manuals: covers, contents + task index, chapters with annotated screenshots, "Good to know" boxes for quirks, FAQ, quick reference, glossary |
| `capture.py` | Driving the app with Playwright: register a fake student, take quizzes, admin pages; tight crops; a narrow viewport for the quiz page |
| `verify_links.py` | 21 checks: who can open which manual, new tab, downloads, no Quiz Master link shown to students |

Not included (they're rebuilt per project): `src/screens/` (run `capture.py`) and `src/fonts/` (Irish Grover, Poppins and Inter woff2 files from Google Fonts, SIL OFL).
