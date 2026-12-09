"""The pictures of the Method page, drawn as inline SVG (method-textbook, 5 Dec 2026).

Two kinds. A schematic (sch_*) explains an idea with made-up shapes: it carries no number and says "Schematic" in its
caption. A figure (fig_*) draws data: every value comes from method/data/figures.json or atlas-v4/atlas.v1.json,
through the facts build_method.py puts on the page, and every number it prints is a fact (scripts/launch/check_method.py
checks this). Axis tick labels are marked class="tick"; the check reads them as a scale, not as a finding.

No script, no style attribute (the public build's content security policy allows neither): looks come from classes the
page's <style> defines. Every figure has a <title> and a <desc>, and each data mark a <title> for a hover note.
"""
import base64, html, math, random

import numpy as np

esc = html.escape


def svg(w, h, body, label, desc, cls="fig-svg"):
    return (f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t-{label} d-{label}">'
            f'<title id="t-{label}">{esc(desc[0])}</title><desc id="d-{label}">{esc(desc[1])}</desc>{body}</svg>')


def text(x, y, s, cls="lab", anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{esc(s)}</text>'


def dots_path(pts, r=1.0):
    """many small dots as one path of zero-length strokes (round caps draw the dot)"""
    return "".join(f"M{x:.1f} {y:.1f}h0" for x, y in pts)


def figure(inner, caption, kind="fig", fid=None):
    idattr = f' id="{fid}"' if fid else ""
    return f'<figure class="{kind}"{idattr}>{inner}<figcaption>{caption}</figcaption></figure>'


# ---------- schematics: shapes, no data ----------

def _cloud(rng, cx, cy, n, sx, sy):
    return [(cx + rng.gauss(0, sx), cy + rng.gauss(0, sy)) for _ in range(n)]


def sch_shadow():
    """Seen from above, two groups sit far apart in depth; flattened onto the front, one hides behind the other."""
    rng = random.Random(3)
    W, H = 640, 250
    a_top = _cloud(rng, 150, 70, 14, 14, 9)
    b_top = _cloud(rng, 160, 185, 14, 14, 9)
    # front view: same across position, height from a third coordinate that both groups share
    a_front = [(x + 300, 120 + rng.gauss(0, 12)) for x, _ in a_top]
    b_front = [(x + 300, 124 + rng.gauss(0, 12)) for x, _ in b_top]
    out = [f'<rect x="40" y="22" width="230" height="200" class="panel"/>',
           text(40, 14, "Seen from above", "cap"),
           text(255, 238, "depth: front to back", "lab mute", "end"),
           f'<path d="M30 40 V205" class="axis-arrow" marker-end="url(#ah)"/>',
           f'<rect x="370" y="22" width="230" height="200" class="panel"/>',
           text(370, 14, "Flattened onto the front", "cap"),
           f'<path d="M290 122 H350" class="flow-arrow" marker-end="url(#ah)"/>',
           text(320, 112, "flatten", "lab mute", "middle")]
    for pts, cls in ((a_top, "d-a"), (b_top, "d-b")):
        out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="{cls}"/>' for x, y in pts]
    out += [text(205, 74, "A", "big"), text(215, 190, "B", "big")]
    for pts, cls in ((b_front, "d-b"), (a_front, "d-a")):
        out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="{cls}"/>' for x, y in pts]
    out.append(text(530, 126, "A on B", "big"))
    defs = '<defs><marker id="ah" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L8 4 L0 8 z" class="ah"/></marker></defs>'
    return svg(W, H, defs + "".join(out), "shadow",
               ("Schematic: a shadow loses depth",
                "Two groups of dots, A and B, sit far apart from front to back. Flattened onto the front, B lands right behind A."))


def _groups(rng, centres, n, spread):
    pts, lab = [], []
    for g, (cx, cy) in enumerate(centres):
        for _ in range(n):
            pts.append((cx + rng.gauss(0, spread), cy + rng.gauss(0, spread)))
            lab.append(g)
    return pts, lab


def sch_umap():
    """UMAP in three panels: ties to nearest neighbours, a random start, the settled layout."""
    rng = random.Random(11)
    W, H, PW = 640, 250, 196
    # the "true" groups, used only to decide the ties
    base, lab = _groups(rng, [(0.25, 0.3), (0.72, 0.28), (0.5, 0.75)], 7, 0.07)
    n = len(base)
    ties = set()
    for i in range(n):
        d = sorted(range(n), key=lambda j: (base[i][0] - base[j][0]) ** 2 + (base[i][1] - base[j][1]) ** 2)
        for j in d[1:4]:
            ties.add((min(i, j), max(i, j)))
    ties.add((0, 7))   # one tie across two groups, as real data has
    start = [(rng.uniform(0.08, 0.92), rng.uniform(0.1, 0.9)) for _ in range(n)]
    # the settled layout: groups pulled together; their places are arbitrary (not the true ones)
    settled_c = [(0.22, 0.7), (0.5, 0.25), (0.8, 0.72)]
    end = [(settled_c[lab[i]][0] + (base[i][0] - [0.25, 0.72, 0.5][lab[i]]) * 0.9,
            settled_c[lab[i]][1] + (base[i][1] - [0.3, 0.28, 0.75][lab[i]]) * 0.9) for i in range(n)]
    cls = ["d-a", "d-b", "d-c"]
    out = []
    titles = ["First: tie each work", "Then: scatter the dots", "Last: pull ties together"]
    subs = ["to its nearest works by text", "on a flat sheet, at random", "push the rest apart; repeat"]
    for p, pts in enumerate((base, start, end)):
        ox = 12 + p * (PW + 20)
        out.append(f'<rect x="{ox}" y="44" width="{PW}" height="190" class="panel"/>')
        out.append(text(ox, 16, titles[p], "cap"))
        out.append(text(ox, 32, subs[p], "lab mute"))
        P = [(ox + 8 + x * (PW - 16), 52 + y * 174) for x, y in pts]
        if p == 0:
            out.append(text(ox + PW - 6, 228, "not a picture of the space", "lab mute", "end"))
        for i, j in sorted(ties):
            out.append(f'<line x1="{P[i][0]:.1f}" y1="{P[i][1]:.1f}" x2="{P[j][0]:.1f}" y2="{P[j][1]:.1f}" class="tie"/>')
        out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.2" class="{cls[lab[i]]}"/>' for i, (x, y) in enumerate(P)]
    return svg(W, H, "".join(out), "umap",
               ("Schematic: how UMAP draws a map",
                "First each work is tied to its nearest works by text. Then the dots are scattered on a sheet. Last, tied dots are "
                "pulled together and the rest pushed apart until the layout settles. Where each group ends up is not set by the text."))


def sch_centring():
    """Two kinds of source each in their own corner; centring each on its own middle lets topics, not kinds, decide."""
    rng = random.Random(5)
    W, H = 640, 230
    topics = [(-0.5, -0.3), (0.45, -0.25), (0.0, 0.5)]
    out = []
    for p, shift in enumerate(((-0.22, -0.12), (0.0, 0.0))):
        ox = 20 + p * 330
        out.append(f'<rect x="{ox}" y="40" width="290" height="180" class="panel"/>')
        out.append(text(ox, 16, ["Before: each kind of source in its own corner", "After: each kind centred on its own middle"][p], "cap"))
        out.append(text(ox, 32, ["papers near papers, stories near stories", "now a topic decides who is near"][p], "lab mute"))
        for _grp, (sx, sy), cls in ((0, shift, "d-r"), (1, (-shift[0], -shift[1]), "d-bld")):
            for tx, ty in topics:
                for _ in range(5):
                    x = ox + 145 + (tx * 0.62 + sx + rng.gauss(0, 0.05)) * 200
                    y = 130 + (ty * 0.62 + sy + rng.gauss(0, 0.05)) * 150
                    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="{cls}"/>')
    out.append(f'<circle cx="390" cy="222" r="4" class="d-r"/>' + text(398, 226, "Researchers", "lab mute"))
    out.append(f'<circle cx="486" cy="222" r="4" class="d-bld"/>' + text(494, 226, "AI builders", "lab mute"))
    return svg(W, H + 10, "".join(out), "centre",
               ("Schematic: centring each kind of source",
                "Before, the researchers' dots and the AI builders' dots each sit in their own corner, whatever their topic. After each kind is "
                "centred on its own middle, dots about the same topic sit together whatever their kind."))


def sch_tree():
    """Ward linkage as a tree cut at two heights."""
    W, H = 640, 250
    leaves = 12
    xs = [40 + i * (560 / (leaves - 1)) for i in range(leaves)]
    # merges: (a, b, height); nodes 0..11 leaves, then new ids
    merges = [(0, 1, 40), (2, 3, 50), (4, 5, 35), (6, 7, 45), (8, 9, 38), (10, 11, 55),
              (12, 13, 95), (14, 15, 90), (16, 17, 100), (18, 19, 160), (21, 20, 200)]
    pos = {i: (xs[i], 0) for i in range(leaves)}
    out = []
    base_y = 215
    nid = leaves
    for a, b, h in merges:
        (xa, ha), (xb, hb) = pos[a], pos[b]
        ya, yb, y = base_y - ha, base_y - hb, base_y - h
        out.append(f'<path d="M{xa:.1f} {ya:.1f}V{y:.1f}H{xb:.1f}V{yb:.1f}" class="tree"/>')
        pos[nid] = ((xa + xb) / 2, h)
        nid += 1
    for x in xs:
        out.append(f'<circle cx="{x:.1f}" cy="{base_y + 6}" r="4.2" class="d-a"/>')
    for y, lab in ((base_y - 125, "cut high: a few regions"), (base_y - 70, "cut low: more places")):
        out.append(f'<line x1="20" x2="620" y1="{y}" y2="{y}" class="cut"/>')
        out.append(text(620, y - 6, lab, "lab", "end"))
    out.append(text(20, 16, "Merge the two closest groups, again and again; cut the tree where you want it", "cap"))
    out.append(text(20, base_y + 28, "each dot a work (in the map they are thousands)", "lab mute"))
    return svg(W, H + 10, "".join(out), "tree",
               ("Schematic: a tree of merges, cut at two heights",
                "Works are merged into groups step by step, closest first. Cutting the tree high gives a few big regions; "
                "cutting it lower gives more, smaller places inside them."))


def sch_core():
    """A place, the rim that gives no picks (the fifth of its works farthest from the middle by text: a fifth of the
    disc's area, so the line sits at the square root of four fifths of its radius), and a work inside the line that
    carries no top phrase and whose neighbours live elsewhere."""
    rng = random.Random(9)
    W, H = 640, 262
    cx, cy = 150, 130
    out = [text(20, 16, "Who can be a pick", "cap")]
    out.append(f'<circle cx="{cx}" cy="{cy}" r="100" class="place"/>')
    rim = 100 * math.sqrt(0.8)
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{rim:.1f}" class="core"/>')
    pts = []
    for _ in range(46):
        r = 98 * math.sqrt(rng.random())
        t = rng.random() * 2 * math.pi
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t), r))
    for x, y, r in pts:
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" class="{"d-in" if r < rim else "d-out"}"/>')
    # the loner: inside the line, but no top phrase and its neighbours elsewhere
    lx, ly = cx + 18, cy - 14
    out.append(f'<circle cx="{lx}" cy="{ly}" r="5" class="d-x"/>')
    for k in range(3):
        out.append(f'<line x1="{lx}" y1="{ly}" x2="{lx + 190 + k * 18}" y2="{ly - 40 + k * 22}" class="tie dashed"/>')
        out.append(f'<circle cx="{lx + 190 + k * 18}" cy="{ly - 40 + k * 22}" r="3.6" class="d-out"/>')
    out.append(text(lx + 226, ly - 52, "its nearest works by text", "lab mute"))
    out.append(text(lx + 226, ly - 38, "are in another place", "lab mute"))
    out.append(text(cx, cy + 118, "the place", "lab mute", "middle"))
    out.append(f'<path d="M{cx + 67} {cy + 67} L{cx + 140} {cy + 92}" class="lead"/>')
    out.append(text(cx + 146, cy + 88, "the rim: the fifth of its works farthest", "lab"))
    out.append(text(cx + 146, cy + 102, "from its middle by text gives no picks", "lab"))
    out.append(f'<path d="M{lx + 6} {ly + 4} L{cx + 140} {cy + 30}" class="lead"/>')
    out.append(text(cx + 146, cy + 28, "inside, yet not a pick: no top phrase,", "lab"))
    out.append(text(cx + 146, cy + 42, "and its neighbours by text live elsewhere", "lab"))
    return svg(W, H, "".join(out), "core",
               ("Schematic: the on-topic test",
                "A place drawn as a disc. A dashed line sets off the fifth of its works farthest from the middle by text: none "
                "of them can be a pick. A work inside the line can still be passed over, when it carries none of the place's top "
                "phrases and too few of its nearest works by text are in the place."))


def _hull(pts):
    """the corners of the smallest convex shape around some points, in order around it"""
    pts = sorted(set(pts))

    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def _outline(pts, pad):
    """a closed line around some dots: their hull pushed out by pad, round at the corners, so it cuts no dot"""
    h = _hull(pts)
    d = ""
    for i, (x0, y0) in enumerate(h):
        x1, y1 = h[(i + 1) % len(h)]
        k = pad / math.hypot(x1 - x0, y1 - y0)
        ox, oy = (y1 - y0) * k, -(x1 - x0) * k   # pushed out, away from the hull
        d += f'{"A%d %d 0 0 1 " % (pad, pad) if i else "M"}{x0 + ox:.1f} {y0 + oy:.1f}L{x1 + ox:.1f} {y1 + oy:.1f}'
    return d + f'A{pad} {pad} 0 0 1 {d[1:d.index("L")]}Z'


TWO_WAYS = {"seed": 3, "centres": [(55, 80), (150, 120), (235, 75)],
            # three works between the crowds: where, and the crowd whose outline takes it (the nearest)
            "between": [((86, 95), 0), ((119, 105), 1), ((201, 95), 2)]}


def _two_ways_marks(seed=None):
    """the marks of sch_two_ways as offsets inside a panel: three crowds of five and the three works between them.
    A draw is taken again while it would touch another mark, stray from its crowd or reach the top band."""
    rng = random.Random(TWO_WAYS["seed"] if seed is None else seed)
    taken = [p for p, _ in TWO_WAYS["between"]]
    crowds = []
    for cx, cy in TWO_WAYS["centres"]:
        crowd = []
        while len(crowd) < 5:
            (p,) = _cloud(rng, cx, cy, 1, 16, 14)
            if math.dist(p, (cx, cy)) <= 26 and p[1] >= 58 and all(math.dist(p, q) >= 13 for q in taken + crowd):
                crowd.append(p)
        crowds.append(crowd)
        taken += crowd
    return crowds, TWO_WAYS["between"]


def sch_two_ways():
    """Two ways to make regions. Found: outlines around crowds, named after. Written: descriptions first, each work
    sorted alone. Both panels hold the same marks at the same offsets, so only the way of grouping differs."""
    W, H, PAD, R = 640, 190, 10, 4.2
    LX, RX = 20, 340
    crowds, between = _two_ways_marks()
    out = [text(LX, 16, "Found: group first, name after", "cap"),
           text(RX, 16, "Written: describe first, sort after", "cap"),
           f'<line x1="320" x2="320" y1="30" y2="170" class="grid"/>']

    # left: an outline around each crowd and the works nearest to it, then a line for the name it gets afterwards
    for g, pts in enumerate(crowds):
        mine = [(LX + x, y) for x, y in pts + [p for p, to in between if to == g]]
        out.append(f'<path d="{_outline(mine, PAD)}" class="tree"/>')
        bx, by = max(mine, key=lambda p: p[1])   # the lowest dot: the outline passes straight under it
        top = by + PAD + 2
        out.append(f'<path d="M{bx:.1f} {top:.1f}v10m-3 -4l3 4l3 -4" class="link"/>')
        out.append(f'<line x1="{bx - 22:.1f}" x2="{bx + 22:.1f}" y1="{top + 13:.1f}" y2="{top + 13:.1f}" class="base"/>')
        out += [f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R}" class="d-a"/>' for x, y in mine]
    out.append(text(LX, 184, "outlines follow the crowds", "lab mute"))

    # right: three descriptions, each with its mark, and every work drawn as the mark of the description it fits
    def mark(x, y, shape, accent=False):
        if shape == 0:
            return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{R}" class="{"d-b" if accent else "d-a"}"/>'
        if shape == 1:
            return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" class="{"ring-b" if accent else "ring"}"/>'
        return f'<path d="M{x - 3.5:.1f} {y - 3.5:.1f}h7v7h-7z" class="ring"/>'   # a path: the page dims a rect under the pointer

    for g, (cx, _) in enumerate(TWO_WAYS["centres"]):
        x0 = RX + cx - 16
        out.append(mark(x0 - 10, 38, g))
        out += [f'<line x1="{x0}" x2="{x0 + 40}" y1="{y}" y2="{y}" class="base"/>' for y in (32, 38, 44)]
        out += [mark(RX + x, y, g) for x, y in crowds[g]]
    # asked alone, a work between two crowds can fit the description of the crowd it sits further from
    fits = [(0, False), (0, True), (1, True)]
    out += [mark(RX + x, y, shape, accent) for ((x, y), _), (shape, accent) in zip(between, fits)]
    out.append(text(RX, 184, "each work is asked alone", "lab mute"))
    return svg(W, H, "".join(out), "twoways",
               ("Schematic: two ways to make regions",
                "On the left, outlines are drawn around three crowds of dots and named afterwards. On the right, three written "
                "descriptions come first and each dot takes the shape of the description it fits, wherever it sits."))


# ---------- figures: data ----------

def fig_sources(rows):
    """rows: [(label, group 'r'|'b', value int, value text)] works on the map per source"""
    W, rowh, left = 640, 26, 210
    H = len(rows) * rowh + 26
    vmax = max(v for _, _, v, _ in rows)
    out = []
    for i, (lab, grp, v, vt) in enumerate(rows):
        y = 8 + i * rowh
        w = max(2, (W - left - 70) * v / vmax)
        out.append(text(left - 10, y + 15, lab, "lab", "end"))
        out.append(f'<rect x="{left}" y="{y + 4}" width="{w:.1f}" height="14" rx="2" class="bar-{grp}"><title>{esc(lab)}: {esc(vt)} works</title></rect>')
        out.append(text(left + w + 6, y + 15, vt, "val"))
    out.append(f'<circle cx="{left + 4}" cy="{H - 8}" r="4" class="d-r"/>' + text(left + 12, H - 4, "Researchers", "lab mute"))
    out.append(f'<circle cx="{left + 100}" cy="{H - 8}" r="4" class="d-bld"/>' + text(left + 108, H - 4, "AI builders", "lab mute"))
    return svg(W, H, "".join(out), "sources", ("Works on the map by source",
                                              "A bar per source, longest for arXiv and Hacker News; the researchers' sources in purple, the AI builders' in orange."))


def _vec(b64):
    return np.frombuffer(base64.b64decode(b64), dtype="<f4")


def fig_barcodes(vecs, labels, notes):
    """the text vectors of three works as barcodes: one thin bar per number, up for above zero, down for below"""
    W, rowh = 640, 74
    H = rowh * len(vecs) + 6
    vs = [_vec(b) for b in vecs]
    m = max(float(np.abs(v).max()) for v in vs)
    out = []
    for r, (v, lab, note) in enumerate(zip(vs, labels, notes)):
        y0 = 8 + r * rowh
        out.append(text(0, y0 + 10, lab, "lab strong"))
        if note:
            out.append(text(W, y0 + 10, note, "val", "end"))
        mid = y0 + 44
        step = W / len(v)
        d = "".join(f"M{(i + .5) * step:.2f} {mid}V{mid - x / m * 26:.1f}" for i, x in enumerate(v))
        out.append(f'<path d="{d}" class="code-{r}"/>')
        out.append(f'<line x1="0" x2="{W}" y1="{mid}" y2="{mid}" class="base"/>')
    return svg(W, H, "".join(out), "barcode", ("Three works as their text vectors",
                                               "Each work's vector drawn as a barcode of thin bars, one per number. The first two, both about "
                                               "Nvidia and Hugging Face, have similar patterns; the third, about something else, does not."))


def _scale(v, a, b, A, B):
    return A + (v - a) / (b - a) * (B - A)


def fig_keep(keep, fmt_pct, fmt_n):
    """share of each work's text neighbours among its k nearest dots, for the map, a flat shadow and chance"""
    W, H = 640, 300
    L, R, T, Bm = 46, 128, 16, 44
    ks = keep["ks"]
    lx = lambda k: _scale(math.log10(k), math.log10(ks[0]), math.log10(ks[-1]), L, W - R)
    ly = lambda s: _scale(s, 0, 1, H - Bm, T)
    out = []
    for s in (0, .25, .5, .75, 1):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{ly(s):.1f}" y2="{ly(s):.1f}" class="grid"/>')
        out.append(text(L - 6, ly(s) + 4, f"{int(s * 100)}%", "tick", "end"))
    for k in ks:
        out.append(text(lx(k), H - Bm + 16, fmt_n(k), "tick", "middle"))
    out.append(text((L + W - R) / 2, H - 8, "nearest dots looked at (each step about three times more)", "lab mute", "middle"))
    series = [("umap", "The map (UMAP)", "s-umap"), ("flat", "A flat shadow (PCA)", "s-flat"), ("chance", "Chance", "s-chance")]
    for key, name, cls in series:
        ys = keep[key]
        d = "M" + " L".join(f"{lx(k):.1f} {ly(s):.1f}" for k, s in zip(ks, ys))
        out.append(f'<path d="{d}" class="line {cls}"/>')
        for k, s in zip(ks, ys):
            out.append(f'<circle cx="{lx(k):.1f}" cy="{ly(s):.1f}" r="4" class="pt {cls}"><title>{esc(name)}: '
                       f'{fmt_pct(key, s)}% of the nearest works by text are among the {fmt_n(k)} nearest dots</title></circle>')
        out.append(text(W - R + 10, ly(ys[-1]) + 4, name, "lab " + cls + "-t"))
        out.append(text(W - R + 10, ly(ys[-1]) + 18, fmt_pct(key, ys[-1]) + "%", "val"))
    # one direct label at the smallest step for the map
    out.append(text(lx(ks[0]) + 8, ly(keep["umap"][0]) - 8, fmt_pct("umap", keep["umap"][0]) + "%", "val"))
    return svg(W, H, "".join(out), "keep", ("How many text neighbours the map keeps nearby",
                                            "Three rising lines. The map's line rises fastest, well above a flat shadow's, which is "
                                            "above chance. Looking at more nearby dots finds more of a work's nearest works by text."))


def fig_pairs(pairs, names, hi):
    """the regions in pairs: text distance against map distance; hi = {(a, b): label}"""
    W, H = 640, 330
    L, R, T, Bm = 50, 20, 16, 48
    tx = [p["text"] for p in pairs]
    mp = [p["map"] for p in pairs]
    x0, x1 = min(tx) * 0.95, max(tx) * 1.02
    y0, y1 = 0, max(mp) * 1.08
    sx = lambda v: _scale(v, x0, x1, L, W - R)
    sy = lambda v: _scale(v, y0, y1, H - Bm, T)
    out = []
    for t in _ticks(y0, y1, 4):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" class="grid"/>')
        out.append(text(L - 6, sy(t) + 4, f"{t:g}", "tick", "end"))
    for t in _ticks(x0, x1, 5):
        out.append(text(sx(t), H - Bm + 16, f"{t:g}", "tick", "middle"))
    out.append(text((L + W - R) / 2, H - 10, "how different their texts are (one minus the cosine similarity of their average texts)", "lab mute", "middle"))
    out.append(f'<text x="14" y="{(T + H - Bm) / 2:.0f}" class="lab mute" text-anchor="middle" transform="rotate(-90 14 {(T + H - Bm) / 2:.0f})">how far apart on the map</text>')
    for p in pairs:
        key = (p["a"], p["b"])
        cls = "pt pair hi" if key in hi else "pt pair"
        out.append(f'<circle cx="{sx(p["text"]):.1f}" cy="{sy(p["map"]):.1f}" r="{5 if key in hi else 4}" class="{cls}">'
                   f'<title>{esc(names[str(p["a"])])} and {esc(names[str(p["b"])])}</title></circle>')
    for (a, b), lab in hi.items():
        p = next(q for q in pairs if q["a"] == a and q["b"] == b)
        x, y = sx(p["text"]), sy(p["map"])
        anchor = "start" if x < (L + W - R) / 2 else "end"
        dx = 10 if anchor == "start" else -10
        dy = 22 if "close on the map" in lab else -12   # a low dot is labelled below it, where the cloud is empty
        out.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + dx * 0.8:.1f}" y2="{y + dy * 0.6:.1f}" class="lead"/>')
        out.append(text(x + dx, y + dy, lab, "lab strong halo", anchor))
    return svg(W, H, "".join(out), "pairs", ("Region pairs: distance by text against distance on the map",
                                             "A loose cloud of dots rising only slightly from left to right: regions far apart by text "
                                             "are not reliably far apart on the map."))


def _ticks(a, b, n):
    span = b - a
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    t = math.ceil(a / step) * step
    out = []
    while t <= b + 1e-9:
        out.append(round(t, 6))
        t += step
    return out


def fig_stranded(st, sample, when):
    """one panel of the stranded case: when: 'before' or 'after'"""
    W, H = 310, 310
    pad = 8
    sx = lambda v: pad + v * (W - 2 * pad)
    sy = lambda v: pad + v * (H - 2 * pad)
    out = [f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" class="panel"/>']
    out.append(f'<path d="{dots_path([(sx(x), sy(y)) for x, y in sample[when]])}" class="bg-dots"/>')
    nb = [(sx(w[when][0]), sy(w[when][1])) for w in st["neighbours"]]
    out.append(f'<path d="{dots_path(nb)}" class="nb-dots"/>')
    me = st["work"][when]
    mx, my = sx(me[0]), sy(me[1])
    if when == "before":
        med = np.median(np.array([w["before"] for w in st["neighbours"]]), axis=0)
        qx, qy = sx(float(med[0])), sy(float(med[1]))
        out.append(f'<line x1="{mx:.1f}" y1="{my:.1f}" x2="{qx:.1f}" y2="{qy:.1f}" class="far"/>')
        out.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="3" class="median"/>')
        out.append(text((mx + qx) / 2 + 8, (my + qy) / 2, "far", "lab strong"))
    out.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="7" class="case"><title>{esc(st["work"]["title"])}</title></circle>')
    return svg(W, H, "".join(out), "strand-" + when,
               (("Before the fix" if when == "before" else "After the fix") + ": where the story and its nearest works by text sit",
                "Grey dots are a sample of the map. Dark dots are the story's nearest works by text. The ringed dot is the story."
                + (" A line runs from it to the middle of its neighbours, far away." if when == "before" else " It now sits among them.")),
               cls="fig-svg strand")


def fig_months(rows, months, month_label):
    """small multiples: works per month per stream, each row its own scale. rows: [(name, group, [counts], total text, max text)]"""
    W, rowh, left = 640, 46, 150
    H = rowh * len(rows) + 24
    n = len(months)
    bw = (W - left - 8) / n
    out = []
    for r, (name, grp, vals, tot, mx) in enumerate(rows):
        y0 = 6 + r * rowh
        m = max(vals) or 1
        out.append(text(left - 12, y0 + 18, name, "lab", "end"))
        out.append(text(left - 12, y0 + 32, tot + " works", "val mute", "end"))
        for i, v in enumerate(vals):
            h = 34 * v / m
            if v:
                out.append(f'<rect x="{left + i * bw + 1:.1f}" y="{y0 + 36 - h:.1f}" width="{bw - 2:.1f}" height="{h:.1f}" rx="1" class="bar-{grp}">'
                           f'<title>{esc(name)}, {esc(month_label(months[i]))}: {v:,}</title></rect>')
        out.append(f'<line x1="{left}" x2="{W - 8}" y1="{y0 + 36.5}" y2="{y0 + 36.5}" class="base"/>')
        out.append(text(W - 8, y0 + 8, "tallest " + mx, "val mute", "end"))
    for i, mo in enumerate(months):
        if mo.endswith("-01") or i == n - 1:
            out.append(text(left + (i + .5) * bw, H - 6, month_label(mo), "tick", "end" if i == n - 1 else "middle"))
    return svg(W, H, "".join(out), "months", ("Works per month, by stream",
                                              "Six rows of monthly bars. arXiv and Hacker News are steady; venue papers and talks come in "
                                              "a few tall spikes when a conference publishes or an event happens."))


def fig_two_cuts(rows, match, match_txt):
    """Which regions two methods both find: a row per region of the map, with the written region most of its works got.
    rows: [(code, region name, written region name, share a, share b, a text, b text)], where a is the share of the
    region's works with that written region and b the share of that written region's works that sit in the region
    (0..1; the texts are the page's facts). match: the share of all works in the matching region, match_txt as printed.
    Two marks on one scale per row, no bars: a row reads as a pair, and both marks far right means the same group."""
    W, rowh, top0 = 640, 28, 30
    X0, X1, NAME, VAL = 300, 580, 288, 590
    rows = sorted(rows, key=lambda r: (-r[3], int(r[0])))
    H = top0 + rowh * len(rows) + 40
    bottom = top0 + rowh * len(rows) + 4
    px = lambda share: X0 + share * (X1 - X0)
    out = []
    for share, lab in ((0, "0"), (.5, "50"), (1, "100%")):
        out.append(f'<line x1="{px(share):.1f}" x2="{px(share):.1f}" y1="{top0 - 4}" y2="{bottom}" class="grid"/>')
        out.append(text(px(share), bottom + 16, lab, "tick", "middle"))
    out.append(text((X0 + X1) / 2, bottom + 32, "share of works", "tick", "middle"))
    # all works, as a line to read the rows against
    mx = px(match)
    out.append(f'<line x1="{mx:.1f}" x2="{mx:.1f}" y1="{top0 - 8}" y2="{bottom}" class="ref"/>')
    label = f"all works {match_txt}%"
    out.append(text(mx, 16, label, "val", "middle"))
    # the key sits left of that label; where the label would run into it, the caption alone says what the marks are
    if mx - len(label) * 6.9 / 2 > 384:
        out.append(f'<circle cx="20" cy="12" r="4" class="d-b"/>' + text(28, 16, "of the map region's works", "lab mute"))
        out.append(f'<circle cx="196" cy="12" r="4" class="ring"/>' + text(204, 16, "of the written region's works", "lab mute"))
    for i, (code, name, written, a, b, a_txt, b_txt) in enumerate(rows):
        top = top0 + i * rowh
        y = top + 13
        out.append(f'<g><title>{esc(name)}: {esc(a_txt)}% of its works got the written region {esc(written)}. '
                   f'{esc(b_txt)}% of that written region\'s works sit in it.</title>'
                   + text(NAME, top + 12, name, "lab", "end") + text(NAME, top + 24, "written: " + written, "sub", "end")
                   + f'<line x1="{px(a):.1f}" x2="{px(b):.1f}" y1="{y}" y2="{y}" class="link"/>'
                   + f'<circle cx="{px(a):.1f}" cy="{y}" r="4" class="d-b"/>'
                   + f'<circle cx="{px(b):.1f}" cy="{y}" r="4" class="ring"/>'
                   + text(VAL, top + 17, f"{a_txt} / {b_txt}", "val") + '</g>')
    return svg(W, H, "".join(out), "twocuts",
               ("Which regions both methods find",
                "A row per region of the map, with two marks on a scale from none to all of the works. The filled dot is the "
                "share of the region's works that got the written region named under it. The ring is the share of that "
                "written region's works that sit in the region. Rows run from the highest filled dot to the lowest."))
