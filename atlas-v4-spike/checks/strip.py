#!/usr/bin/env python3
"""Six frames through the zoom-in gesture of checks/gesture/{v3,spike}.webm, v3 on top, the spike below:
the first frame that moves, four evenly through the motion, and the frame 0.4 s after the motion stops.
  python3 atlas-v4-spike/checks/strip.py   ->  checks/zoom-strip.png"""
import pathlib, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
G = HERE / "gesture"
FPS = 20
CROP = (744, 70, 1364, 500)   # around the pointer the zoom turns on (1054, 290 in the viewport), at 1:1


def frames(webm):
    d = pathlib.Path(tempfile.mkdtemp(dir="/tmp/claude-1000"))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(webm), "-vf", f"fps={FPS}", str(d / "f%04d.png")], check=True)
    return sorted(d.glob("f*.png"))


def pick(files):
    ims = [np.asarray(Image.open(f).convert("L").resize((360, 208)), dtype=np.int16) for f in files]
    diff = [0] + [int((np.abs(ims[i] - ims[i - 1]) > 12).sum()) for i in range(1, len(ims))]
    moving = [i for i, d in enumerate(diff) if d > 150]
    a, b = moving[0], moving[-1]
    idx = [a - 1] + [round(a + (b - a) * t) for t in (0.25, 0.5, 0.75, 1.0)] + [min(len(files) - 1, b + int(0.4 * FPS))]
    return idx, a, b


def font(sz):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, sz) if pathlib.Path(p).exists() else ImageFont.load_default()


rows = []
for name, title in (("v3", "v3: words grow with the zoom (snapshot scaled, redrawn when it settles)"),
                    ("spike", "Spike: words keep one size, only move; words join and leave by a 200 ms fade")):
    fs = frames(G / f"{name}.webm")
    idx, a, b = pick(fs)
    rows.append((title, [Image.open(fs[i]).convert("RGB").crop(CROP) for i in idx], [(i - a) / FPS for i in idx]))
w = CROP[2] - CROP[0]
h = int(rows[0][1][0].height * w / rows[0][1][0].width)
head, gap = 40, 8
out = Image.new("RGB", (6 * w + 5 * gap, len(rows) * (h + head + 22)), "#E6E1D2")
d = ImageDraw.Draw(out)
for r, (title, ims, ts) in enumerate(rows):
    y = r * (h + head + 22)
    d.text((10, y + 10), title, fill="#1E1E2E", font=font(22))
    for k, (im, t) in enumerate(zip(ims, ts)):
        x = k * (w + gap)
        out.paste(im.resize((w, h), Image.LANCZOS), (x, y + head))
        d.text((x + 6, y + head + h + 2), ("before" if k == 0 else f"{t:+.2f} s" + (" (settled)" if k == 5 else "")), fill="#3B372F", font=font(16))
out.save(HERE / "zoom-strip.png", optimize=True)
print("wrote", HERE / "zoom-strip.png")
