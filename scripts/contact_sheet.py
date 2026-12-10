"""make-user-manuals: render a PDF's pages into contact-sheet PNGs, to LOOK at every page.

    python contact_sheet.py <manual.pdf> <out_dir> [--dpi 55] [--cols 8] [--pages 3-7]

Writes <out_dir>/<pdf-name>-sheet-N.png (up to 16 pages each), or with --pages a single larger
sheet of just those pages (dpi 80 recommended for close checks). Check: empty space at the
bottom of pages, overlapping or misplaced screenshot numbers, clipped text, odd fonts.
"""
import argparse
from pathlib import Path

import pymupdf
from PIL import Image


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--dpi", type=int, default=55)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--pages", help="e.g. 3-7 or 4,9,12 (1-based)")
    a = ap.parse_args()
    doc = pymupdf.open(a.pdf)
    idx = list(range(len(doc)))
    if a.pages:
        idx = []
        for part in a.pages.split(","):
            lo, _, hi = part.partition("-")
            idx += list(range(int(lo) - 1, int(hi or lo)))
    ims = []
    for i in idx:
        pix = doc[i].get_pixmap(dpi=a.dpi)
        ims.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    per = len(ims) if a.pages else a.cols * 2
    cols = min(a.cols, len(ims))
    for n, start in enumerate(range(0, len(ims), per), 1):
        group = ims[start:start + per]
        w, h = group[0].size
        rows = (len(group) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (w + 10), rows * (h + 10)), (128, 128, 128))
        for i, im in enumerate(group):
            sheet.paste(im, ((i % cols) * (w + 10), (i // cols) * (h + 10)))
        dest = out / f"{Path(a.pdf).stem}-sheet-{n}.png"
        sheet.save(dest)
        print(dest)


if __name__ == "__main__":
    main()
