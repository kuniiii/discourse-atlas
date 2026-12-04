"""Boards 29 to 35 of the round-2 canvas (4 Dec 2026): the closest zoom, after State of Neuroscience. Everything on a
board comes from data_v9.json (design/round-4/render_v9.py); this file only places and writes. Labels are placed by
code with Schibsted Grotesk widths measured in Chrome (fontw_v9.json), so none overlap and none leave their frame.

  .venv/bin/python -I design/round-4/make_boards_v9.py
"""
import html, json, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parents[1] / "design" / "round-2" / "canvas" / "project"
D = json.load(open(HERE / "data_v9.json"))
FW = json.load(open(HERE / "fontw_v9.json"))
WK = {w["id"]: w for w in D["works"]}
W, H = D["view"]["W"], D["view"]["H"]
INK, GROUND, SEL = "#1E1E2E", "#E6E1D2", "#F9E2AF"
RES, BLD = "#2F5FA8", "#C2571F"
SOFT = "#2B2F45"          # soft ink for words on the map
GREY = "#8E8676"
MONO = "'Spline Sans Mono', monospace"
SIDEC = {"research": RES, "builders": BLD}
esc = lambda s: html.escape(str(s), quote=True)
B = D["breaks"]; HERE_ = D["here"]


def tw(s, size, weight=400, ls=0.0):
    t = FW[str(weight)]
    return sum(t.get(ch, 60) for ch in s) * size / 100 + ls * size * len(s)


def mw(s, size):
    return len(s) * FW["mono"] * size / 100


def mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


class Placer:
    def __init__(self, w, h, margin=6, pad=3):
        self.w, self.h, self.m, self.p, self.boxes = w, h, margin, pad, []

    def ok(self, b, inside=None):
        x0, y0, x1, y1 = b
        if x0 < self.m or y0 < self.m or x1 > self.w - self.m or y1 > self.h - self.m:
            return False
        if inside and not inside(b):
            return False
        p = self.p
        return all(x1 + p <= c[0] or x0 - p >= c[2] or y1 + p <= c[1] or y0 - p >= c[3] for c in self.boxes)

    def take(self, cands, inside=None):
        for b in cands:
            if self.ok(b, inside):
                self.boxes.append(b)
                return b
        return None


def box_at(x, y, w, h, anchor):
    """anchor: c centre, l text starts at x, r text ends at x, t centred above y, b centred below y"""
    return {"c": (x - w / 2, y - h / 2, x + w / 2, y + h / 2), "l": (x, y - h / 2, x + w, y + h / 2),
            "r": (x - w, y - h / 2, x, y + h / 2), "t": (x - w / 2, y - h, x + w / 2, y), "b": (x - w / 2, y, x + w / 2, y + h)}[anchor]


def lab(b, text, size, color=SOFT, weight=400, extra=""):
    return (f'<div data-lab="1" style="position: absolute; left: {b[0]:.1f}px; top: {b[1]:.1f}px; font-size: {size:.1f}px; '
            f'line-height: 1.2; white-space: nowrap; color: {color}; font-weight: {weight}; {extra}">{text}</div>')


def svg(inner, w=W, h=H):
    return f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="position: absolute; left: 0; top: 0" aria-hidden="true">{inner}</svg>'


def dot(x, y, r, fill, op=1.0, stroke=None, sw=0):
    s = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" fill-opacity="{op}"{s}></circle>'


def edge_op(x, y, w=W, h=H, f=40):
    return max(0.0, min(1.0, min(x, y, w - x, h - y) / f))


def layer(key, inner):
    return f'<div style="display: {{{{show.{key}}}}}; position: absolute; left: 0; top: 0; width: 100%; height: 100%">{inner}</div>'


def frame(imgs, layers, w=W, h=H, note=None):
    im = "".join(f'<img src="img/{src}" alt="{esc(alt)}" style="display: {disp}; position: absolute; left: 0; top: 0; width: {w}px; height: {h}px">'
                 for src, alt, disp in imgs)
    f = f'<div data-frame="1" style="position: relative; width: {w}px; height: {h}px; flex: none">{im}{"".join(layers)}</div>'
    if not note:
        return f
    return (f'<div style="display: flex; flex-direction: column; gap: 6px"><div style="align-self: flex-end; font-family: {MONO}; font-size: 10.5px; color: #6C6F85">'
            f'{esc(note)}</div>{f}</div>')


def tooltip(w, x, y, width=330, pin=True):
    sub = " · ".join(v for v in (w["lens1"], w["src"] if w["src"] not in ("HN",) else "", w["date"], w["sig"]) if v)
    cl = D["clusters_in_view"].get(str(w["cl"]), {}).get("name") or ""
    return (f'<div data-card="1" style="position: absolute; left: {x:.0f}px; top: {y:.0f}px; width: {width}px; box-sizing: border-box; '
            f'background: #FFFFFF; border: 1.5px solid {INK}; box-shadow: 3px 3px 0 {INK}; padding: 10px 12px; font-size: 13px; line-height: 1.4; '
            f'display: flex; flex-direction: column; gap: 3px">'
            f'<div style="font-weight: 600; font-size: 14px">{esc(w["title"])}</div>'
            f'<div style="color: #4C4F69">{esc(sub)}</div>'
            f'<div style="color: #4C4F69">Cluster: {esc(cl or "outside the two that fill this view")}</div>'
            f'<div style="color: #4C4F69">Short name “{esc(w["sn"])}”: {esc(w["sn_kind"])}. Pulled by {w["pull"]} works here.</div>'
            + (f'<div style="color: #6C6F85; font-size: 12px">Click to pin it, with its link.</div>' if pin else "") + '</div>')


def cards(items, cols=3):
    out = "".join(f'<div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 16px; font-size: 14px; line-height: 1.5">'
                  f'<div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">{esc(t)}</div>{b}</div>' for t, b in items)
    return f'<div style="display: grid; grid-template-columns: repeat({cols}, minmax(0, 1fr)); gap: 16px">{out}</div>'


def pills(n):
    return ('<div role="radiogroup" aria-label="State" style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center">'
            f'<span style="font-family: {MONO}; font-size: 11px; margin-right: 4px">STATE</span>'
            f'<sc-for list="{{{{states}}}}" as="s" hint-placeholder-count="{n}">'
            f'<button type="button" role="radio" aria-checked="{{{{s.on}}}}" onClick="{{{{s.pick}}}}" style="min-height: 42px; padding: 0 16px; '
            f'border: 1.5px solid {INK}; border-radius: 21px; background: {{{{s.bg}}}}; box-shadow: {{{{s.shadow}}}}; font: inherit; font-size: 15px; '
            f'color: {INK}; display: flex; gap: 8px; align-items: center"><span style="font-family: {MONO}; font-size: 11px">{{{{s.n}}}}</span>{{{{s.label}}}}</button>'
            '</sc-for></div>')


def logic(states, keys):
    """states: labels; keys: per state, the layer keys shown"""
    allk = sorted({k for ks in keys for k in ks})
    return ("class Component extends DCLogic {\n  renderVals() {\n"
            "    const st = (this.state && this.state.s !== undefined) ? this.state.s : 0;\n"
            f"    const STATES = {json.dumps(states)};\n"
            f"    const KEYS = {json.dumps(keys)};\n"
            f"    const ALL = {json.dumps(allk)};\n"
            "    const states = STATES.map((label, i) => ({ label, n: '0' + (i + 1), on: i === st ? 'true' : 'false', bg: i === st ? '#F9E2AF' : '#FFFFFF',\n"
            "      shadow: i === st ? 'none' : '3px 3px 0 #1E1E2E', pick: () => this.setState({ s: i }) }));\n"
            "    const show = {};\n    ALL.forEach((k) => { show[k] = KEYS[st].includes(k) ? 'block' : 'none'; });\n"
            "    return { states, show };\n  }\n}\n")


def page(title, kicker, h1, lede, body, height, js=None):
    js = js or "class Component extends DCLogic {\n  renderVals() {\n    return {};\n  }\n}\n"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;600;700&amp;display=swap" rel="stylesheet">
<link href="https://fonts.googleapis.com/css2?family=Spline+Sans+Mono:wght@400;500&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
</style>
</helmet>
<div style="background: {GROUND}; color: {INK}; font-family: 'Schibsted Grotesk', system-ui, sans-serif; min-height: 100%; width: 1440px">
<div style="box-sizing: border-box; width: 1440px; padding: 36px 48px 56px; display: flex; flex-direction: column; gap: 20px">
  <div style="display: flex; flex-wrap: wrap; gap: 12px 40px; align-items: flex-end; justify-content: space-between; border-bottom: 1.5px solid {INK}; padding-bottom: 16px">
    <div style="display: flex; flex-direction: column; gap: 6px">
      <div style="font-family: {MONO}; font-size: 12px; letter-spacing: 0.08em">{esc(kicker)}</div>
      <h1 style="margin: 0; font-weight: 400; font-size: 52px; line-height: 1.02; letter-spacing: -0.02em">{esc(h1)}</h1>
    </div>
    <p style="margin: 0; max-width: 600px; font-size: 15px; line-height: 1.5; color: #3B372F">{lede}</p>
  </div>
{body}
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{height}}}}}'>
{js}</script>
</body>
</html>
"""


def foot(text):
    return f'<p style="margin: 0; font-size: 12.5px; line-height: 1.5; color: #5A5446">{text}</p>'


def choice(text):
    return (f'<div style="border: 1.5px solid {INK}; background: {SEL}; padding: 12px 16px; font-size: 15px; line-height: 1.5">'
            f'<b>Your choice:</b> {text}</div>')


SRC_NOTE = ("Counts, positions, short names and rings are computed by design/round-4/render_v9.py from corpus/ (full-text map of "
            "3 Dec 2026; data_v9.json); this board is written by design/round-4/make_boards_v9.py. Cluster and region names are a model's.")
IMG_DEEP = ("r12-deep.png", "The closest zoom around human-agent collaboration: a quiet grey density fog with hairline contours and the dashed border of two regions", "block")


# ---------------------------------------------------------------- shared pieces of the deep view
def border_x(py):
    bl = D["border_line"]
    best = min(bl, key=lambda p: abs(p[1] - py))
    return best[0]


def region_labels(P, y=150):
    """the two regions of the view named on either side of their border, like a boundary on a city map"""
    names = list(D["regions_in_view"].items())[:2]
    left = min(names, key=lambda kv: kv[1]["px"]); right = max(names, key=lambda kv: kv[1]["px"])
    out = []
    bx = border_x(y)
    for (nm, _), side in ((left, "r"), (right, "l")):
        t = nm.upper(); size = 10.5; ls = 0.12
        w_ = tw(t, size, 600, ls)
        b = box_at(bx - 14 if side == "r" else bx + 14, y, w_, size * 1.2, side)
        b = P.take([b])
        if b:
            out.append(lab(b, esc(t), size, "#857C67", 600, f"letter-spacing: {ls}em"))
    return "".join(out)


def side_dots(r=3.4, op=0.85, only=None, dim=None):
    s = []
    for w in D["works"]:
        if only is not None and w["id"] not in only:
            continue
        o = op * edge_op(w["px"], w["py"])
        if dim is not None and w["id"] not in dim:
            o *= 0.28
        s.append(dot(w["px"], w["py"], r, SIDEC[w["side"]], round(o, 2)))
    return "".join(s)


def legend_sides():
    sd = B["sides"]
    return (f'<div style="display: flex; gap: 18px; align-items: center; font-size: 13.5px; color: #3B372F">'
            f'<span style="display: inline-flex; gap: 6px; align-items: center"><span style="width: 9px; height: 9px; border-radius: 50%; background: {RES}"></span>Research (papers) <span style="font-family: {MONO}; font-size: 11px">{sd.get("research", 0)}</span></span>'
            f'<span style="display: inline-flex; gap: 6px; align-items: center"><span style="width: 9px; height: 9px; border-radius: 50%; background: {BLD}"></span>Builders (talks, HN, YC, podcasts) <span style="font-family: {MONO}; font-size: 11px">{sd.get("builders", 0)}</span></span>'
            f'<span style="color: #6C6F85">works in this view</span></div>')


def write(name, text):
    (PROJ / name).write_text(text)
    print("wrote", name, len(text))


BOARDS = {}

# ================================================================ 30 Every work a word
def board30():
    P = Placer(W, H)
    regl = region_labels(P)
    mx = max(w["pull"] for w in D["works"]) or 1
    order = sorted(D["works"], key=lambda w: (-w["pull"], -w["pull_all"], w["id"]))
    placed, unplaced = {}, []
    for w in order:
        t = math.sqrt(w["pull"] / mx)
        size = round(11 + 7 * t, 1)
        weight = 500 if t > 0.55 else 400
        ww, hh = tw(w["sn"], size, weight), size * 1.2
        x, y = w["px"], w["py"]
        c = [box_at(x, y, ww, hh, "c"), box_at(x + 3, y, ww, hh, "l"), box_at(x - 3, y, ww, hh, "r"),
             box_at(x, y - 3, ww, hh, "t"), box_at(x, y + 3, ww, hh, "b")]
        b = P.take(c)
        if b:
            placed[w["id"]] = (b, size, weight, t)
        else:
            unplaced.append(w)
    hover = order[0]
    ink, side, hov = [], [], []
    for w in order:
        if w["id"] in placed:
            b, size, weight, t = placed[w["id"]]
            g = mix("#A39D8C", SOFT, 0.15 + 0.85 * t)
            ink.append(lab(b, esc(w["sn"]), size, g, weight))
            side.append(lab(b, esc(w["sn"]), size, SIDEC[w["side"]], weight, f"opacity: {0.55 + 0.45 * t:.2f}"))
            if w["id"] == hover["id"]:
                hov.append(lab(b, esc(w["sn"]), size, INK, 600, f"background: {SEL}; outline: 1.5px solid {INK}"))
            else:
                hov.append(lab(b, esc(w["sn"]), size, g, weight, "opacity: 0.35"))
    small = "".join(dot(w["px"], w["py"], 2.1, "#8F8979", round(0.8 * edge_op(w["px"], w["py"]), 2)) for w in unplaced)
    small_side = "".join(dot(w["px"], w["py"], 2.1, SIDEC[w["side"]], round(0.7 * edge_op(w["px"], w["py"]), 2)) for w in unplaced)
    hb = placed[hover["id"]][0]
    cx, cy = (hb[0] + hb[2]) / 2, hb[3] + 10
    tip_x = min(max(cx - 165, 12), W - 342); tip_y = cy + 8 if cy + 200 < H else hb[1] - 210
    layers = [layer("ink", svg(small) + regl + "".join(ink)), layer("side", svg(small_side) + regl + "".join(side)),
              layer("hov", svg(small) + regl + "".join(hov) + tooltip(hover, tip_x, tip_y))]
    n_words, n_dots = len(placed), len(unplaced)
    body = (pills(3) + legend_sides() + frame([IMG_DEEP], layers, note="THE CLOSEST ZOOM · 1344 × 756 OF A FULL-BLEED MAP") +
            cards([("What it is", f"State of Neuroscience one level down. At the closest zoom a work is no longer a dot: it is written as its short name, "
                                 f"sized and darkened by how many works here count it among their nearest. Where a name has no room the work stays a small dot: "
                                 f"{n_words} of {B['works_in_view']} works are written here, {n_dots} stay dots. No boxes, no leaders, no titles."),
                   ("Good for", "Reading the place at a glance, with the eye and not the mouse. It is the same grammar as the overview (words are the marks), "
                                "so zooming never changes the kind of picture. Big dark names are the ones to start with."),
                   ("What it costs", f"Short names are found by a rule and some are bland (“{esc(order[3]['sn'])}”). A word's centre is its position, so nearby works "
                                     "push each other aside by a few pixels. Colour by side (state 02) costs some legibility on the rust words.")]) +
            choice("words as the marks at the closest zoom (and dots only when there is no room), or dots with names on hover only. And: ink words, or words tinted research and builders?") +
            foot("Short name rule: a YC company's name; the name before a colon in a title; a phrase of the title that other works share; the work's rarest shared phrase; "
                 f"or the title's first words. Here: {', '.join(f'{k} {v}' for k, v in B['short_name_kinds'].items())}. Size and grey: pull, the number of works in view that list it among "
                 "their 8 nearest in the full text embedding. " + SRC_NOTE))
    js = logic(["Ink words", "Research and builders", "Hover a word"], [["ink"], ["side"], ["hov"]])
    write("30-every-work-a-word.dc.html", page("Every work a word", "CLOSEST ZOOM · CONCEPT A",
          "Every work a word", "The closest zoom borrows State of Neuroscience's grammar: words are the marks. Each work is written as its short name, sized by how central it is here. Hover reads the whole work.",
          body, 1424, js))
    return {"written": n_words, "dots": n_dots, "hover": hover["id"]}


# ================================================================ 31 The loupe
def board31():
    L = D["loupe"]; LX, LY, LR = L["x"], L["y"], L["r"]
    P0 = Placer(W, H)
    regl = region_labels(P0)
    base = svg(side_dots(3.6, 0.8))
    cursor = svg(f'<g stroke="{INK}" stroke-width="1.5"><line x1="{LX - 12}" y1="{LY}" x2="{LX - 4}" y2="{LY}"></line><line x1="{LX + 4}" y1="{LY}" x2="{LX + 12}" y2="{LY}"></line>'
                 f'<line x1="{LX}" y1="{LY - 12}" x2="{LX}" y2="{LY - 4}"></line><line x1="{LX}" y1="{LY + 4}" x2="{LX}" y2="{LY + 12}"></line></g>')
    P1 = Placer(W, H)
    P1.boxes = list(P0.boxes)
    inside = lambda b: all(math.hypot(x - LX, y - LY) < LR - 7 for x, y in ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])))
    marks = sorted(L["marks"], key=lambda m: (-WK[m["id"]]["pull"], m["id"]))
    for m in marks:
        P1.boxes.append((m["lx"] - 5, m["ly"] - 5, m["lx"] + 5, m["ly"] + 5))
    lens_labs, labelled = [], []
    for m in marks:
        w = WK[m["id"]]; size = 12.5; ww, hh = tw(w["sn"], size, 500), size * 1.2
        x, y = m["lx"], m["ly"]
        P1.boxes.remove((x - 5, y - 5, x + 5, y + 5))
        b = P1.take([box_at(x + 8, y, ww, hh, "l"), box_at(x - 8, y, ww, hh, "r"), box_at(x, y - 7, ww, hh, "t"), box_at(x, y + 7, ww, hh, "b")], inside)
        P1.boxes.append((x - 5, y - 5, x + 5, y + 5))
        if b:
            lens_labs.append((w, b)); labelled.append(w["id"])
    hov = max((w for w, _ in lens_labs), key=lambda w: (w["pull"], w["id"]))
    def lens(hover):
        s = [f'<div data-card="1" style="position: absolute; left: {LX - LR:.0f}px; top: {LY - LR:.0f}px; width: {2 * LR}px; height: {2 * LR}px; border-radius: 50%; '
             f'background: #F5F2EA; border: 1.5px solid {INK}; box-shadow: 3px 3px 0 {INK}; box-sizing: border-box"></div>']
        ticks = "".join(f'<line x1="{LX + (LR - 1) * math.cos(a):.1f}" y1="{LY + (LR - 1) * math.sin(a):.1f}" x2="{LX + (LR - 9) * math.cos(a):.1f}" y2="{LY + (LR - 9) * math.sin(a):.1f}" stroke="{INK}" stroke-width="1.2"></line>'
                        for a in [i * math.pi / 2 for i in range(4)])
        ring = f'<circle cx="{LX}" cy="{LY}" r="{LR / L["mag"]:.0f}" fill="none" stroke="#B9AE95" stroke-width="1" stroke-dasharray="3 3"></circle>'
        dots_ = "".join(dot(m["lx"], m["ly"], 4.6, SIDEC[WK[m["id"]]["side"]], 1, "#F5F2EA", 1.2) for m in marks)
        s.append(svg(ticks + ring + dots_))
        for w, b in lens_labs:
            extra = f"background: {SEL}; outline: 1.5px solid {INK}" if (hover and w["id"] == hov["id"]) else ""
            s.append(lab(b, esc(w["sn"]), 12.5, INK if extra else SOFT, 500 if not extra else 600, extra))
        rd = f'×{L["mag"]} · {L["works"]} works · hold L'
        rw = mw(rd, 11) + 24
        s.append(f'<div data-card="1" style="position: absolute; left: {LX - rw / 2:.0f}px; top: {LY + LR + 12:.0f}px; width: {rw:.0f}px; box-sizing: border-box; text-align: center; '
                 f'background: #FFFFFF; border: 1.5px solid {INK}; border-radius: 12px; padding: 2px 0; font-family: {MONO}; font-size: 11px">{esc(rd)}</div>')
        if hover:
            m = next(m for m in marks if m["id"] == hov["id"])
            tx = LX + LR + 28
            s.append(svg(f'<line x1="{m["lx"]:.1f}" y1="{m["ly"]:.1f}" x2="{tx}" y2="{LY - 60}" stroke="{INK}" stroke-width="1"></line>'))
            s.append(tooltip(hov, tx, LY - 120))
        return "".join(s)
    layers = [layer("rest", base + regl + cursor), layer("lens", base + regl + lens(False)), layer("hov", base + regl + lens(True))]
    body = (pills(3) + legend_sides() + frame([IMG_DEEP], layers, note="THE CLOSEST ZOOM · 1344 × 756 OF A FULL-BLEED MAP") +
            cards([("What it is", f"A round magnifier that follows the cursor (or appears where you hold L). Inside, the map is shown {L['mag']} times larger and spread "
                                  f"by a fish-eye, so packed dots come apart and each gets its short name. Here it sits on the densest knot of the view: {L['works']} works, "
                                  f"{len(labelled)} named. Outside, the map stays as it is."),
                   ("Good for", "Reading a knot without zooming further or losing the surroundings: the eye stays on the place, the hand only moves. "
                                "It fits the microscope idea and it is the most playful of the five. Hover inside reads the whole work."),
                   ("What it costs", f"The lens hides a ring of the map under its rim: the dashed circle is the part of the map it shows, and the {L['hidden_under_rim']} works between that circle and the rim are covered. "
                                     "Positions inside are bent, so distances there are not true. It needs a mouse: on touch it would be press and hold.")]) +
            choice("the loupe as an always-on cursor at the closest zoom, as a held key (L), or not at all.") +
            foot("Lens: radius 170 px, shows a map disc of 94 px radius, fish-eye with distortion 2.2 (Sarkar and Brown's graphical fish-eye), names placed by code inside the rim. "
                 "The knot is the peak of the works' density in the view. After Amelia Wattenberger's essay on fish-eye views (research/inspiration.md, 3.8). " + SRC_NOTE))
    js = logic(["The closest zoom", "Loupe on the knot", "Hover in the loupe"], [["rest"], ["lens"], ["hov"]])
    write("31-loupe.dc.html", page("The loupe", "CLOSEST ZOOM · CONCEPT B", "The loupe",
          "A magnifier over the closest zoom: inside it the packed dots come apart and become named marks; outside, the map stays. A microscope you move with the hand.",
          body, 1403, js))
    return {"lens_works": L["works"], "named": len(labelled), "hover": hov["id"]}


# ================================================================ 32 The slide
def board32():
    S = D["slide"]
    CX0, CY0 = W / 2, H / 2 + 6
    RINGS = {"core": (150, 82), "toread": (372, 200), "fringe": (598, 330)}
    P = Placer(W, H)
    caps = {"core": f"CORE · {len(S['core'])} · PULLED BY {S['core_pull'][1]} TO {S['core_pull'][0]} HERE",
            "toread": f"TO READ · {len(S['toread'])} · PULLED BY {S['toread_pull'][1]} TO {S['toread_pull'][0]}",
            "fringe": f"FRINGE · {len(S['fringe'])} OF {S['fringe_all']} · MOST OF THEIR NEAREST LIVE ELSEWHERE"}
    capbox = {}
    for k, (rx, ry) in RINGS.items():   # reserve the ring captions first, write them once the counts are known
        t = caps[k]; b = box_at(CX0, CY0 - ry - 4, mw(t, 10.5), 10.5 * 1.3, "t")
        capbox[k] = P.take([b]) or P.take([box_at(CX0, CY0 + ry + 4, mw(t, 10.5), 10.5 * 1.3, "b")])
    pos, labs = {}, []
    for ring in ("core", "toread", "fringe"):
        rx, ry = RINGS[ring]
        for i in S[ring]:
            w = WK[i]
            a0 = math.degrees(math.atan2(w["py"] - H / 2, w["px"] - W / 2)) if ring != "fringe" else w["odir"]
            fr = ring == "fringe"
            dest = D["clusters_in_view"].get(str(w["odest"]), {}).get("name") if fr else None
            size = 13.5 if ring == "core" else 12.5
            weight = 600 if ring == "core" else 500
            ww = tw(w["sn"], size, weight)
            line2 = None
            if fr:
                line2 = "→ " + fringe_dest_name(w["odest"])
                ww = max(ww, tw(line2, 10.5))
            hh = size * 1.2 + (10.5 * 1.2 if fr else 0)
            done = None
            for k in [0] + [s * j for j in range(1, 16) for s in (1, -1)]:   # at most 45 degrees off its true direction
                a = math.radians(a0 + k * 3)
                x, y = CX0 + rx * math.cos(a), CY0 + ry * math.sin(a)
                mk = (x - 6, y - 6, x + 6, y + 6)
                if not P.ok(mk):
                    continue
                inward = fr
                right = math.cos(a) >= 0
                anchor = ("r" if right else "l") if inward else ("l" if right else "r")
                lx = x + (-9 if anchor == "r" else 9)
                b = box_at(lx, y, ww, hh, anchor)
                if P.ok(b):
                    P.boxes.append(mk); P.boxes.append(b)
                    done = (x, y, b, line2, size, weight)
                    break
            if done:
                pos[i] = done
    def ring_svg(dash=False):
        da = ' stroke-dasharray="4 4"' if dash else ""
        return "".join(f'<ellipse cx="{CX0}" cy="{CY0}" rx="{rx}" ry="{ry}" fill="none" stroke="{"#A79C84" if k != "core" else INK}" stroke-width="{1.5 if k == "core" else 1}"'
                       f'{da}></ellipse>' for k, (rx, ry) in RINGS.items())
    chosen = [i for r in ("core", "toread", "fringe") for i in S[r] if i in pos]
    npl = {r: sum(1 for i in S[r] if i in pos) for r in ("core", "toread", "fringe")}
    caps = {"core": f"CORE · {npl['core']} · PULLED BY {S['core_pull'][1]} TO {S['core_pull'][0]} HERE",
            "toread": f"TO READ · {npl['toread']} · PULLED BY {S['toread_pull'][1]} TO {S['toread_pull'][0]}",
            "fringe": f"FRINGE · {npl['fringe']} OF {S['fringe_all']} · MOST OF THEIR NEAREST LIVE ELSEWHERE"}
    caplabs = []
    for k, b in capbox.items():
        b = (b[0], b[1], b[0] + mw(caps[k], 10.5), b[3])
        caplabs.append(f'<div data-lab="1" style="position: absolute; left: {b[0]:.1f}px; top: {b[1]:.1f}px; font-family: {MONO}; font-size: 10.5px; line-height: 1.3; white-space: nowrap; color: #6F6754; background: {GROUND}">{esc(caps[k])}</div>')
    veil = f'<rect x="0" y="0" width="{W}" height="{H}" fill="{GROUND}" fill-opacity="0.86"></rect>'
    # 01: the map, the chosen works ringed lightly
    st1 = svg(side_dots(3.6, 0.8) + "".join(f'<circle cx="{WK[i]["px"]}" cy="{WK[i]["py"]}" r="7" fill="none" stroke="{INK}" stroke-width="1" stroke-opacity="0.55"></circle>' for i in chosen))
    hint = (f'<div data-card="1" style="position: absolute; right: 24px; bottom: 22px; background: #FFFFFF; border: 1.5px solid {INK}; box-shadow: 3px 3px 0 {INK}; '
            f'padding: 6px 12px; font-size: 13.5px">Zoom once more: the slide <span style="font-family: {MONO}; font-size: 11px">{len(chosen)} ringed</span></div>')
    # 02: moving, at 60 percent of the way
    trails, mid = [], []
    for i in chosen:
        w = WK[i]; x, y = pos[i][0], pos[i][1]
        mx_, my_ = w["px"] + (x - w["px"]) * 0.6, w["py"] + (y - w["py"]) * 0.6
        trails.append(f'<line x1="{w["px"]}" y1="{w["py"]}" x2="{x:.1f}" y2="{y:.1f}" stroke="{SIDEC[w["side"]]}" stroke-width="1" stroke-opacity="0.35"></line>')
        mid.append(dot(mx_, my_, 4.6, SIDEC[w["side"]], 1, GROUND, 1.2))
    others = "".join(dot(w["px"], w["py"], 2.6, "#8F8979", 0.35 * edge_op(w["px"], w["py"])) for w in D["works"] if w["id"] not in pos)
    st2 = svg(f'<rect x="0" y="0" width="{W}" height="{H}" fill="{GROUND}" fill-opacity="0.45"></rect>' + ring_svg(True) + others + "".join(trails) + "".join(mid))
    # 03: the slide
    marks = "".join(dot(pos[i][0], pos[i][1], 5 if i in S["core"] else 4.4, SIDEC[WK[i]["side"]], 1, GROUND, 1.2) for i in chosen)
    tx = []
    for i in chosen:
        x, y, b, line2, size, weight = pos[i]
        t = esc(WK[i]["sn"])
        if line2:
            t += f'<div style="font-size: 10.5px; color: #6F6754; font-weight: 400">{esc(line2)}</div>'
        tx.append(lab(b, t, size, SOFT if i not in S["core"] else INK, weight, "text-align: " + ("right" if (b[2] <= x + 0.5) else "left")))
    focus = f'<circle cx="{CX0}" cy="{CY0}" r="3" fill="{INK}"></circle>'
    st3 = svg(veil + ring_svg() + focus + marks) + "".join(caplabs) + "".join(tx)
    left = S["left_out"]
    layers = [layer("map", st1 + hint), layer("move", st2), layer("slide", st3)]
    body = (pills(3) + legend_sides() + frame([IMG_DEEP], layers, note="PAST THE CLOSEST ZOOM · THE SLIDE") +
            cards([("What it is", f"One step past the deepest zoom, the view becomes a slide. The area's works leave their map positions and settle into rings around the focus by a "
                                  f"gravity rule found in the data: core (the works most others here count among their nearest), to read (the next), fringe (works whose nearest live "
                                  f"mostly in other places; each sits in the real direction of those places and says where it leads). {left} works of the view stay off the slide."),
                   ("Good for", "Judging what matters here and in what order: a reading list made by the map, after PaperQuest's read, to read and fringe. "
                                "The fringe doubles as wayfinding: it shows which works lead out, and to where."),
                   ("What it costs", "Positions on the slide are not map positions; the move (state 02) must be animated, or the person loses the thread. "
                                     "The rule is one of several honest ones (pull counts neighbours, not citations), so the rings need a line that says how they were made.")]) +
            choice("the slide as the step past the closest zoom, as a button (“Slide”), or not at all. And: should the fringe name where it leads (as here), or stay a quiet ring?") +
            foot(f"Rule: {esc(S['rule'])}. Core and to read keep the angle of their map position around the view's centre; fringe works take the angle of their "
                 "outside neighbours. Ring sizes are layout only. After PaperQuest (Ponsard, Escalona and Munzner, UBC InfoVis group; research/inspiration.md, 5.6). " + SRC_NOTE))
    js = logic(["At the closest zoom", "Moving to the slide", "The slide"], [["map"], ["move"], ["slide"]])
    write("32-slide.dc.html", page("The slide", "PAST THE CLOSEST ZOOM · CONCEPT C", "The slide: core, to read, fringe",
          "Zoom once more and the place becomes a microscope slide: its works regroup into three rings by how central they are here, and the fringe points to where it leads.",
          body, 1485, js))
    return {"on_slide": len(chosen), "asked": len(S["core"]) + len(S["toread"]) + len(S["fringe"]), "placed": npl}


def fringe_dest_name(k):
    return CNAMES.get(str(k), "elsewhere")


CNAMES = {k: v["name"] for k, v in json.load(open(HERE.parents[1] / "corpus" / "work" / "names-map.json"))["clusters"].items()}


# ================================================================ 33 Street names
def street_labels(P, highlight=None):
    out, anchors = [], {}
    inset = 16
    for nb in D["neighbours"]:
        a = math.radians(nb["ang"]); dx, dy = math.cos(a), math.sin(a)
        tx = ((W / 2 - inset) / abs(dx)) if abs(dx) > 1e-6 else 1e9
        ty = ((H / 2 - inset) / abs(dy)) if abs(dy) > 1e-6 else 1e9
        t = min(tx, ty)
        ax, ay = W / 2 + dx * t, H / 2 + dy * t
        size = round(15 + 5 * math.sqrt(nb["n"] / max(n["n"] for n in D["neighbours"])), 1)
        arrow_first = nb["arrow"] in ("←", "↖", "↙", "↑", "↓")
        name = nb["name"]
        dist = f'{nb["views"]:.1f} views'
        text = (nb["arrow"] + " " + name) if arrow_first else (name + " " + nb["arrow"])
        ww = tw(text, size, 500) + 8 + mw(dist, 10.5)
        hh = size * 1.2
        if tx < ty:   # left or right edge
            anchor = "l" if dx < 0 else "r"
            cands = [box_at(ax, ay + k, ww, hh, anchor) for k in (0, 24, -24, 48, -48, 72, -72)]
        else:
            anchor = "b" if dy < 0 else "t"
            cands = [box_at(min(max(ax + k, ww / 2 + inset), W - ww / 2 - inset), ay + (dy_ if anchor == "b" else -dy_), ww, hh, anchor)
                     for dy_ in (0, 26, 52) for k in (0, 60, -60, 120, -120, 200, -200)]
        b = P.take(cands)
        if not b:
            continue
        hi = highlight == nb["k"]
        col = INK if hi else "#776F5C"
        inner = (f'{esc(text)} <span style="font-family: {MONO}; font-size: 10.5px; font-weight: 400; color: {"#4C4F69" if hi else "#8E8676"}">{esc(dist)}</span>')
        out.append(lab(b, inner, size, col, 600 if hi else 500, (f"background: {SEL}; outline: 1.5px solid {INK}" if hi else "")))
        anchors[nb["k"]] = b
    return "".join(out), anchors


def ground_words(P):
    out = []
    for k, c in list(D["clusters_in_view"].items())[:2]:
        size = 26; ww = tw(c["name"], size, 500)
        b = P.take([box_at(c["px"], c["py"] + d, ww, size * 1.2, "c") for d in (0, 40, -40, 80, -80)] +
                   [box_at(min(max(c["px"], ww / 2 + 10), W - ww / 2 - 10), c["py"] + d, ww, size * 1.2, "c") for d in (0, 50, -50, 100, -100)])
        if b:
            out.append(lab(b, esc(c["name"]), size, "#AFA690", 500))
    mx = max(p["n"] for p in D["phrases"])
    for p in D["phrases"][:12]:
        size = round(12.5 + 6 * math.sqrt(p["n"] / mx), 1); ww = tw(p["p"], size)
        b = P.take([box_at(p["px"], p["py"] + d, ww, size * 1.2, "c") for d in (0, 16, -16, 32, -32)])
        if b:
            out.append(lab(b, esc(p["p"]), size, "#7F7765", 400))
    return "".join(out)


def here_line(P):
    hh = HERE_
    parts = [hh["region"], hh["cluster"], hh["phrase"]]
    t = "  ›  ".join(parts)
    k = "YOU ARE HERE  "
    ww = mw(k, 10.5) + tw(t, 13.5, 500) + 4
    b = P.take([(18, 14, 18 + ww, 14 + 13.5 * 1.25)])
    return lab(b, f'<span style="font-family: {MONO}; font-size: 10.5px; color: #6F6754">{k}</span>{esc(t)}', 13.5, INK, 500,
               f"background: {GROUND}") if b else ""


def board33():
    P = Placer(W, H, margin=8)
    here = here_line(P)
    streets, anchors = street_labels(P)
    P2 = Placer(W, H, margin=8); P2.boxes = list(P.boxes)
    regl = region_labels(P2, y=260)
    gw = ground_words(P2)
    base = svg(side_dots(3.0, 0.7))
    # 02: hover a street name
    target = D["neighbours"][0]
    Ph = Placer(W, H, margin=8)
    hl = here_line(Ph)
    streets_h, anchors_h = street_labels(Ph, highlight=target["k"])
    tb = anchors_h[target["k"]]
    a = math.radians(target["ang"])
    line = svg(f'<line x1="{W / 2}" y1="{H / 2}" x2="{(tb[0] + tb[2]) / 2:.1f}" y2="{tb[1] - 4:.1f}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="6 5"></line>'
               f'<circle cx="{W / 2}" cy="{H / 2}" r="4" fill="{INK}"></circle>')
    cw = 340
    cx = min(max((tb[0] + tb[2]) / 2 - cw / 2 - 120, 20), W - cw - 20); cy = tb[1] - 210
    ph = ", ".join(target["phrases"])
    card = (f'<div data-card="1" style="position: absolute; left: {cx:.0f}px; top: {cy:.0f}px; width: {cw}px; box-sizing: border-box; background: #FFFFFF; '
            f'border: 1.5px solid {INK}; box-shadow: 3px 3px 0 {INK}; padding: 10px 12px; font-size: 13px; line-height: 1.45; display: flex; flex-direction: column; gap: 4px">'
            f'<div style="font-weight: 600; font-size: 15px">{esc(target["name"])}</div>'
            f'<div style="color: #4C4F69"><span style="font-family: {MONO}; font-size: 11px">{target["n"]:,}</span> works · <span style="font-family: {MONO}; font-size: 11px">{target["views"]:.1f}</span> views away, {esc(target["arrow"])}</div>'
            f'<div style="color: #3B372F">Phrases: {esc(ph)}</div>'
            f'<div style="color: #4C4F69; font-size: 12.5px">{esc(target["line"])} <i>(a model\'s summary)</i></div>'
            f'<div style="color: #6C6F85; font-size: 12px">Click to travel there: the map pans until this place fills the view.</div></div>')
    st2 = layer("hov", base + svg(f'<rect width="{W}" height="{H}" fill="{GROUND}" fill-opacity="0.35"></rect>') + regl + gw + line + hl + streets_h + card)
    # 03: zoomed out: where they point
    C = D["meta"]["context"]; r = D["ctx_rect"]
    ctxd = ""   # the context picture carries its own dots (render_v9.py)
    rc = ((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)
    Pc = Placer(W, H, margin=8)
    Pc.boxes.append((r[0] - 2, r[1] - 2, r[2] + 2, r[3] + 2))
    nlabs, nlines = [], []
    for nb in D["neighbours"]:
        x, y = nb["ctx_px"], nb["ctx_py"]
        t = f'{nb["name"]}'; size = 14; ww = tw(t, size, 600) + 6 + mw(f'{nb["n"]:,}', 10.5)
        b = Pc.take([box_at(x, y - 8, ww, size * 1.2, "t"), box_at(x, y + 8, ww, size * 1.2, "b"), box_at(x + 10, y, ww, size * 1.2, "l"), box_at(x - 10, y, ww, size * 1.2, "r")])
        nlines.append(f'<line x1="{rc[0]:.1f}" y1="{rc[1]:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="{INK}" stroke-width="1" stroke-dasharray="4 4" stroke-opacity="0.6"></line>'
                      f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{INK}"></circle>')
        if b:
            nlabs.append(lab(b, f'{esc(t)} <span style="font-family: {MONO}; font-size: 10.5px; font-weight: 400; color: #4C4F69">{nb["n"]:,}</span>', size, INK, 600, f"background: {GROUND}"))
    yl = "YOU ARE HERE"; yb = Pc.take([(r[0], r[1] - 22, r[0] + mw(yl, 10.5), r[1] - 8), (r[0], r[3] + 8, r[0] + mw(yl, 10.5), r[3] + 22)])
    ylab = (f'<div data-lab="1" style="position: absolute; left: {yb[0]:.1f}px; top: {yb[1]:.1f}px; font-family: {MONO}; font-size: 10.5px; line-height: 1.3; white-space: nowrap">{yl}</div>' if yb else "")
    st3 = layer("ctx", svg(ctxd + f'<rect x="{r[0]}" y="{r[1]}" width="{r[2] - r[0]:.1f}" height="{r[3] - r[1]:.1f}" fill="{SEL}" fill-opacity="0.55" stroke="{INK}" stroke-width="1.5"></rect>' + "".join(nlines)) + "".join(nlabs) + ylab)
    layers = [layer("rest", base + regl + gw + here + streets), st2, st3]
    imgs = [("r12-deep.png", IMG_DEEP[1], "{{show.deep}}"), ("r12-context.png", "The same place zoomed out about eight times, with its neighbouring clusters", "{{show.ctx}}")]
    nbs = D["neighbours"]
    body = (pills(3) + legend_sides() + frame(imgs, layers, note="THE CLOSEST ZOOM · STREET NAMES AT THE EDGE") +
            cards([("What it is", f"Wayfinding written on the ground. The places in view are named large and faint under the dots, the phrases where they are, and the "
                                  f"border names the two regions. At the edge, the {len(nbs)} nearest places outside the view are named in their real direction, with how far they are "
                                  f"(in widths of this view), like street names at the edge of a city map. A line at the top says where you are."),
                   ("Good for", "Keeping your bearings at the closest zoom, where everything else is too close to recognise. It answers “where am I” and “which way next” "
                                "without a minimap, and a click on an edge name is a way to travel. It costs nothing when you do not need it."),
                   ("What it costs", "The edge names take the frame's margin, so nothing else can live there. Directions are honest only for the place's centre: a long "
                                     "place may lie in two directions at once. Seven names is the most the edge can hold before it reads as noise.")]) +
            choice("street names at the edge at the closest zoom (always, or only while panning), and the “you are here” line on or off.") +
            foot(f"Neighbours: clusters whose median lies outside the view, nearest first, at least 34 degrees apart: {', '.join(esc(n['name']) for n in nbs)}. "
                 f"Distance: from the view's centre to the cluster's median, in view widths. Ground words: the two clusters that fill the view and the phrases that set this view apart "
                 "(log odds against the rest of the map), at the median of the works that carry them. " + SRC_NOTE))
    js = ("class Component extends DCLogic {\n  renderVals() {\n    const st = (this.state && this.state.s !== undefined) ? this.state.s : 0;\n"
          "    const STATES = ['Street names at the edge', 'Hover a street name', 'Where they point'];\n"
          "    const states = STATES.map((label, i) => ({ label, n: '0' + (i + 1), on: i === st ? 'true' : 'false', bg: i === st ? '#F9E2AF' : '#FFFFFF',\n"
          "      shadow: i === st ? 'none' : '3px 3px 0 #1E1E2E', pick: () => this.setState({ s: i }) }));\n"
          "    const show = { rest: st === 0 ? 'block' : 'none', hov: st === 1 ? 'block' : 'none', ctx: st === 2 ? 'block' : 'none', deep: st === 2 ? 'none' : 'block' };\n"
          "    return { states, show };\n  }\n}\n")
    write("33-street-names.dc.html", page("Street names", "CLOSEST ZOOM · CONCEPT D", "Street names at the edge",
          "Navigation written on the background: the places here named faint in the ground, the neighbouring places named at the edge in their real direction, and a line that says where you are.",
          body, 1464, js))
    return {"neighbours": len(nbs)}


# ================================================================ 34 Reading table
def board34():
    TW_, TH_ = 820, 756
    r = D["tab_rect"]
    groups = [p for p in D["phrases"][:4]]
    rows_per = 3
    hov_row = None
    col = []
    shown = set()
    for gi, g in enumerate(groups):
        mem = sorted((WK[i] for i in g["ids"]), key=lambda w: (-w["pull"], -w["pull_all"], w["id"]))
        rows = mem[:rows_per]
        if gi == 1 and rows:
            hov_row = rows[0]["id"]
        col.append((g, rows, len(mem)))
        shown |= set(g["ids"])
    hov_group = groups[2]
    nong = sum(1 for w in D["works"] if not any(w["id"] in g["ids"] for g in groups))

    def column(state):
        out = [f'<div style="display: flex; justify-content: space-between; align-items: baseline; border-bottom: 1.5px solid {INK}; padding-bottom: 8px">'
               f'<div style="font-size: 16px; font-weight: 600">This area</div>'
               f'<div style="font-size: 12.5px; color: #4C4F69"><span style="font-family: {MONO}; font-size: 11px">{B["works_in_view"]}</span> works · by phrase · most central first</div></div>']
        for g, rows, n in col:
            hg = state == "grp" and g["p"] == hov_group["p"]
            out.append(f'<div style="display: flex; justify-content: space-between; align-items: baseline; padding: 10px 8px 4px; margin: 0 -8px; background: {SEL if hg else "transparent"}">'
                       f'<div style="font-size: 15px; font-weight: 600">{esc(g["p"])}</div><div style="font-family: {MONO}; font-size: 11px; color: #4C4F69">{n}</div></div>')
            for w in rows:
                hr = state == "row" and w["id"] == hov_row
                meta = " · ".join(v for v in (w["lens1"], w["src"] if w["src"] != "HN" else "", w["date"]) if v)
                out.append(f'<div style="display: flex; flex-direction: column; gap: 1px; padding: 5px 8px; margin: 0 -8px; background: {SEL if hr else "transparent"}; '
                           f'{"outline: 1.5px solid " + INK if hr else ""}">'
                           f'<div style="display: flex; gap: 8px; align-items: baseline"><span style="width: 8px; height: 8px; border-radius: 50%; background: {SIDEC[w["side"]]}; flex: none; transform: translateY(-1px)"></span>'
                           f'<span style="font-weight: 600; font-size: 14px; white-space: nowrap">{esc(w["sn"])}</span>'
                           f'<span style="font-size: 12px; color: #6C6F85; margin-left: auto; white-space: nowrap">{esc(meta)}</span></div>'
                           f'<div style="font-size: 12.5px; color: #4C4F69; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding-left: 16px">{esc(w["title"])}</div></div>')
            if n > rows_per:
                out.append(f'<div style="font-size: 12.5px; color: #6C6F85; padding: 2px 0 4px 16px">{n - rows_per} more</div>')
        out.append(f'<div style="font-size: 12.5px; color: #6C6F85; border-top: 1px solid #B9AE95; padding-top: 8px; margin-top: 4px">'
                   f'{len(D["phrases"]) - len(groups)} more phrases below; {nong} works carry none of these four and sit under “Other”.</div>')
        return "".join(out)

    def tmap(state):
        outside = "".join(dot(x, y, 2.3, "#8F8979", 0.55 * edge_op(x, y, TW_, TH_)) for x, y, s in D["tab_dots"])
        lit = None
        if state == "grp":
            lit = set(hov_group["ids"])
        ins = "".join(dot(w["tx"], w["ty"], 3.2 if not (lit and w["id"] in lit) else 4.4, SIDEC[w["side"]],
                          (0.85 if not lit or w["id"] in lit else 0.22) * edge_op(w["tx"], w["ty"], TW_, TH_)) for w in D["works"])
        rect = f'<rect x="{r[0]}" y="{r[1]}" width="{r[2] - r[0]:.1f}" height="{r[3] - r[1]:.1f}" fill="none" stroke="{INK}" stroke-width="1.5"></rect>'
        extra, labs = "", ""
        Pm = Placer(TW_, TH_)
        t = f"THIS AREA · {B['works_in_view']} WORKS"
        tb = Pm.take([(r[0], r[1] - 17, r[0] + mw(t, 10.5), r[1] - 3)])
        labs += (f'<div data-lab="1" style="position: absolute; left: {tb[0]:.1f}px; top: {tb[1]:.1f}px; font-family: {MONO}; font-size: 10.5px; line-height: 1.3; white-space: nowrap">{t}</div>' if tb else "")
        if state == "row":
            w = WK[hov_row]
            extra = (f'<circle cx="{w["tx"]}" cy="{w["ty"]}" r="9" fill="{SEL}" stroke="{INK}" stroke-width="1.5"></circle>' + dot(w["tx"], w["ty"], 4.4, SIDEC[w["side"]]))
            ww = tw(w["sn"], 13.5, 600)
            b = Pm.take([box_at(w["tx"] + 14, w["ty"], ww, 16.2, "l"), box_at(w["tx"] - 14, w["ty"], ww, 16.2, "r"), box_at(w["tx"], w["ty"] - 12, ww, 16.2, "t")])
            labs += lab(b, esc(w["sn"]), 13.5, INK, 600, f"background: {GROUND}") if b else ""
        if state == "grp":
            g = hov_group
            gx = sum(WK[i]["tx"] for i in g["ids"]) / len(g["ids"]); gy = sum(WK[i]["ty"] for i in g["ids"]) / len(g["ids"])
            ww = tw(g["p"], 15, 600)
            b = Pm.take([box_at(gx, gy - 24, ww, 18, "t"), box_at(gx, gy + 24, ww, 18, "b")])
            labs += lab(b, esc(g["p"]), 15, INK, 600, f"background: {SEL}") if b else ""
        return svg(outside + rect + ins + extra, TW_, TH_) + labs

    layers = {s: tmap(s) for s in ("rest", "row", "grp")}
    mapf = frame([("r12-deep-table.png", "The closest zoom with a little more around it, for the map beside the reading column", "block")],
                 [layer(k, v) for k, v in layers.items()], TW_, TH_)
    colh = "".join(f'<div style="display: {{{{show.{k}}}}}; flex-direction: column">{column(k)}</div>' for k in ("rest", "row", "grp"))
    body = (pills(3) + legend_sides() +
            f'<div style="display: flex; gap: 24px; align-items: flex-start">{mapf}'
            f'<div style="flex: 1 1 auto; min-width: 0; background: #FFFFFF; border: 1.5px solid {INK}; box-shadow: 3px 3px 0 {INK}; padding: 14px 18px; display: flex; flex-direction: column">{colh}</div></div>' +
            cards([("What it is", "The closest zoom splits: the map keeps the left, a reading column takes the right (where the panel under the map moves). "
                                  "The column lists this area's works grouped by the phrases that set it apart, the most central first; hover links a row to its dot and a phrase to its dots."),
                   ("Good for", "Reading titles in full, in order, without hunting dots. It is the calmest of the five and the most familiar (a search result beside a map). "
                                "It is also how a person keeps a list while the map stays for orientation."),
                   ("What it costs", "Two places to look. A work can sit under two phrases. Grouping by phrase depends on phrases found by code, and here "
                                     f"{nong} of {B['works_in_view']} works carry none of the top four (they go under Other; grouping by cluster first would fix that). "
                                     "The column is long: it scrolls on its own, the map does not.")]) +
            choice("the reading column as the right panel at the closest zoom (and the default for a clicked place), or only on demand.") +
            foot("Groups: the four phrases that set this view apart most (log odds against the rest of the map); rows: works carrying the phrase, by pull. " + SRC_NOTE))
    js = ("class Component extends DCLogic {\n  renderVals() {\n    const st = (this.state && this.state.s !== undefined) ? this.state.s : 0;\n"
          "    const STATES = ['At rest', 'Hover a row', 'Hover a phrase'];\n"
          "    const states = STATES.map((label, i) => ({ label, n: '0' + (i + 1), on: i === st ? 'true' : 'false', bg: i === st ? '#F9E2AF' : '#FFFFFF',\n"
          "      shadow: i === st ? 'none' : '3px 3px 0 #1E1E2E', pick: () => this.setState({ s: i }) }));\n"
          "    const K = ['rest', 'row', 'grp']; const show = {};\n    K.forEach((k, i) => { show[k] = i === st ? 'flex' : 'none'; });\n"
          "    return { states, show };\n  }\n}\n")
    # map layers are blocks, column parts are flex: one show value works for both (flex on an absolute layer behaves as block)
    write("34-reading-table.dc.html", page("Reading table", "CLOSEST ZOOM · CONCEPT E", "The reading table",
          "The closest zoom splits into the map and a reading column on the right: the area's works grouped by phrase, the most central first, linked to their dots by hover.",
          body, 1456, js))
    return {"groups": [g["p"] for g in groups], "other": nong}


# ================================================================ 29 Close inspection: the opportunities
def board29():
    jobs = [("Read", "Find out what each work is: title, source, date, and a word on what it says. Today: hover one dot at a time."),
            ("Judge", "Decide which works matter here and which to read first: central or odd one out, research or builders, recent or old."),
            ("Look around", "See what is next door and which way to go: the neighbouring places, and the works that lead out to them."),
            ("Keep bearings", "Know where you are and how you got here: region, cluster, phrase; how far in; the way back.")]
    jobh = "".join(f'<div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 16px; display: flex; flex-direction: column; gap: 6px">'
                   f'<div style="font-family: {MONO}; font-size: 11px; color: #4C4F69">JOB {i + 1}</div><div style="font-size: 22px">{esc(t)}</div>'
                   f'<div style="font-size: 14px; line-height: 1.5; color: #3B372F">{esc(b)}</div></div>' for i, (t, b) in enumerate(jobs))
    # today's picture: atlas-v2 at its titles level, in this view: dots in five colours, a few full titles
    FIVE = {"research": "#1E66F5", "talks": "#FE640B", "news": "#40A02B", "yc": "#8839EF", "podcasts": "#179299"}
    dots_ = "".join(dot(w["px"], w["py"], 4.6, FIVE[w["lens"]], round(0.8 * edge_op(w["px"], w["py"]), 2)) for w in D["works"])
    L = D["loupe"]
    P = Placer(W, H)
    def callout(n, x, y):
        P.boxes.append((x - 15, y - 15, x + 15, y + 15))
        return (f'<div data-card="1" style="position: absolute; left: {x - 13:.0f}px; top: {y - 13:.0f}px; width: 26px; height: 26px; border-radius: 50%; background: {INK}; color: #FFFFFF; '
                f'font-family: {MONO}; font-size: 12px; display: flex; align-items: center; justify-content: center">{n}</div>')
    bx = border_x(330)
    co = (callout(1, L["x"], L["y"] - 104) + callout(3, bx + 22, 330) + callout(4, W - 40, H / 2))
    ring = svg(f'<circle cx="{L["x"]}" cy="{L["y"]}" r="{L["r"] / L["mag"]:.0f}" fill="none" stroke="{INK}" stroke-width="1.5" stroke-dasharray="4 4"></circle>'
               f'<line x1="{W - 70}" y1="{H / 2}" x2="{W - 12}" y2="{H / 2}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="4 4"></line>')
    tl, longest = [], None
    for w in sorted(D["works"], key=lambda w: (-w["pull"], w["id"]))[:14]:
        size = 12.5; ww = tw(w["title"], size, 400); b = P.take([box_at(w["px"] + 7, w["py"], ww, size * 1.2, "l"), box_at(w["px"] - 7, w["py"], ww, size * 1.2, "r")])
        if b:
            tl.append(lab(b, esc(w["title"]), size, "#3B372F", 400, "font-style: italic"))
            if longest is None or (b[2] - b[0]) > (longest[2] - longest[0]):
                longest = b
        if len(tl) == 5:
            break
    for dx_, dy_ in ((18, 0), (18, -24), (18, 24), (-30, -24), (-30, 24)):
        x, y = longest[2] + dx_, (longest[1] + longest[3]) / 2 + dy_
        if P.ok((x - 15, y - 15, x + 15, y + 15)):
            co += callout(2, x, y)
            break
    today = frame([IMG_DEEP], [f'<div style="position: absolute; left: 0; top: 0; width: 100%; height: 100%">{svg(dots_)}{ring}{"".join(tl)}{co}</div>'],
                  note="TODAY, REDRAWN: ATLAS-V2'S TITLES LEVEL IN THIS VIEW (FIVE SOURCE COLOURS, DOT RADIUS 4.6)")
    nb = D["neighbours"][0]
    brk = [("1 Dots pile up", f"{B['within_8px']} of {B['works_in_view']} works in this view sit within 8 px of another, so their dots touch. The densest knot holds {L['works']} works in a circle 190 px wide."),
           ("2 Titles are too long", f"Titles run to {B['title_median_chars']} characters at the median and {B['title_max_chars']} at most; {B['titles_over_60']} are over 60. "
                                    f"Laid end to end at 13 px they would run {B['titles_end_to_end_screens']} screens wide. So the map can show only a few, chosen by chance."),
           ("3 Nothing says where you are", f"The view sits on the border of two regions ({esc(HERE_['region'])}, {HERE_['region_n']} works; {esc(HERE_['border_with'])}, {HERE_['border_n']}), "
                                            "but at this zoom neither name is on screen, and the crumb sits above the frame, away from the eye."),
           ("4 No way to the next place", f"The nearest place outside, {esc(nb['name'])}, is {nb['views']:.1f} view widths away to the {esc(nb['arrow'])}. Nothing on screen says so; you pan blind.")]
    opp = [("Short names", "A work's own name (a system or company name, or its rarest shared phrase), never the full title. "
                           f"Median {B['short_name_median_chars']} characters against {B['title_median_chars']}.", "30 31 32 34"),
           ("Words as the marks", "At the last zoom a work is written, not dotted: State of Neuroscience's grammar one level down.", "30"),
           ("Room only where packed", "Spread the dots only where they overlap and only under the hand: a loupe.", "31"),
           ("An order for reading", "How many works here count a work among their nearest gives core, to read and fringe.", "32"),
           ("Street names", "The neighbouring places named at the edge, in their real direction, with how far.", "33"),
           ("You are here", "One line: region › cluster › phrase, and the border you stand on.", "33"),
           ("Hover reads, click pins", "The old Cluster Atlas tooltip: title, source, venue, date, cluster line, “click to pin”.", "30 31"),
           ("A column beside the map", "The same works as a list on the right, grouped by phrase, linked to the map by hover.", "34"),
           ("Two sides, on small marks", "Research blue, builders rust, on a dot or a word only. No fields, no five hues.", "all")]
    opph = "".join(f'<div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 12px 14px; display: flex; flex-direction: column; gap: 4px">'
                   f'<div style="display: flex; justify-content: space-between; align-items: baseline; gap: 8px"><div style="font-size: 16px; font-weight: 600">{esc(t)}</div>'
                   f'<div style="font-family: {MONO}; font-size: 10.5px; color: #4C4F69; white-space: nowrap">BOARD {esc(bd)}</div></div>'
                   f'<div style="font-size: 13.5px; line-height: 1.45; color: #3B372F">{b}</div></div>' for t, b, bd in opp)
    body = (f'<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px">{jobh}</div>' + today +
            f'<div style="font-size: 22px; margin-top: 8px">What breaks today</div>' + cards(brk, 4) +
            f'<div style="font-size: 22px; margin-top: 8px">Design opportunities</div>'
            f'<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px">{opph}</div>' +
            foot("The view: map x 0.25 to 0.35 of the full-text map, around “human-agent collaboration”; every concept board uses it. " + SRC_NOTE))
    write("29-close-inspection.dc.html", page("Close inspection", "CLOSEST ZOOM · THE JOB BEFORE THE CONCEPTS", "Close inspection: the opportunities",
          f"What a person does at the closest zoom, what breaks there today, and the openings that follow. One real place for every board: {B['works_in_view']} works around “human-agent collaboration”, on the border of two regions.",
          body, 1933))


# ================================================================ 35 Together
def board35():
    rungs = [("Overview", "Terms as the marks, sized by works; one soft overlay at most; regions as faint outlines. (State of Neuroscience.)", "Peter's brief"),
             ("Regions and clusters", "Cluster names replace region names as you zoom; still words, still no boxes.", "as in atlas-v2"),
             ("Phrases", "Each place's distinctive phrases; works appear as small two-side dots.", "as in atlas-v2"),
             ("Closest", "Every work a word (30). Street names at the edge and the you-are-here line (33). Hover reads, click pins.", "30 + 33"),
             ("Past the closest", "The slide: core, to read, fringe, and where the fringe leads (32).", "32")]
    rh = "".join(f'<div style="flex: 1 1 0; min-width: 0; border: 1.5px solid {INK}; background: {"#FFFFFF" if i < 3 else SEL}; padding: 14px 16px; display: flex; flex-direction: column; gap: 6px">'
                 f'<div style="font-family: {MONO}; font-size: 11px; color: #4C4F69">ZOOM {i + 1} · {esc(bd)}</div><div style="font-size: 20px">{esc(t)}</div>'
                 f'<div style="font-size: 14px; line-height: 1.5; color: #3B372F">{esc(b)}</div></div>' for i, (t, b, bd) in enumerate(rungs))
    arrows = f'<div style="display: flex; gap: 14px; align-items: stretch">{rh}</div>'
    tools = cards([("Any zoom: the loupe (31)", "Hold L, or press and hold on touch: the magnifier over a knot. A tool, not a level, so it never surprises."),
                   ("Any zoom: the reading column (34)", "The right panel, where the content under the map moves. At the closest zoom it lists the works in view; "
                                                        "a click on a place fills it with that place."),
                   ("Left: a short jig", "Colour (two sides, or ink), time window, and nothing else by default. The rest of today's jig moves behind “more”.")])
    qs = ["Words as the marks at the closest zoom (30), or dots with names on hover only?",
          "The slide past the closest zoom (32): a zoom step, a button, or not at all?",
          "The loupe (31): held key, always on, or not at all?",
          "Street names (33): always at the closest zoom, or only while panning?",
          "The reading column (34) as the right panel: by default at the closest zoom, or on demand?"]
    qh = "".join(f'<li style="margin: 0 0 6px">{esc(q)}</li>' for q in qs)
    body = (arrows + tools +
            f'<div style="display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px">'
            f'<div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 18px"><div style="font-size: 18px; font-weight: 600; margin-bottom: 6px">Your choices</div>'
            f'<ol style="margin: 0; padding-left: 20px; font-size: 14.5px; line-height: 1.5">{qh}</ol></div>'
            f'<div style="border: 1.5px solid {INK}; background: #FFFFFF; padding: 14px 18px; font-size: 14.5px; line-height: 1.5"><div style="font-size: 18px; font-weight: 600; margin-bottom: 6px">My pick, and what would change it</div>'
            "Every work a word plus street names as the closest zoom, hover to read, the slide as one more zoom step, the loupe on a held key, the column on the right. "
            "They answer the four jobs without new chrome: read (words, hover), judge (size, the slide), look around (street names, fringe), keep bearings (you are here). "
            "I would revise it if, in a build, the words at the closest zoom read as clutter at 1280 px (then dots with hover, and the column carries reading), "
            "or if the slide's move loses people (then the slide becomes a button).</div></div>" +
            foot("The five concept boards (30 to 34) all draw the same place: 187 works around “human-agent collaboration”. Numbers on them are computed by render_v9.py; this board holds no numbers."))
    write("35-together.dc.html", page("How they fit", "CLOSEST ZOOM · PUTTING THEM TOGETHER", "How the five fit together",
          "The concepts are not rivals: each serves one job at one zoom. A ladder from the overview to past the closest zoom, two tools that work at any zoom, and the choices left to you.",
          body, 770))


if __name__ == "__main__":
    r = {}
    board29()
    r[30] = board30(); r[31] = board31(); r[32] = board32(); r[33] = board33(); r[34] = board34()
    board35()
    print(json.dumps(r, indent=1))
