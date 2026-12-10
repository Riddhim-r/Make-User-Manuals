"""make-user-manuals: helpers for checking the manual links inside the running app.

A project's own check script (in the WORK folder) imports these and asserts, for every role:
who can open which manual, that each link opens in a NEW TAB, that each download icon saves a
real PDF with a readable name, and that pages never show a link the role mustn't see.

    import sys; sys.path.insert(0, r"<path to this skill>/scripts")
    from linkcheck import Checker, opens_in_new_tab, download
    c = Checker()
    c.check("anyone can open the user manual", requests.get(BASE + "/manual").status_code == 200)
    ...
    c.done()      # prints the score, exits 1 if anything failed
"""
import sys


class Checker:
    def __init__(self):
        self.results = []

    def check(self, name, cond, extra=""):
        self.results.append(bool(cond))
        print(("PASS  " if cond else "FAIL  ") + name + (f"  ({extra})" if extra else ""))
        return cond

    def done(self):
        print(f"\n{sum(self.results)}/{len(self.results)} checks passed")
        sys.exit(0 if all(self.results) else 1)


def opens_in_new_tab(ctx, page, link, url_suffix, wait_ms=1500):
    """Click `link` and confirm a NEW tab requested a URL ending in `url_suffix`.
    Headless Chromium has no PDF viewer (it downloads instead of rendering), so check the
    new tab's request rather than waiting for it to load."""
    seen = []
    ctx.on("request", lambda r: seen.append(r.url))
    with ctx.expect_page() as popup:
        link.click()
    page.wait_for_timeout(wait_ms)
    popup.value.close()
    return any(u.split("?")[0].endswith(url_suffix) for u in seen)


def download(page, selector):
    """Click a download link; return (suggested_filename, is_real_pdf).
    Use a FRESH browser context, or a PDF downloaded by an earlier new-tab test can be picked up instead."""
    with page.expect_download() as d:
        page.locator(selector).first.click()
    with open(d.value.path(), "rb") as fh:
        is_pdf = fh.read(5) == b"%PDF-"
    return d.value.suggested_filename, is_pdf
