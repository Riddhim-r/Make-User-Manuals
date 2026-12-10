"""make-user-manuals: build interactive PDF manuals (HTML -> Chromium PDF -> pypdf).

    python build.py --work <WORK_DIR> [--publish] [slug ...]

WORK_DIR (outside the codebase) holds:
    manual.config.json        see templates/manual.config.example.json
    src/theme.css             the app's look (tokens + overrides)
    src/fonts/                the app's fonts (optional)
    src/<manual>.html.j2      one template per role
    src/screens/              screenshots + figures.json (made with shots.py)

Per manual:
  1. render the template (search path: WORK_DIR/src, then this skill's templates/)
  2. in headless Chromium: auto-fit every page (no big empty space), fill in page numbers,
     fail on overflow / dangling links, record checklist-box positions and heading texts
  3. print A4 with bookmark outline + tagged structure
  4. pypdf: fix bookmark titles, metadata, open with the bookmarks panel, real checkboxes
Exit code 1 if any page overflows or any internal link has no target.
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, BooleanObject, DictionaryObject, FloatObject, NameObject,
                           NumberObject, StreamObject, TextStringObject)

SKILL = Path(__file__).resolve().parent.parent
TEMPLATES = SKILL / "templates"

AUTOFIT_JS = r"""
() => {
  // Fill each page's empty space instead of leaving a big gap at the bottom.
  const pages = [...document.querySelectorAll('.page:not(.cover)')];
  const mm = pages[0].getBoundingClientRect().width / 210;
  const report = [];
  pages.forEach(p => {
    const idx = [...document.querySelectorAll('.page')].indexOf(p) + 1;
    const kids = () => [...p.querySelectorAll(':scope > *:not(.nav):not(.foot)')];
    const limit = () => p.querySelector('.foot').getBoundingClientRect().top - 3 * mm;
    const bottom = () => Math.max(...kids().map(k => k.getBoundingClientRect().bottom));
    const fits = () => bottom() <= limit() && p.scrollWidth <= p.clientWidth + 1;
    if (!fits()) return;
    // 1. grow screenshots that are narrower than their container
    p.querySelectorAll('figure').forEach(f => {
      let w = parseFloat(f.style.width) || 100;
      while (w < 100) { f.style.width = (w + 1) + '%'; if (!fits()) { f.style.width = w + '%'; break; } w += 1; }
    });
    // 2. widen the screenshot's column in two-column layouts
    p.querySelectorAll('.cols').forEach(c => {
      const cs = [...c.children]; if (cs.length !== 2) return;
      const fi = cs.findIndex(x => x.querySelector(':scope > figure')); if (fi < 0) return;
      for (let k = 1.4; k <= 2.6; k += 0.1) {
        const prev = c.style.gridTemplateColumns;
        c.style.gridTemplateColumns = fi === 0 ? `${k}fr 1fr` : `1fr ${k}fr`;
        if (!fits()) { c.style.gridTemplateColumns = prev; break; }
      }
    });
    // 3. slightly larger text (capped, so pages stay consistent)
    let fs = 9.6;
    while (fs < 10.6) { p.style.fontSize = (fs + 0.2) + 'pt'; if (!fits()) { p.style.fontSize = fs + 'pt'; break; } fs += 0.2; }
    // 4. share what is left between the blocks (max 9 mm per gap)
    const ks = kids(); const free = limit() - bottom();
    if (free > 0 && ks.length > 1) {
      const g = Math.min(free / (ks.length - 1), 9 * mm);
      ks.slice(1).forEach(k => { k.style.marginTop = (parseFloat(getComputedStyle(k).marginTop) + g) + 'px'; });
    }
    // 5. inside two-column blocks, share each column's own leftover between its items
    p.querySelectorAll(':scope > .cols').forEach(c => {
      const colLimit = c.getBoundingClientRect().bottom;
      [...c.children].forEach(col => {
        const items = [...col.children]; if (items.length < 2) return;
        const gap = Math.min((colLimit - items[items.length - 1].getBoundingClientRect().bottom) / (items.length - 1), 8 * mm);
        if (gap > 0) items.slice(1).forEach(k => { k.style.marginTop = (parseFloat(getComputedStyle(k).marginTop) + gap) + 'px'; });
      });
    });
    const left = (limit() - bottom()) / mm;
    if (left > 25) report.push(`page ${idx}: still ${Math.round(left)} mm empty`);
  });
  return report;
}
"""

PAGE_JS = r"""
() => {
  const pages = [...document.querySelectorAll('.page')];
  pages.forEach((p, i) => { const s = p.querySelector('.foot .pg'); if (s) s.textContent = i + 1; });
  const pageOf = el => pages.findIndex(p => p.contains(el)) + 1;
  const missing = [];
  document.querySelectorAll('[data-toc]').forEach(s => {
    const t = document.getElementById(s.dataset.toc);
    if (t) s.textContent = pageOf(t); else missing.push(s.dataset.toc);
  });
  document.querySelectorAll('a[href^="#"]').forEach(a => {
    if (!document.getElementById(a.getAttribute('href').slice(1))) missing.push('link:' + a.getAttribute('href'));
  });
  const overflow = [];
  pages.forEach((p, i) => {
    const pr = p.getBoundingClientRect();
    const foot = p.querySelector('.foot');
    const limit = foot ? foot.getBoundingClientRect().top - 1 : pr.bottom;
    p.querySelectorAll(':scope > *:not(.nav):not(.foot)').forEach(c => {
      const b = c.getBoundingClientRect();
      if (b.bottom > limit + 0.5 || b.right > pr.right + 0.5) overflow.push(`page ${i + 1}: ${c.tagName}.${c.className} ends ${Math.round(b.bottom - limit)}px past the limit`);
    });
  });
  const pxPerMm = pages[0].getBoundingClientRect().width / 210;
  const checks = [...document.querySelectorAll('.pdf-check')].map(c => {
    const b = c.getBoundingClientRect(), p = pages[pageOf(c) - 1].getBoundingClientRect();
    return { name: c.dataset.name, page: pageOf(c) - 1,
             x: (b.left - p.left) / pxPerMm, y: (b.top - p.top) / pxPerMm,
             w: b.width / pxPerMm, h: b.height / pxPerMm };
  });
  const headings = [...document.querySelectorAll('h1, h2, h3, h4, h5, h6')].map(h => h.textContent.replace(/\s+/g, ' ').trim());
  return { pages: pages.length, missing, overflow, checks, headings };
}
"""

MM = 72 / 25.4


def checkbox_appearance(w, h, on):
    s = StreamObject()
    if on:  # teal tick
        data = (f"q 0.180 0.427 0.463 RG 1.6 w 1 J 1 j {w*0.2:.2f} {h*0.52:.2f} m {w*0.42:.2f} {h*0.26:.2f} l "
                f"{w*0.82:.2f} {h*0.78:.2f} l S Q")
    else:
        data = ""
    s._data = data.encode()
    s.update({NameObject("/Type"): NameObject("/XObject"), NameObject("/Subtype"): NameObject("/Form"),
              NameObject("/BBox"): ArrayObject([FloatObject(0), FloatObject(0), FloatObject(w), FloatObject(h)])})
    return s


def fix_outline_titles(writer, headings):
    """Chromium builds bookmark titles from the painted text runs, so headings with a
    text-shadow come out doubled ("ContentsContents"). Replace every title, in document
    order, with the heading's real text."""
    root = writer._root_object.get("/Outlines")
    if root is None:
        return
    items = []

    def walk(node):
        while node is not None:
            node = node.get_object()
            items.append(node)
            if "/First" in node:
                walk(node["/First"])
            node = node.get("/Next")

    walk(root.get_object().get("/First"))
    if len(items) != len(headings):
        print(f"  outline has {len(items)} entries but the page has {len(headings)} headings; titles left as-is")
        return
    for node, text in zip(items, headings):
        node[NameObject("/Title")] = TextStringObject(text)


def postprocess(pdf_in, pdf_out, m, checks, headings, author):
    reader = PdfReader(pdf_in)
    writer = PdfWriter(clone_from=reader)
    fix_outline_titles(writer, headings)
    writer.add_metadata({"/Title": m["title"], "/Author": author, "/Subject": m.get("subject", ""),
                         "/Keywords": ", ".join(m.get("keywords", ["user manual", m["slug"]])),
                         "/Creator": "make-user-manuals"})
    writer.page_mode = "/UseOutlines"
    writer._root_object[NameObject("/ViewerPreferences")] = DictionaryObject(
        {NameObject("/DisplayDocTitle"): BooleanObject(True)})
    fields = ArrayObject()
    for c in checks:
        page = writer.pages[c["page"]]
        ph = float(page.mediabox.height)
        x0, y1 = c["x"] * MM, ph - c["y"] * MM
        w, h = c["w"] * MM, c["h"] * MM
        on, off = writer._add_object(checkbox_appearance(w, h, True)), writer._add_object(checkbox_appearance(w, h, False))
        annot = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"), NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Btn"), NameObject("/T"): TextStringObject(c["name"]),
            NameObject("/TU"): TextStringObject("Tick when done"),
            NameObject("/Rect"): ArrayObject([FloatObject(x0), FloatObject(y1 - h), FloatObject(x0 + w), FloatObject(y1)]),
            NameObject("/V"): NameObject("/Off"), NameObject("/AS"): NameObject("/Off"), NameObject("/F"): NumberObject(4),
            NameObject("/MK"): DictionaryObject(),
            NameObject("/AP"): DictionaryObject({NameObject("/N"): DictionaryObject({
                NameObject("/Yes"): on, NameObject("/Off"): off})}),
            NameObject("/P"): page.indirect_reference,
        })
        ref = writer._add_object(annot)
        if "/Annots" not in page:
            page[NameObject("/Annots")] = ArrayObject()
        page["/Annots"].append(ref)
        fields.append(ref)
    if fields:
        writer._root_object[NameObject("/AcroForm")] = DictionaryObject(
            {NameObject("/Fields"): fields, NameObject("/NeedAppearances"): BooleanObject(False)})
    with open(pdf_out, "wb") as fh:
        writer.write(fh)


def raise_error(msg):
    raise ValueError(msg)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", required=True, help="the manual's work folder (outside the codebase)")
    ap.add_argument("--publish", action="store_true", help="also copy each PDF to its 'publish' path in the codebase")
    ap.add_argument("slugs", nargs="*", help="build only these manuals")
    args = ap.parse_args()

    work = Path(args.work).resolve()
    src, dist = work / "src", work / "dist"
    cfg = json.loads((work / "manual.config.json").read_text(encoding="utf-8"))
    dist.mkdir(exist_ok=True)
    figs_path = src / "screens" / "figures.json"
    figs = json.loads(figs_path.read_text(encoding="utf-8")) if figs_path.exists() else {}
    theme = (src / "theme.css").read_text(encoding="utf-8") if (src / "theme.css").exists() else ""
    styles = (TEMPLATES / "base.css").read_text(encoding="utf-8") + "\n" + theme
    env = Environment(loader=FileSystemLoader([str(src), str(TEMPLATES)]), autoescape=False,
                      trim_blocks=True, lstrip_blocks=True)
    env.globals["raise_error"] = raise_error
    common = dict(figs=figs, styles=styles, brand=cfg.get("brand", ""), logo=cfg.get("logo"),
                  prepared_by=cfg["prepared_by"], version=cfg.get("version", "1.0"),
                  date=cfg.get("date", ""), app_version=cfg.get("app_version", ""))
    ok = True
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for m in cfg["manuals"]:
            if args.slugs and m["slug"] not in args.slugs:
                continue
            html = env.get_template(m["template"]).render(manual_title=m["title"], **common)
            html_path = src / f"_{m['slug']}.html"     # rendered next to its assets so relative paths work
            html_path.write_text(html, encoding="utf-8")
            page = browser.new_page()
            page.goto(html_path.as_uri(), wait_until="networkidle")
            page.evaluate("document.fonts.ready")
            for note in page.evaluate(AUTOFIT_JS):
                print(f"  [{m['slug']}] sparse: {note}  -> add useful content or merge pages")
            info = page.evaluate(PAGE_JS)
            for problem in info["missing"] + info["overflow"]:
                print(f"  [{m['slug']}] PROBLEM: {problem}")
                ok = False
            raw = dist / f"_{m['slug']}.raw.pdf"
            page.pdf(path=str(raw), format="A4", print_background=True, prefer_css_page_size=True,
                     outline=True, tagged=True)
            page.close()
            out = dist / f"user-manual-{m['slug']}.pdf"
            postprocess(raw, out, m, info["checks"], info["headings"], cfg["prepared_by"])
            raw.unlink()
            print(f"built {out.name}: {info['pages']} pages, {len(info['checks'])} checkboxes, "
                  f"{out.stat().st_size // 1024} KB")
            if args.publish and m.get("publish"):
                dest = Path(m["publish"])
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(out, dest)
                print(f"  published to {dest}")
        browser.close()
    if not ok:
        sys.exit("build finished with problems (see above)")


if __name__ == "__main__":
    main()
