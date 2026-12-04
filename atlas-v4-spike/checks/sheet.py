#!/usr/bin/env python3
"""The side-by-side pair (one image) from the four laptop-browser screenshots in checks/shots/, and the numbers table
from checks/perf/NAME/bench.json.

  python3 atlas-v4-spike/checks/sheet.py [NAME]
Writes checks/v3-vs-spike.png (whole page at half size: Peter's region view on top, the whole map below, v3 left,
the spike right), checks/v3-vs-spike-detail.png (a full-resolution crop of the region view) and prints the table."""
import json, pathlib, statistics, sys
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
S = HERE / "shots"


def font(sz):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if pathlib.Path(p).exists():
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def sheet():
    rows = [("v3-region.png", "v4-region.png", "Peter's state: Health, care and AI companions open, zoom 2.88, Jul to Sep 2026"),
            ("v3-whole.png", "v4-whole.png", "The whole map, all months")]
    sc, gap, head = 0.5, 24, 56
    ims = [[Image.open(S / a).convert("RGB"), Image.open(S / b).convert("RGB")] for a, b, _ in rows]
    w, h = int(ims[0][0].width * sc), int(ims[0][0].height * sc)
    out = Image.new("RGB", (2 * w + gap, len(rows) * (h + head) + 10), "#E6E1D2")
    d = ImageDraw.Draw(out)
    for r, ((a, b), (_, _, cap)) in enumerate(zip(ims, rows)):
        y = r * (h + head)
        d.text((12, y + 8), "v3, Atlas, open map (Canvas2D, one canvas)", fill="#1E1E2E", font=font(22))
        d.text((w + gap + 12, y + 8), "Spike (WebGL2 ground and dots, Canvas2D words, DOM cards)", fill="#1E1E2E", font=font(22))
        d.text((12, y + 32), cap, fill="#3B372F", font=font(16))
        out.paste(a.resize((w, h), Image.LANCZOS), (0, y + head))
        out.paste(b.resize((w, h), Image.LANCZOS), (w + gap, y + head))
    out.save(HERE / "v3-vs-spike.png", optimize=True)
    a, b = ims[0]
    box = (1150, 400, 2550, 1500)
    cw, ch = box[2] - box[0], box[3] - box[1]
    det = Image.new("RGB", (2 * cw + gap, ch + head), "#E6E1D2")
    dd = ImageDraw.Draw(det)
    dd.text((12, 14), "v3 (device pixels, dpr 2)", fill="#1E1E2E", font=font(24))
    dd.text((cw + gap + 12, 14), "Spike (device pixels, dpr 2)", fill="#1E1E2E", font=font(24))
    det.paste(a.crop(box), (0, head)); det.paste(b.crop(box), (cw + gap, head))
    det.save(HERE / "v3-vs-spike-detail.png", optimize=True)
    print("wrote", HERE / "v3-vs-spike.png", "and", HERE / "v3-vs-spike-detail.png")


def table(name):
    rows = json.loads((HERE / "perf" / name / "bench.json").read_text())[1:]
    med = lambda xs: round(statistics.median([x for x in xs if x is not None]), 1) if any(x is not None for x in xs) else None
    print(f"\nmedians over reps ({name}); ms per frame on the Mac (M4 Pro, Chrome 158 headless, 1800x1038 dpr 2)")
    print("| state | op | GPU-incl med v3 / spike | GPU-incl p95 v3 / spike | worst frame v3 / spike | GPU process per frame v3 / spike | main thread per frame v3 / spike | frame after the gesture v3 / spike |")
    print("|---|---|---|---|---|---|---|---|")
    for state in ("none", "region"):
        for op in ("pan", "zoom", "hover"):
            g = {t: [r for r in rows if r["target"] == t and r["state"] == state and r["op"] == op and "error" not in r] for t in ("v3", "v4")}
            if not g["v3"] or not g["v4"]:
                continue
            f = lambda k: " / ".join(str(med([r.get(k) for r in g[t]])) for t in ("v3", "v4"))
            print(f"| {'no focus' if state == 'none' else 'region open'} | {op} | {f('gpuInclMed')} | {f('gpuInclP95')} | {f('gpuInclMax')} | {f('gpuProcPerFrame')} | {f('mainPerFrame')} | {f('settleMax')} |")


if __name__ == "__main__":
    if (S / "v4-whole.png").exists():
        sheet()
    if len(sys.argv) > 1:
        table(sys.argv[1])
