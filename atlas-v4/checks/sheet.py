#!/usr/bin/env python3
"""The contact sheet, v3 against v4, from checks/shots/ (laptop-browser screenshots), and the text-sharpness strip.
  python3 atlas-v4/checks/sheet.py   ->  checks/contact-sheet.jpg, checks/text-sharpness.png"""
import pathlib
from PIL import Image, ImageDraw, ImageFont
HERE = pathlib.Path(__file__).resolve().parent
S = HERE / "shots"
F = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)
ROWS = [("whole", "The whole map"), ("peter", "Peter's region state: “visualizations” in Society (r9)"), ("spot", "A spot with its titles: collaboration near … (s741), zoomed"),
        ("lens", "The lens held, a hover card on one of its titles"), ("pinned", "A pinned card beside its dot (s741)"), ("phone", "Phone width, 390 x 844 (v3 was never laid out for it)")]


def sheet():
    cw, gap, head = 1100, 24, 46
    rows = [(k, t) for k, t in ROWS if (S / f"v4-{k}.png").exists()]
    ims = []
    for k, t in rows:
        pair = []
        for tg in ("v3", "v4"):
            p = S / f"{tg}-{k}.png"
            im = Image.open(p).convert("RGB") if p.exists() else Image.new("RGB", (cw, 400), "#ddd")
            sc = cw / im.width if k != "phone" else 900 / im.height
            pair.append(im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS))
        ims.append(pair)
    H = sum(max(a.height, b.height) + head for a, b in ims) + 60
    out = Image.new("RGB", (2 * cw + 3 * gap, H), "#E6E1D2")
    d = ImageDraw.Draw(out)
    d.text((gap, 14), "Atlas, open map (v3, Canvas2D)   against   Atlas v4 (WebGL2, sprites)  ·  laptop-browser, Peter's Mac, Chrome", fill="#1E1E2E", font=F(26))
    y = 60
    for (a, b), (k, t) in zip(ims, rows):
        d.text((gap, y + 10), t, fill="#1E1E2E", font=F(22))
        d.text((2 * gap + cw, y + 10), "v4", fill="#3B372F", font=F(22)); d.text((gap + cw - 40, y + 10), "v3", fill="#3B372F", font=F(22))
        out.paste(a, (gap, y + head)); out.paste(b, (2 * gap + cw, y + head))
        y += max(a.height, b.height) + head
    out.save(HERE / "contact-sheet.jpg", quality=86, optimize=True)
    print("wrote", HERE / "contact-sheet.jpg")


def sharp():
    if not (S / "v4-z1.png").exists():
        return
    crops = {1: (1500, 600, 2300, 1100), 3: (1500, 700, 2300, 1200), 8: (1500, 700, 2300, 1200)}
    w, h, gap, head = 800, 500, 12, 34
    out = Image.new("RGB", (2 * w + gap + 90, 3 * (h + gap) + head), "#E6E1D2")
    d = ImageDraw.Draw(out)
    d.text((90, 6), "v3 (Canvas2D, words drawn each frame)", fill="#1E1E2E", font=F(20))
    d.text((90 + w + gap, 6), "v4 (sprites at five size steps, drawn on device pixels)", fill="#1E1E2E", font=F(20))
    for r, z in enumerate((1, 3, 8)):
        y = head + r * (h + gap)
        d.text((8, y + h // 2 - 12), f"zoom {z}", fill="#1E1E2E", font=F(20))
        for c, t in enumerate(("v3", "v4")):
            out.paste(Image.open(S / f"{t}-z{z}.png").convert("RGB").crop(crops[z]), (90 + c * (w + gap), y))
    out.save(HERE / "text-sharpness.png", optimize=True)
    print("wrote", HERE / "text-sharpness.png")


sheet()
sharp()
