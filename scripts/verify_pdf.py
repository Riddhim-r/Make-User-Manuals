"""make-user-manuals: report on finished manuals.

    python verify_pdf.py <manual.pdf> [...]

Prints, per PDF: pages, internal links and how many point nowhere, external links, metadata,
whether it opens with the bookmarks panel, form fields (checkboxes), fonts (and whether each is
embedded) and the bookmark tree. Exit code 1 if any internal link is broken or a font isn't embedded.
"""
import sys

from pypdf import PdfReader


def report(path):
    r = PdfReader(path)
    dests = r.named_destinations
    internal, broken, external = 0, 0, []
    for p in r.pages:
        for a in p.get("/Annots") or []:
            a = a.get_object()
            if a.get("/Subtype") != "/Link":
                continue
            act, d = a.get("/A"), a.get("/Dest")
            if act is not None and act.get("/S") == "/URI":
                external.append(str(act["/URI"]))
                continue
            target = d if d is not None else (act.get("/D") if act is not None else None)
            internal += 1
            if target is None or (isinstance(target, str) and str(target) not in dests):
                broken += 1

    fonts = set()
    for p in r.pages:
        res = p.get("/Resources")
        for f in ((res.get_object().get("/Font") or {}) if res else {}).values():
            f = f.get_object()
            fd = f.get("/FontDescriptor")
            if fd is None and f.get("/DescendantFonts"):
                fd = f["/DescendantFonts"][0].get_object().get("/FontDescriptor")
            if f.get("/Subtype") == "/Type3":
                fonts.add(("(Type3 glyphs, e.g. colour emoji)", True))
                continue
            embedded = fd is not None and any(k in fd.get_object() for k in ("/FontFile", "/FontFile2", "/FontFile3"))
            fonts.add((str(f.get("/BaseFont")).split("+")[-1], embedded))

    outline = []

    def walk(items, depth=0):
        for x in items:
            if isinstance(x, list):
                walk(x, depth + 1)
            else:
                outline.append("  " * depth + x.title)
    walk(r.outline)

    fields = r.get_fields() or {}
    print(f"\n== {path}")
    print(f"pages: {len(r.pages)}   internal links: {internal}   broken: {broken}   external: {len(external)}")
    for u in external:
        print(f"  external -> {u}")
    print("metadata:", {k: str(v) for k, v in (r.metadata or {}).items() if k in ("/Title", "/Author", "/Subject")})
    print("opens with bookmarks panel:", r.trailer["/Root"].get("/PageMode") == "/UseOutlines")
    print(f"form fields: {len(fields)}")
    not_embedded = [n for n, e in fonts if not e]
    print("fonts:", ", ".join(sorted(n for n, _ in fonts)), "| NOT embedded:", not_embedded or "none")
    print(f"bookmarks ({len(outline)}):")
    print("\n".join("  " + o for o in outline))
    return broken == 0 and not not_embedded


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(0 if all([report(p) for p in sys.argv[1:]]) else 1)
