#!/usr/bin/env python3
"""Text at 1:1 device pixels (dpr 2), v3 against the spike, at zoom 1, 3 and 8 (checks/sharp/*.png, laptop-browser).
  python3 atlas-v4-spike/checks/sharp.py  ->  checks/text-sharpness.png"""
import pathlib
from PIL import Image, ImageDraw, ImageFont
HERE = pathlib.Path(__file__).resolve().parent
S = HERE / "sharp"
CROPS = {1: (1700, 500, 2500, 1000), 3: (1500, 700, 2300, 1200), 8: (1400, 800, 2200, 1300)}
f = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", n)
w, h, gap, head = 800, 500, 12, 34
out = Image.new("RGB", (2 * w + gap + 90, 3 * (h + gap) + head), "#E6E1D2")
d = ImageDraw.Draw(out)
d.text((90, 6), "v3 (Canvas2D, words drawn each frame)", fill="#1E1E2E", font=f(20))
d.text((90 + w + gap, 6), "Spike (sprites rastered once, drawn 1:1)", fill="#1E1E2E", font=f(20))
for r, z in enumerate((1, 3, 8)):
    y = head + r * (h + gap)
    d.text((8, y + h // 2 - 12), f"zoom {z}", fill="#1E1E2E", font=f(20))
    for c, t in enumerate(("v3", "v4")):
        out.paste(Image.open(S / f"{t}-z{z}.png").convert("RGB").crop(CROPS[z]), (90 + c * (w + gap), y))
out.save(HERE / "text-sharpness.png", optimize=True)
print("wrote", HERE / "text-sharpness.png")
