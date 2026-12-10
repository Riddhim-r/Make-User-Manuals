"""make-user-manuals: annotated screenshots of a running app.

A project's own capture script (kept in the WORK folder, never in the codebase) drives the app with
Playwright and calls Shooter.capture() for each screen:

    import sys; sys.path.insert(0, r"<path to this skill>/scripts")
    from shots import Shooter, union_clip, narrow
    from playwright.sync_api import sync_playwright

    shoot = Shooter(r"<WORK>/src/screens")
    with sync_playwright() as pw:
        page = pw.chromium.launch().new_context(viewport={"width": 1280, "height": 860},
                                                device_scale_factor=2).new_page()
        page.goto(BASE + "/login")
        shoot.capture(page, "login", [("#username", "Username"), ("button[type=submit]", "Log in")])
    shoot.save()      # writes figures.json, which build.py reads

Markers are measured from the live DOM, so they stay right when the UI changes; just re-run the script.
"""
import io
import json
from pathlib import Path

from PIL import Image

MARKER_GAP_PX = 30      # markers closer than this (CSS px) are nudged apart
MAX_WIDTH = 1800        # saved image width cap (2x capture, ~150 dpi at A4 width)
TEXT_TAGS_WITHOUT_TEXT_BOX = ["INPUT", "SELECT", "TEXTAREA", "CANVAS", "IMG", "BUTTON", "SVG"]


class Shooter:
    def __init__(self, out_dir):
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.figures = {}
        existing = self.out / "figures.json"
        if existing.exists():   # re-running only some screens keeps the others
            self.figures = json.loads(existing.read_text(encoding="utf-8"))

    def capture(self, page, name, markers, clip=None, clip_selector=None, pad=24, full_page=False, settle_ms=700):
        """Save screens/<name>.jpg and its marker positions.

        markers        [(css_selector, "Label shown in the legend"), ...] in the order you'll describe them
        clip           {"x","y","width","height"} in document CSS px (default: the viewport)
        clip_selector  crop to this element's box (+ pad)
        full_page      grow the viewport to the whole page first, so position:fixed bars stay at the top
        """
        page.wait_for_timeout(settle_ms)
        vw, vh = page.viewport_size["width"], page.viewport_size["height"]
        if full_page:
            page.set_viewport_size({"width": vw, "height": page.evaluate("document.documentElement.scrollHeight")})
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(400)
        if clip_selector:
            b = page.locator(clip_selector).first.evaluate(
                "el => { const r = el.getBoundingClientRect(); return {x: r.left + scrollX, y: r.top + scrollY, w: r.width, h: r.height}; }")
            clip = dict(x=max(b["x"] - pad, 0), y=max(b["y"] - pad, 0), width=b["w"] + 2 * pad, height=b["h"] + 2 * pad)
        if clip is None:
            clip = dict(x=0, y=0, width=vw, height=page.viewport_size["height"])
        pts = []
        for i, (sel, label) in enumerate(markers, 1):
            loc = page.locator(sel).first
            if loc.count() == 0 or not loc.is_visible():
                raise RuntimeError(f"{name}: marker selector not found or hidden: {sel}")
            # The box of the element's TEXT when it has text (markers sit next to words, not at the
            # far edge of a wide block); otherwise the element's own box.
            b = loc.evaluate("""(el, noText) => {
                let r = el.getBoundingClientRect();
                if (!noText.includes(el.tagName.toUpperCase()) && el.innerText && el.innerText.trim()) {
                    const rg = document.createRange(); rg.selectNodeContents(el);
                    const t = rg.getBoundingClientRect(); if (t.width > 0) r = t;
                }
                return {x: r.left + scrollX, y: r.top + scrollY, h: r.height};
            }""", TEXT_TAGS_WITHOUT_TEXT_BOX)
            pts.append(dict(n=i, label=label,
                            x=round((b["x"] - clip["x"]) / clip["width"] * 100, 2),
                            y=round((b["y"] + b["h"] / 2 - clip["y"]) / clip["height"] * 100, 2)))
        for i, a in enumerate(pts):          # nudge overlapping markers left of the earlier one
            for b in pts[:i]:
                if (abs(a["x"] - b["x"]) / 100 * clip["width"] < MARKER_GAP_PX
                        and abs(a["y"] - b["y"]) / 100 * clip["height"] < MARKER_GAP_PX):
                    a["x"] = round(b["x"] - MARKER_GAP_PX / clip["width"] * 100, 2)
        png = page.screenshot(clip=clip, full_page=True)
        if full_page:
            page.set_viewport_size({"width": vw, "height": vh})
        im = Image.open(io.BytesIO(png)).convert("RGB")
        if im.width > MAX_WIDTH:
            im = im.resize((MAX_WIDTH, round(im.height * MAX_WIDTH / im.width)), Image.LANCZOS)
        im.save(self.out / f"{name}.jpg", quality=86, optimize=True)
        self.figures[name] = dict(w=im.width, h=im.height, markers=pts)
        print(f"captured {name} ({im.width}x{im.height}, {len(pts)} markers)")

    def save(self):
        (self.out / "figures.json").write_text(json.dumps(self.figures, indent=1), encoding="utf-8")
        print(f"wrote {self.out / 'figures.json'} ({len(self.figures)} figures)")


def union_clip(page, selectors, pad=20, max_h=None):
    """A clip rectangle covering all these elements: crops away empty page sides so small forms
    stay readable in print. Use with Shooter.capture(clip=...)."""
    boxes = [page.locator(s).first.evaluate(
        "el => { const r = el.getBoundingClientRect(); return [r.left + scrollX, r.top + scrollY, r.right + scrollX, r.bottom + scrollY]; }")
        for s in selectors]
    x0 = max(min(b[0] for b in boxes) - pad, 0)
    y0 = max(min(b[1] for b in boxes) - pad, 0)
    x1 = max(b[2] for b in boxes) + pad
    y1 = max(b[3] for b in boxes) + pad
    if max_h:
        y1 = min(y1, y0 + max_h)
    return dict(x=x0, y=y0, width=x1 - x0, height=y1 - y0)


def narrow(page, width=860):
    """Re-lay the page out at a narrower width (for pages whose fixed side elements end up far from
    centred content at desktop width). Returns a full-height clip; restore the viewport afterwards."""
    page.set_viewport_size({"width": width, "height": 860})
    page.wait_for_timeout(300)
    return dict(x=0, y=0, width=width, height=page.evaluate("document.documentElement.scrollHeight"))
