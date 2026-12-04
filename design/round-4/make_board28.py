"""Board 28 (4 Dec 2026): why State of Neuroscience's map reads better than atlas-v2. Crops of Peter's two
screenshots of 4 Dec 2026 (reference only; State of Neuroscience is The Transmitter's work, not ours) into
img/r12-ref-*.png, then the board.

  .venv/bin/python -I design/round-4/make_board28.py
"""
import pathlib
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
IMG = HERE.parents[1] / "design" / "round-2" / "canvas" / "project" / "img"
SHOTS = pathlib.Path("/tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/images")
SON, V2 = Image.open(SHOTS / "6.jpg").convert("RGB"), Image.open(SHOTS / "7.jpg").convert("RGB")

CROPS = {  # name: (image, box in the 2575 x 1423 screenshot)
    "son-full": (SON, (0, 80, 2575, 1423)), "v2-full": (V2, (0, 80, 2575, 1423)),
    "son-2": (SON, (760, 850, 1300, 1130)), "v2-2": (V2, (850, 805, 1390, 1085)),
    "son-3": (SON, (1150, 470, 1700, 755)), "v2-3": (V2, (600, 1040, 1150, 1325)),
    "son-4": (SON, (1640, 900, 2040, 1105)), "v2-4": (V2, (1110, 880, 1510, 1085)),
    "son-5": (SON, (2260, 95, 2575, 345)), "v2-5": (V2, (2262, 80, 2575, 330)),
    "son-6": (SON, (20, 140, 420, 345)), "v2-6": (V2, (980, 600, 1380, 805)),
}
for name, (im, box) in CROPS.items():
    c = im.crop(box)
    w = 1300 if name.endswith("full") else 640
    c = c.resize((w, round(c.height * w / c.width)), Image.LANCZOS)
    c.save(IMG / f"r12-ref-{name}.png", optimize=True)
    print(name, c.size)

# ---------------------------------------------------------------- the board
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("mb9", HERE / "make_boards_v9.py")
MB = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(MB)
INK, esc, MONO = MB.INK, MB.esc, MB.MONO

POINTS = [
    ("The page is the map", "Full bleed, no frame: the map's edge fades into the paper as a grey fog. A quiet intro column top left, two tiny legends and search top right. Nothing below the map.",
     "The map takes the whole window; its edge fades into the paper. The jig docks left, what sat under the map moves right. Pan and zoom are the default gestures, so nothing makes you scroll.", "full"),
    ("Words are the marks", "About 500 terms; type size is the number of publications, grey value carries weight. No dots, no boxed labels, no leader lines at the overview: dense type reads as texture.",
     "Place names and phrases become the marks at the overview, sized and greyed by works. No white label boxes on the map, no strips, no leaders, no work titles.", "2"),
    ("One colour, one meaning", "A single soft, blurred overlay (trend) that is neutral almost everywhere and coloured only where the signal is strong. No patchwork.",
     "Colour means one thing: research against builders, two hues, on small marks (or one soft overlay that is neutral where the sides are even). Five source colours go.", "3"),
    ("Quiet terrain", "A soft grey density cloud with many hairline contours at low contrast. It sets the ground without competing with the words.",
     "Keep the contours, drop the glow and the heavy region lines: a grey fog with hairlines, and regions as one dashed hairline where they meet.", "4"),
    ("Very few controls", "Search and two legends. The interaction is hover: mouse over the map to read.",
     "A short jig: colour (two sides or ink), time window. Hover on a dot shows the work (title, source, venue, date, cluster line, click to pin), as the old Cluster Atlas did.", "5"),
    ("Soft ink", "Dark navy grey type, not black; no shadows on the map. Hierarchy comes from size and grey, not from boxes.",
     "Words on the map in soft ink (#2B2F45) and greys. White cards with ink borders and hard shadows stay, for controls and cards only.", "6"),
]


def ref(src, alt, label):
    return (f'<figure style="margin: 0; display: flex; flex-direction: column; gap: 6px">'
            f'<img src="img/{src}" alt="{esc(alt)}" style="width: 100%; height: auto; border: 1px solid #B9AE95">'
            f'<figcaption style="font-size: 12px; color: #5A5446">{label}</figcaption></figure>')


rows = []
for i, (t, son, ours, c) in enumerate(POINTS):
    a = "r12-ref-son-full.png" if c == "full" else f"r12-ref-son-{c}.png"
    b = "r12-ref-v2-full.png" if c == "full" else f"r12-ref-v2-{c}.png"
    rows.append(
        f'<div style="display: grid; grid-template-columns: 300px 290px 290px minmax(0, 1fr); gap: 18px; align-items: start; border-top: 1.5px solid {INK}; padding-top: 14px">'
        f'<div style="display: flex; flex-direction: column; gap: 6px"><div style="font-family: {MONO}; font-size: 11px; color: #4C4F69">0{i + 1}</div>'
        f'<div style="font-size: 22px; line-height: 1.15">{esc(t)}</div><div style="font-size: 14px; line-height: 1.5; color: #3B372F">{esc(son)}</div></div>'
        + ref(a, f"State of Neuroscience, detail for point {i + 1}", "State of Neuroscience (reference)")
        + ref(b, f"atlas-v2, detail for point {i + 1}", "atlas-v2 today")
        + f'<div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 12px 14px; font-size: 14px; line-height: 1.5"><div style="font-size: 15px; font-weight: 600; margin-bottom: 4px">What we change</div>{esc(ours)}</div></div>')

top = (f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px">'
       + ref("r12-ref-son-full.png", "State of Neuroscience 2025, semantic trend map, as Peter saw it on 4 Dec 2026",
             "REFERENCE ONLY. State of Neuroscience 2025, semantic trend map (The Transmitter; another studio's work). Peter's screenshot, 4 Dec 2026.")
       + ref("r12-ref-v2-full.png", "atlas-v2, Atlas converged, as Peter saw it on 4 Dec 2026",
             "Ours: atlas-v2, “Atlas, converged”, with the jig open. Peter's screenshot, 4 Dec 2026.") + "</div>")
keep = MB.cards([("What we keep that they lack", "Works as dots when zoomed in, regions, the sources (as two sides), time, the box finding, search read by Jev. Each comes back quietly, one layer at a time."),
                 ("What goes", "The frame around the map, boxed labels with hard shadows, the source strips, five hues, the glow, reading marks as symbols on the map, controls above the map and the panel below it."),
                 ("What stays from our look", "Warm ground, Schibsted Grotesk with Spline Sans Mono for numbers, white cards and controls with ink borders and hard shadows (off the map), selection #F9E2AF, search hits #EA76CB.")])
body = top + "".join(rows) + keep + MB.foot("Crops of Peter's two screenshots (4 Dec 2026) by design/round-4/make_board28.py. The six points are the lead's reading of why their map reads better, in Peter's words: “infinitely nicer than ours”, “a box in a box in a box”.")
(MB.PROJ / "28-why-theirs-reads-better.dc.html").write_text(MB.page(
    "Why their map reads better", "4 DEC · AFTER STATE OF NEUROSCIENCE", "Why their map reads better",
    "State of Neuroscience's map is less ambitious than ours and much calmer. Six reasons, each paired with what we change. Their map is shown for reference only.",
    body, 2116))
print("wrote 28")
