"""Boards 36 to 41 of the round-2 canvas (4 Dec 2026): one focus, not four.

Peter on atlas-v3 (4 Dec): "It's confusing to have the boxes staying and like clicking into regions and places. It feels
like there are competing things and should be just one." These boards inventory what competes today (36), walk one
story through four directions (37 to 40) and end with a recommended model and the open choices (41).

Every number comes from data_v10.json (render_v10.py, from atlas-v3/data.json). The map pictures are the live atlas-v3
canvas, read with toDataURL at 1280 x 800, device scale 2, panel open, jig closed, no box, nothing found (capture_v10.sh):
r13-base-home (the whole map), r13-base-zoom (the camera on the region), r13-base-zoom6 (the same, window Jun to
Nov 2026). Focus treatments, dots, outlines and tags are drawn over them here, in SVG and HTML, at the page's own
projection (view.json from the capture).

  .venv/bin/python -I design/round-4/make_boards_v10.py
"""
import html, json, pathlib, shutil

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE.parents[1] / "design" / "round-2" / "canvas" / "project"
D = json.load(open(HERE / "data_v10.json"))
CAP = json.load(open(HERE / "capture_v10.json"))
FW = json.load(open(HERE / "fontw_v9.json"))
S = D["stats"]

INK, GROUND, SEL, MAPBG, WHITE = "#1E1E2E", "#E6E1D2", "#F9E2AF", "#EEEAE0", "#FFFFFF"
RES, BLD = "#7C5CC4", "#D25A14"           # atlas-v3's default palette, Iris and ember
SIDEC = [RES, BLD]
MUTED, INK2 = "#6C6F85", "#3B372F"
MONO = "'Spline Sans Mono', monospace"
MW, MH, PW = 908, 680, 436                 # map frame and panel of the stage
esc = lambda s: html.escape(str(s), quote=True)
fmt = lambda n: f"{n:,}"
pct = lambda x: f"{round(100 * x)}%"
RNAME = D["region"]["name"]
PH = D["phrase"]["label"]
MONTHS = D["months"]


def mon(m):
    y, k = m.split("-")
    return "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(k) - 1] + " " + y


WIN6 = mon(D["last6"][0]).split()[0] + " to " + mon(D["last6"][1])        # "Jun to Nov 2026"
WIN6_LONG = mon(D["last6"][0]) + " to " + mon(D["last6"][1])


def tw(s, size, weight=400):
    t = FW[str(weight)]
    return sum(t.get(ch, 60) for ch in s) * size / 100


# ---------------------------------------------------------------- images
IMG = {}


def base_images():
    """copy the three captures into img/ as r13-base-*.png (quantised to keep the canvas light)"""
    src = pathlib.Path(CAP["dir"])
    for k in ("home", "zoom", "zoom6"):
        im = Image.open(src / f"{k}.png").convert("RGB")
        out = PROJ / "img" / f"r13-base-{k}.png"
        im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
        IMG[k] = f"r13-base-{k}.png"
    shot = pathlib.Path(CAP["peter_shot"])
    im = Image.open(shot).convert("RGB")
    w = 2688
    im = im.resize((w, round(im.size[1] * w / im.size[0])), Image.LANCZOS)
    im.save(PROJ / "img" / "r13-peter-today.jpg", quality=88, optimize=True)
    IMG["peter"] = "r13-peter-today.jpg"
    IMG["peter_size"] = im.size


def proj(view, x, y):
    v = CAP["views"][view]
    s = v["s0"] * v["k"]
    return v["ox"] + (x - v["cx"]) * s, v["oy"] + (y - v["cy"]) * s


def ring_path(view, rings):
    out = []
    for r in rings:
        pts = [proj(view, r[k] / 1e4, r[k + 1] / 1e4) for k in range(0, len(r), 2)]
        out.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z")
    return "".join(out)


def rect_path(view, B):
    x0, y0 = proj(view, B[0], B[1]); x1, y1 = proj(view, B[2], B[3])
    return f"M{x0:.1f} {y0:.1f}H{x1:.1f}V{y1:.1f}H{x0:.1f}Z", (x0, y0, x1, y1)


FRAME = f"M0 0H{MW}V{MH}H0Z"


def circles(pts, r):
    return "".join(f"M{x - r:.1f} {y:.1f}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0" for x, y in pts)


def dots(view, want, r=2.6, op=0.95, win=False, faded_op=0.16):
    """the works where want(bits) is true, in their side colours; with win, works outside the window faded"""
    groups = {}
    for x, y, side, bits, w6 in D["dots"]:
        if not want(bits):
            continue
        px, py = proj(view, x, y)
        if px < -4 or py < -4 or px > MW + 4 or py > MH + 4:
            continue
        o = op if (not win or w6) else faded_op
        groups.setdefault((side, o), []).append((px, py))
    return "".join(f'<path d="{circles(p, r)}" fill="{SIDEC[s]}" fill-opacity="{o}"></path>' for (s, o), p in sorted(groups.items(), key=lambda kv: -kv[0][1]))


def count_in_view(view, want):
    n = 0
    for x, y, side, bits, w6 in D["dots"]:
        px, py = proj(view, x, y)
        if want(bits) and 0 <= px <= MW and 0 <= py <= MH:
            n += 1
    return n


REGION_P = lambda view: ring_path(view, D["region"]["rings"])
BOX_P = lambda view: rect_path(view, D["box"])
IS_R = lambda b: b & 1
IS_P = lambda b: b & 2
IS_B = lambda b: b & 4


def wash(hole=None, op=0.8, uid=""):
    d = FRAME + (hole or "")
    return f'<path d="{d}" fill="{MAPBG}" fill-opacity="{op}" fill-rule="evenodd"></path>'


def inner_wash(hole, op=0.5):
    return f'<path d="{hole}" fill="{MAPBG}" fill-opacity="{op}"></path>'


def outline(d, w=1.6, dash=None, op=0.9):
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w}" stroke-opacity="{op}" stroke-linejoin="round"{da}></path>'


def svg(inner, extra_defs=""):
    return (f'<svg width="{MW}" height="{MH}" viewBox="0 0 {MW} {MH}" style="position: absolute; left: 0; top: 0" aria-hidden="true">'
            f'{extra_defs}{inner}</svg>')


def tag(x, y, text, sub=None, anchor="l", kind="plain"):
    """the focus's one name tag on the map: white, ink rule, a count in mono"""
    size = 12.5
    w = tw(text, size, 600) + (tw(sub, 11.5) + 10 if sub else 0) + 18
    h = 24
    x0 = x if anchor == "l" else x - w if anchor == "r" else x - w / 2
    x0 = max(8, min(MW - w - 8, x0)); y0 = max(8, min(MH - h - 8, y))
    bg = SEL if kind == "sel" else WHITE
    s = f' <span style="font-family: {MONO}; font-size: 11px; font-weight: 400; color: {INK2}">{esc(sub)}</span>' if sub else ""
    return (f'<div data-lab="1" style="position: absolute; left: {x0:.0f}px; top: {y0:.0f}px; height: {h}px; box-sizing: border-box; padding: 0 8px; '
            f'display: flex; align-items: center; gap: 6px; white-space: nowrap; background: {bg}; border: 1.5px solid {INK}; '
            f'font-size: {size}px; font-weight: 600; color: {INK}">{esc(text)}{s}</div>')


def ink_word(view, text, x, y, size):
    px, py = proj(view, x, y)
    w = tw(text, size, 600)
    return (f'<div data-lab="1" style="position: absolute; left: {px - w / 2:.1f}px; top: {py - size * 0.6:.1f}px; font-size: {size}px; line-height: 1.2; '
            f'font-weight: 600; white-space: nowrap; color: {INK}; text-shadow: 0 0 3px {MAPBG}, 0 0 3px {MAPBG}, 0 0 3px {MAPBG}; '
            f'border-bottom: 2px solid {INK}">{esc(text)}</div>')


DES_AT = (0.5836, 0.7278)       # the "designers" word's place on the map: atlas-v3 data.json terms, its largest occurrence


def badge(x, y, text):
    return (f'<div data-lab="1" style="position: absolute; left: {x:.0f}px; top: {y:.0f}px; width: 22px; height: 22px; border-radius: 11px; '
            f'background: {INK}; color: {WHITE}; font-family: {MONO}; font-size: 11px; display: flex; align-items: center; justify-content: center">{esc(text)}</div>')


# ---------------------------------------------------------------- the stage: bar, map, panel, time strip
def chip(text, kind="where", x=True, on=False):
    bg = {"where": WHITE, "what": WHITE, "lens": "#F6F3EA", "a": "#E9E2F7", "b": "#FBE3D3"}.get(kind, WHITE)
    if on:
        bg = SEL
    k = {"where": "IN", "what": "SAYS", "lens": "", "a": "A", "b": "B"}.get(kind, "")
    kk = f'<span style="font-family: {MONO}; font-size: 10px; color: {MUTED}">{k}</span>' if k else ""
    xx = f'<span style="font-family: {MONO}; font-size: 11px; color: {MUTED}">×</span>' if x else ""
    return (f'<span style="display: inline-flex; align-items: center; gap: 6px; height: 26px; padding: 0 9px; border: 1.5px solid {INK}; '
            f'border-radius: 13px; background: {bg}; font-size: 12.5px; white-space: nowrap; max-width: 260px; overflow: hidden">{kk}'
            f'<span style="overflow: hidden; text-overflow: ellipsis">{esc(text)}</span>{xx}</span>')


def bar(find, lenses):
    """the top bar: the name, the find bar (text or chips), the lenses"""
    if isinstance(find, str):
        inner = f'<span style="color: {MUTED}; font-size: 13.5px">{esc(find)}</span>'
    else:
        inner = "".join(find)
    return (f'<div style="height: 48px; box-sizing: border-box; display: flex; align-items: center; gap: 16px; padding: 0 14px; '
            f'border-bottom: 1.5px solid {INK}; background: {MAPBG}">'
            f'<div style="font-size: 15px; white-space: nowrap; width: 190px">What the field is saying</div>'
            f'<div style="flex: 1; min-width: 0; height: 34px; box-sizing: border-box; border: 1.5px solid {INK}; background: {WHITE}; display: flex; '
            f'align-items: center; gap: 6px; padding: 0 8px; overflow: hidden"><span style="font-family: {MONO}; font-size: 10.5px; color: {MUTED}">⌘K</span>{inner}</div>'
            f'<div style="display: flex; gap: 6px; align-items: center">{"".join(lenses)}</div></div>')


def time_strip(months, label, win=None, ref=None):
    """the time strip: the focus's works per month (bars), the window as a band"""
    w, h = 520, 26
    mx = max(max(months), 1)
    bw = w / len(months)
    out = []
    if win:
        a, b = win
        out.append(f'<rect x="{a * bw:.1f}" y="0" width="{(b - a + 1) * bw:.1f}" height="{h}" fill="{SEL}"></rect>')
    for k, n in enumerate(months):
        bh = h * n / mx
        out.append(f'<rect x="{k * bw + 1:.1f}" y="{h - bh:.1f}" width="{bw - 2:.1f}" height="{bh:.1f}" fill="{INK}" fill-opacity="{0.75 if (not win or win[0] <= k <= win[1]) else 0.25}"></rect>')
    ticks = "".join(f'<span style="position: absolute; left: {k * bw:.0f}px; font-family: {MONO}; font-size: 9.5px; color: {MUTED}">{t}</span>'
                    for k, t in ((0, "2025"), (6, "Jul"), (12, "2026"), (18, "Jul")))
    return (f'<div data-card="1" style="position: absolute; left: {(MW - w - 28) / 2:.0f}px; bottom: 10px; width: {w + 28}px; box-sizing: border-box; padding: 6px 14px 4px; '
            f'background: {WHITE}; border: 1.5px solid {INK}; box-shadow: 3px 3px 0 {INK}">'
            f'<div style="display: flex; justify-content: space-between; font-size: 11.5px; margin-bottom: 3px"><span>{label}</span>'
            f'<span style="font-family: {MONO}; font-size: 10px; color: {MUTED}">works per month in the focus</span></div>'
            f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" aria-hidden="true" style="display: block">{"".join(out)}</svg>'
            f'<div style="position: relative; height: 13px">{ticks}</div></div>')


def sides_bar(st, label="Research against industry"):
    r = st["rshare"]; m = st["map_rshare"]
    W_ = PW - 40
    return (f'<div style="display: flex; flex-direction: column; gap: 4px">'
            f'<div style="display: flex; justify-content: space-between; font-size: 12px"><span style="color: {RES}; font-weight: 600">Research {pct(r)} '
            f'<span style="font-family: {MONO}; font-weight: 400; font-size: 11px">{fmt(st["research"])}</span></span>'
            f'<span style="color: {BLD}; font-weight: 600">Industry {pct(1 - r)} <span style="font-family: {MONO}; font-weight: 400; font-size: 11px">{fmt(st["industry"])}</span></span></div>'
            f'<div style="position: relative; height: 10px; display: flex"><div style="width: {W_ * r:.1f}px; background: {RES}"></div>'
            f'<div style="flex: 1; background: {BLD}"></div><div style="position: absolute; left: {W_ * m - 1:.1f}px; top: -4px; width: 2px; height: 18px; background: {INK}"></div></div>'
            f'<div style="font-family: {MONO}; font-size: 10px; color: {MUTED}">The tick: the whole map in the same window, research {pct(m)}</div></div>')


def lean_sentence(st):
    r, m = st["rshare"], st["map_rshare"]
    if abs(r - m) < 0.05:
        return f"The two sides are about as common here as on the whole map (research {pct(r)} against {pct(m)})."
    side = "Research" if r > m else "Industry"
    a, b = (r, m) if r > m else (1 - r, 1 - m)
    return f"{side} leans here: {pct(a)} of these works, against {pct(b)} on the whole map."


def phrase_chips(st, k=6):
    if not st["phrases"]:
        return f'<div style="font-size: 12.5px; color: {MUTED}">Pick a focus to see the phrases that set it apart.</div>'
    return ('<div style="display: flex; flex-wrap: wrap; gap: 5px">' + "".join(
        f'<span style="border: 1px solid {INK}; padding: 2px 7px; font-size: 12px; background: {WHITE}">{esc(p["label"])} '
        f'<span style="font-family: {MONO}; font-size: 10.5px; color: {MUTED}">{p["n"]}</span></span>' for p in st["phrases"][:k]) + "</div>")


def work_rows(st, k=3):
    out = []
    for w in st["works"][:k]:
        t = w["title"] if len(w["title"]) <= 64 else w["title"][:62].rstrip() + "…"
        out.append(f'<div style="display: flex; gap: 8px; align-items: baseline"><span style="flex: none; width: 8px; height: 8px; border-radius: 4px; '
                   f'background: {SIDEC[w["side"]]}; transform: translateY(-1px)"></span><div style="min-width: 0"><div style="font-size: 12.5px; line-height: 1.35">{esc(t)}</div>'
                   f'<div style="font-family: {MONO}; font-size: 10px; color: {MUTED}">{esc(w["kind"])} · {esc(w["src"])} · {esc(w["date"])}</div></div></div>')
    return '<div style="display: flex; flex-direction: column; gap: 7px">' + "".join(out) + "</div>"


def h3(t):
    return f'<div style="font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.06em; color: {MUTED}; margin-top: 4px">{esc(t)}</div>'


def panel(trail, kicker, title, count, st, finding, actions=None, works=True, phrases=True, extra=""):
    tr = ""
    if trail:
        crumbs = f' <span style="color: {MUTED}">›</span> '.join(esc(t) for t in trail)
        tr = (f'<div style="display: flex; gap: 8px; align-items: center; font-size: 11.5px; color: {INK2}; white-space: nowrap; overflow: hidden">'
              f'<span style="border: 1.5px solid {INK}; padding: 1px 7px; background: {WHITE}; font-size: 11.5px">‹ Back</span>'
              f'<span style="overflow: hidden; text-overflow: ellipsis">{crumbs}</span></div>')
    act = ""
    if actions:
        act = '<div style="display: flex; flex-wrap: wrap; gap: 6px">' + "".join(
            f'<span style="border: 1.5px solid {INK}; padding: 3px 9px; font-size: 12px; background: {SEL if k == 0 else WHITE}; box-shadow: 2px 2px 0 {INK}">{esc(a)}</span>'
            for k, a in enumerate(actions)) + "</div>"
    body = [tr,
            f'<div style="font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.06em; color: {MUTED}">{esc(kicker)}</div>',
            f'<div style="font-size: 21px; line-height: 1.2">{esc(title)}</div>',
            f'<div style="font-size: 13px; color: {INK2}">{count}</div>',
            sides_bar(st),
            f'<div style="font-size: 13px; line-height: 1.45; border-left: 3px solid {INK}; padding-left: 10px">{finding}</div>',
            act, extra]
    if phrases:
        body += [h3("PHRASES THAT SET IT APART"), phrase_chips(st)]
    if works:
        body += [h3("WORKS, HIGHEST SIGNAL IN THEIR OWN SOURCE"), work_rows(st)]
    return (f'<div style="width: {PW}px; height: {MH}px; box-sizing: border-box; padding: 14px 20px; background: {WHITE}; border-left: 1.5px solid {INK}; '
            f'display: flex; flex-direction: column; gap: 9px; overflow: hidden">' + "".join(b for b in body if b) + "</div>")


def stage(img, overlay_svg, labels, strip, bar_html, panel_html):
    m = (f'<div data-frame="1" style="position: relative; width: {MW}px; height: {MH}px; flex: none; overflow: hidden; background: {MAPBG}">'
         f'<img src="img/{img}" alt="The atlas-v3 map: grey fog, hairline contours, words as marks and one dot per work" '
         f'style="position: absolute; left: 0; top: 0; width: {MW}px; height: {MH}px">{overlay_svg}{labels}{strip}</div>')
    return (f'<div style="width: 1344px; border: 1.5px solid {INK}; box-shadow: 4px 4px 0 {INK}; background: {MAPBG}; box-sizing: border-box">'
            f'{bar_html}<div style="display: flex">{m}{panel_html}</div></div>')


def caption(n, title, text):
    return (f'<div style="display: grid; grid-template-columns: 56px 1fr; gap: 12px; align-items: start; font-size: 14.5px; line-height: 1.5; min-height: 66px">'
            f'<div style="font-family: {MONO}; font-size: 28px; line-height: 1">{n}</div><div><b>{esc(title)}.</b> {text}</div></div>')


# ---------------------------------------------------------------- board scaffolding (as make_boards_v9)
def layer(key, inner, block=False):
    return f'<div style="display: {{{{show.{key}}}}}; flex-direction: column; gap: 14px">{inner}</div>'


def pills(n, label="STATE", lst="states", var="s"):
    return (f'<div role="radiogroup" aria-label="{label.title()}" style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center">'
            f'<span style="font-family: {MONO}; font-size: 11px; margin-right: 4px; width: 64px">{label}</span>'
            f'<sc-for list="{{{{{lst}}}}}" as="{var}" hint-placeholder-count="{n}">'
            f'<button type="button" role="radio" aria-checked="{{{{{var}.on}}}}" onClick="{{{{{var}.pick}}}}" style="min-height: 40px; padding: 0 15px; '
            f'border: 1.5px solid {INK}; border-radius: 20px; background: {{{{{var}.bg}}}}; box-shadow: {{{{{var}.shadow}}}}; font: inherit; font-size: 14.5px; '
            f'color: {INK}; display: flex; gap: 8px; align-items: center"><span style="font-family: {MONO}; font-size: 11px">{{{{{var}.n}}}}</span>{{{{{var}.label}}}}</button>'
            '</sc-for></div>')


def logic_one(labels):
    keys = [f"st{i}" for i in range(len(labels))]
    return ("class Component extends DCLogic {\n  renderVals() {\n"
            "    const st = (this.state && this.state.s !== undefined) ? this.state.s : 0;\n"
            f"    const STATES = {json.dumps(labels)};\n"
            "    const states = STATES.map((label, i) => ({ label, n: '0' + (i + 1), on: i === st ? 'true' : 'false', bg: i === st ? '#F9E2AF' : '#FFFFFF',\n"
            "      shadow: i === st ? 'none' : '3px 3px 0 #1E1E2E', pick: () => this.setState({ s: i }) }));\n"
            "    const show = {};\n"
            f"    {json.dumps(keys)}.forEach((k, i) => {{ show[k] = i === st ? 'flex' : 'none'; }});\n"
            "    return { states, show };\n  }\n}\n")


def logic_two(steps, renders):
    return ("class Component extends DCLogic {\n  renderVals() {\n"
            "    const s = (this.state && this.state.s !== undefined) ? this.state.s : 0;\n"
            "    const r = (this.state && this.state.r !== undefined) ? this.state.r : 0;\n"
            f"    const STEPS = {json.dumps(steps)};\n    const RENDERS = {json.dumps(renders)};\n"
            "    const pill = (label, i, cur, key) => ({ label, n: '0' + (i + 1), on: i === cur ? 'true' : 'false', bg: i === cur ? '#F9E2AF' : '#FFFFFF',\n"
            "      shadow: i === cur ? 'none' : '3px 3px 0 #1E1E2E', pick: () => this.setState({ [key]: i }) });\n"
            "    const states = STEPS.map((l, i) => pill(l, i, s, 's'));\n"
            "    const renders = RENDERS.map((l, i) => pill(l, i, r, 'r'));\n"
            "    const show = {};\n"
            "    STEPS.forEach((a, i) => RENDERS.forEach((b, j) => { show['s' + i + 'r' + j] = (i === s && j === r) ? 'flex' : 'none'; }));\n"
            "    RENDERS.forEach((b, j) => { show['note' + j] = j === r ? 'block' : 'none'; });\n"
            "    return { states, renders, show };\n  }\n}\n")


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
    <p style="margin: 0; max-width: 600px; font-size: 15px; line-height: 1.5; color: {INK2}">{lede}</p>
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


def cards(items, cols=3):
    out = "".join(f'<div style="border: 1.5px solid {INK}; background: {WHITE}; padding: 14px 16px; font-size: 14px; line-height: 1.5">'
                  f'<div style="font-size: 16px; font-weight: 600; margin-bottom: 4px">{esc(t)}</div>{b}</div>' for t, b in items)
    return f'<div style="display: grid; grid-template-columns: repeat({cols}, minmax(0, 1fr)); gap: 16px">{out}</div>'


def choice(text):
    return (f'<div style="border: 1.5px solid {INK}; background: {SEL}; padding: 12px 16px; font-size: 15px; line-height: 1.5">'
            f'<b>Your choice:</b> {text}</div>')


def foot(text):
    return f'<p style="margin: 0; font-size: 12.5px; line-height: 1.5; color: #5A5446">{text}</p>'


SRC = ("Counts are works (a venue paper and its arXiv preprint once), computed by design/round-4/render_v10.py from atlas-v3/data.json; "
       "the map is the live atlas-v3 canvas (1280 x 800, panel open) with the focus drawn over it by design/round-4/make_boards_v10.py. "
       "Region names and phrase merges are a model's; phrases are found by code. The box is the 0.10 square that holds the most "
       "“designers” works of the region.")


def write(name, text):
    (PROJ / name).write_text(text)
    print("wrote", name, len(text))


# ---------------------------------------------------------------- numbers used in words
R_N, P_N, RP_N = S["region"]["n"], S["phrase"]["n"], S["both"]["n"]
B_N, BP_N, BR_N = S["box"]["n"], S["box_phrase"]["n"], S["box_region"]["n"]
MAP_N = S["map"]["n"]
OUT_N = S["phrase_out_region"]["n"]
OTHER = [(k, v) for k, v in D["phrase_by_region"].items() if k != RNAME]
SHORT = {"Design, creativity and generative images": "Design, creativity…", "XR, sensing, accessibility, music and video": "XR, sensing…",
         "Robots, vehicles and fabrication": "Robots, vehicles…", "AI at work, money and business": "AI at work…",
         "Learning, teaching and children": "Learning, teaching…"}
RSHORT = SHORT[RNAME]
P6, R6, RP6 = S["phrase_w6"]["n"], S["region_w6"]["n"], S["both_w6"]["n"]
# the map's monthly works for state 1
MAPM = S["map"]["months"]


def where_else(k=3):
    return ", ".join(f"{SHORT.get(n, n)} {v}" for n, v in OTHER[:k])


def region_tag(view):
    pth = REGION_P(view)
    # top left of the region's outline in view
    xs = [proj(view, r[k] / 1e4, r[k + 1] / 1e4) for r in D["region"]["rings"] for k in range(0, len(r), 2)]
    inside = [(x, y) for x, y in xs if 0 <= x <= MW and 0 <= y <= MH]
    top = min(inside, key=lambda p: p[1]) if inside else (20, 20)
    return pth, top


LENS0 = [chip("All time", "lens", x=False), chip("Both sides", "lens", x=False)]
LENS6 = [chip(WIN6_LONG, "lens", on=True), chip("Both sides", "lens", x=False)]


# ---------------------------------------------------------------- state pictures shared by the boards
def pic_map():
    """the whole map, nothing chosen"""
    return "home", svg(""), ""


def pic_region(view="zoom", label=True):
    pth, top = region_tag(view)
    ov = svg(wash(pth, 0.78) + dots(view, IS_R, r=2.4, op=0.9) + outline(pth))
    lab = tag(top[0] - 40, top[1] - 32, RNAME, f"{fmt(R_N)} works") if label else ""
    return view, ov, lab


def pic_phrase_all(view="zoom", win=False):
    """a phrase alone: no shape; everything washes, its works stay"""
    ov = svg(wash(None, 0.8) + dots(view, IS_P, r=2.8, op=0.95, win=win))
    n_in = count_in_view(view, IS_P)
    if win:
        sub = f"{fmt(P6)} works in {WIN6}"
    else:
        sub = f"{fmt(P_N)} works, {fmt(n_in)} in view"
    lab = ink_word(view, PH, *DES_AT, 17) + tag(16, 16, PH, sub)
    return ("zoom6" if win else view), ov, lab


def pic_phrase_in_region(view="zoom", win=False, a_b=False):
    """where AND what: the region's shape; inside it, the phrase's works full, the rest quiet"""
    pth, top = region_tag(view)
    ov = svg(wash(pth, 0.8) + inner_wash(pth, 0.55) + dots(view, lambda b: IS_R(b) and IS_P(b), r=2.8, op=0.95, win=win) + outline(pth))
    n = RP6 if win else RP_N
    lab = ink_word(view, PH, *DES_AT, 17) + tag(top[0] - 40, top[1] - 32, f"{PH} in {RSHORT}", f"{fmt(n)} works" + (f" in {WIN6}" if win else ""))
    return ("zoom6" if win else view), ov, lab


def pic_box(view="zoom", what=False, where_region=False):
    bp, (x0, y0, x1, y1) = BOX_P(view)
    if what:
        want = (lambda b: IS_B(b) and IS_P(b) and IS_R(b)) if where_region else (lambda b: IS_B(b) and IS_P(b))
        ov = svg(wash(bp, 0.8) + inner_wash(bp, 0.55) + dots(view, want, r=2.8, op=0.95) + outline(bp))
        lab = ink_word(view, PH, *DES_AT, 17) + tag(x0, y0 - 32, f"{PH} in this box", f"{fmt(BP_N)} works")
    else:
        ov = svg(wash(bp, 0.78) + dots(view, IS_B, r=2.4, op=0.9) + outline(bp))
        lab = tag(x0, y0 - 32, "This box", f"{fmt(B_N)} works")
    return view, ov, lab


def strip_for(st_key, label, win=False):
    m = S[st_key]["months"]
    return time_strip(m, label, (len(MONTHS) - 6, len(MONTHS) - 1) if win else None)


ALLTIME = f"Window: all, {mon(MONTHS[0])} to {mon(MONTHS[-1])}"
SIXMO = f"Window: {WIN6_LONG} (6 months)"


def mk_stage(pic, strip, bar_html, panel_html):
    view, ov, lab = pic
    return stage(IMG[view], ov, lab, strip, bar_html, panel_html)


def map_panel(trail=None):
    st = S["map"]
    return panel(trail, "NOTHING CHOSEN YET", "The whole map", f"{fmt(MAP_N)} works, {mon(MONTHS[0])} to {mon(MONTHS[-1])}", st,
                 "Click a place, find a phrase or draw a box. The panel then shows that one focus, in this same layout.", phrases=False)


def region_panel(trail, kicker="REGION · CLICKED ON THE MAP", actions=None, title=None):
    st = S["region"]
    return panel(trail, kicker, title or RNAME, f"{fmt(R_N)} works · {R_N / MAP_N * 100:.1f}% of the map", st, lean_sentence(st), actions)


# ================================================================ 36 What competes today
def board36():
    iw, ih = 1344, round(1344 * IMG["peter_size"][1] / IMG["peter_size"][0])
    f = 1344 / 2361     # the screenshot as Peter sent it was read at 2361 px wide
    marks = [  # (n, x, y) in the 2361-wide reading of the screenshot
        ("1", 1150, 548), ("2", 1716, 556), ("3", 1350, 972), ("4", 2155, 100), ("5", 1214, 912), ("6", 2040, 236), ("7", 742, 1468), ("8", 1330, 760)]
    lab = "".join(badge(x * f - 11, y * f - 11, n) for n, x, y in marks)
    shot = (f'<div data-frame="1" style="position: relative; width: {iw}px; height: {ih}px; flex: none; border: 1.5px solid {INK}; box-sizing: content-box">'
            f'<img src="img/{IMG["peter"]}" alt="Peter\'s screenshot of atlas-v3, 4 Dec 2026: a region outline, the starting box, a found phrase in pink, '
            f'a pinned dot, the lean tint and a time window, all at once" style="position: absolute; left: 0; top: 0; width: {iw}px; height: {ih}px">{lab}</div>')
    legend = [
        ("1", "Place", f"Society, social media, law and governance: an ink outline. It was opened earlier by a click; the Place tab holds it."),
        ("2", "Box", "“54 works”: the starting box. It is there on load and stays under every other choice; only “Clear box” removes it."),
        ("3", "Found", f"“designers”, {fmt(P_N)} works: every other dot turns ghost grey, these turn pink. The legend counts it; the Found tab lists it."),
        ("4", "Legend", "Counts the sides and the found set, but not the box or the place."),
        ("5", "Pinned work", "A ring on one dot: its card sits on top of whichever tab is open."),
        ("6", "Tint and window", "Lean tint and “Faded: outside Jul 2026 to Sep 2026”: two lenses, said only in the legend."),
        ("7", "Time strip", "The window, the decay or the quarters: changes every count, says so only here."),
        ("8", "Ghost and pink", "The found set recolours the dots, so the two sides (the map's one colour rule) are gone while it is on."),
    ]
    leg = ('<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px">' + "".join(
        f'<div style="display: flex; gap: 10px; align-items: flex-start; font-size: 13.5px; line-height: 1.45"><span style="flex: none; width: 22px; height: 22px; '
        f'border-radius: 11px; background: {INK}; color: {WHITE}; font-family: {MONO}; font-size: 11px; display: flex; align-items: center; justify-content: center">{n}</span>'
        f'<div><b>{esc(t)}.</b> {esc(b)}</div></div>' for n, t, b in legend) + "</div>")
    rows = [
        ("Box", "There on load (the starting box); Shift-drag; the Box button", "Yellow wash, ink square, “N works” above it", "Box tab: finding, clusters, phrases, works", "Stays. A new box replaces it; only Clear box removes it"),
        ("Place", "Click a region name; click open ground at zoom 2.6+ (a cluster); the wayfinding line; a reading mark; ⌘K region or cluster", "Ink outline; the region name boxed in yellow", "Place tab", "Stays until another place. Box and Found do not close it"),
        ("Found", "Click a word; ⌘K phrase, cluster, current or source; the bridge mark; a hand-off from the compass", "All other dots ghost grey, its dots pink and bigger, other words at 35%, its word underlined", "Found tab (count on the tab); a legend line", "Stays until × in the find bar or another find. Closes the compass"),
        ("Compass", "⌘K phrase when the Jev core is loaded; a hop on a ring", "Ring marks of related phrases, a trail", "Compass tab", "Until closed, or until a find replaces it"),
        ("Pinned work", "Click a dot", "Ink ring, filled dot", "A card above any tab", "Until another pick or close"),
        ("Hover", "Pointer", "Ring on a dot, underline on a word or region name", "Tooltip only", "Pointer moves"),
        ("Time", "Time strip: window, decay or quarters; Play", "Dots outside fade to 12%; with decay, older fades", "Every count in every tab", "Until changed"),
        ("Lean tint", "Jig switch", "A colour wash where one side is 2 times the other", "A legend line", "Until switched off"),
        ("Wayfinding", "Zoom 1.8+", "A line naming region › cluster at the centre, works in view", "Its buttons open a place", "Zoom out"),
    ]
    th = ''.join(f'<div style="font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.06em; color: {MUTED}; padding: 6px 8px; border-bottom: 1.5px solid {INK}">{h}</div>'
                 for h in ("WHAT", "MADE BY", "ON THE MAP", "IN THE PANEL", "HOW LONG IT STAYS"))
    tb = "".join("".join(f'<div style="padding: 7px 8px; border-bottom: 1px solid #DCD5C3; font-size: 13px; line-height: 1.4{"; font-weight: 600" if k == 0 else ""}">{esc(c)}</div>'
                         for k, c in enumerate(r)) for r in rows)
    table = (f'<div style="background: {WHITE}; border: 1.5px solid {INK}; display: grid; grid-template-columns: 110px 1.3fr 1.2fr 1fr 1.1fr">{th}{tb}</div>')
    doubles = cards([
        ("Four at once, no owner", "Box, place, found and pin all draw on the map together. The panel shows one of them (the open tab), and nothing on the map says which. With the panel closed, as in the screenshot, nothing says it at all."),
        ("Same gesture, two systems", "A click on a word makes a Found; a click on a region name opens a Place; a click on open ground (zoomed in) opens a cluster as a Place. ⌘K sends a region to Place, a phrase to the Compass (or Found), and a cluster to both Found and Place at once."),
        ("Three ways to say “here”", "The box's yellow wash and square, the place's ink outline and yellow name box, the found set's pink: three treatments for the same idea, a set of works you are looking at. The pink also hides the map's one colour rule, research against industry."),
    ])
    body = (f'{shot}{leg}<div style="font-size: 20px; margin-top: 8px">Every way the page selects, highlights, filters or focuses</div>{table}{doubles}'
            + choice("nothing to pick on this board; it is the brief for 37 to 41. Say if something on the list is missing.")
            + foot("Read from atlas-v3/src/page.html (draw, activate, choose, setLit, setBox, openPlace, pick, renderPanel) on 4 Dec 2026. "
                   f"The found count ({fmt(P_N)}) is computed by render_v10.py and matches the screenshot's legend."))
    return page("What competes today", "ONE FOCUS, NOT FOUR · 36", "What competes today",
                "Peter's screenshot of atlas-v3, with each thing that claims to be “the one you are looking at” marked, and every way the page "
                "selects or filters in one table.", body, 2044)


# ================================================================ the six-step story for one direction
STEPS = ["The whole map", f"Click {RSHORT}", f"Find “{PH}”", "Draw a box", "Back", f"Lens: {WIN6}"]


def story_board(num, slug, title, kicker, lede, states, cards_html, choice_text, height):
    body = pills(len(states))
    for i, (stg, cap) in enumerate(states):
        body += layer(f"st{i}", stg + cap)
    body += cards_html + choice(choice_text) + foot(SRC)
    write(f"{num}-{slug}.dc.html", page(title, kicker, title, lede, body, height, logic_one(STEPS)))


# ---------------------------------------------------------------- 37 A: one focus, replaced, with a trail
def board37():
    t_r = ["Map", RSHORT]; t_p = t_r + [PH]; t_b = t_p + ["box"]
    states = []
    states.append((mk_stage(pic_map(), strip_for("map", ALLTIME), bar("Find a place, a phrase or a work", LENS0), map_panel()),
                   caption("01", "The whole map", "No starting box, no outline, nothing pink. The panel says what it is about: the whole map. Lenses sit apart, on the right of the bar.")))
    states.append((mk_stage(pic_region(), strip_for("region", ALLTIME), bar([chip(RNAME, "where")], LENS0), region_panel(t_r)),
                   caption("02", "A click on the region makes it the focus", f"The camera flies to it; outside it the map dims; one ink outline; one tag with its name and count ({fmt(R_N)}). The bar names the focus.")))
    st = S["phrase"]
    fp = (f"{fmt(RP_N)} of its {fmt(P_N)} works sit in {RSHORT}; the rest spread over {len(OTHER)} other regions ({where_else()}).")
    states.append((mk_stage(pic_phrase_all(), strip_for("phrase", ALLTIME), bar([chip(PH, "what")], LENS0),
                            panel(t_p, "PHRASE · FROM FIND", f"“{PH}”", f"{fmt(P_N)} works on the whole map", st, fp, [f"Only in {RSHORT} ({fmt(RP_N)})", "Show all on the map"])),
                   caption("03", "The phrase replaces the region", f"A new focus replaces the old one; the region goes into the trail. The phrase has no shape, so the map dims everything and keeps its {fmt(P_N)} dots. To combine, you ask: “Only in {RSHORT}” is a button, and the result is a new focus.")))
    st = S["box"]
    states.append((mk_stage(pic_box(), strip_for("box", ALLTIME), bar([chip("This box", "where")], LENS0),
                            panel(t_b, "BOX · DRAWN", "This box", f"{fmt(B_N)} works", st, f"{fmt(BP_N)} of the box's {fmt(B_N)} works say “{PH}”. {lean_sentence(st)}", [f"Only “{PH}” ({fmt(BP_N)})"])),
                   caption("04", "The box replaces the phrase", f"Same rule: the box is the focus now ({fmt(B_N)} works). The phrase is one step back in the trail, and a button offers the overlap ({fmt(BP_N)}).")))
    states.append((mk_stage(pic_phrase_all(), strip_for("phrase", ALLTIME), bar([chip(PH, "what")], LENS0),
                            panel(t_p, "PHRASE · FROM FIND", f"“{PH}”", f"{fmt(P_N)} works on the whole map", S["phrase"], fp, [f"Only in {RSHORT} ({fmt(RP_N)})", "Forward: the box"])),
                   caption("05", "Back returns the phrase, exactly as it was", "Back (or Esc) pops the trail; Forward keeps the box. Nothing lingers: the box is gone from the map.")))
    st = S["phrase_w6"]
    states.append((mk_stage(pic_phrase_all(win=True), strip_for("phrase", SIXMO, True), bar([chip(PH, "what")], LENS6),
                            panel(t_p, f"PHRASE · LENS {WIN6.upper()}", f"“{PH}”", f"{fmt(P6)} works in {WIN6} (of {fmt(P_N)})", st,
                                  f"{fmt(P6)} of the {fmt(P_N)} works appeared in {WIN6_LONG}. {lean_sentence(st)}")),
                   caption("06", "A lens changes the counts, not the focus", f"The time lens is a chip on the right of the bar and the band on the strip. Dots outside it fade; every count says its window ({fmt(P6)} of {fmt(P_N)}).")))
    cards_html = cards([
        ("The rule", "One focus at a time. Anything you make (place, phrase, compass term, box, a pinned work) replaces it. The trail keeps the old ones; Back and Forward walk it."),
        ("Region AND phrase", f"Never by accident: the panel offers the overlap as a button (“Only in {RSHORT}”, {fmt(RP_N)}). The result is a new focus with its own name, so the panel stays about one thing."),
        ("What it costs", f"Combining takes a click. Reading the phrase near the region loses the region's shape on the map. A phrase spread over {len(OTHER) + 1} regions shows dots far outside the view; the panel has to say where."),
    ])
    story_board(37, "one-focus-trail", "One focus, a trail back", "ONE FOCUS, NOT FOUR · 37 · DIRECTION A",
                "The simplest answer: the newest thing you made is the focus, and the trail keeps the rest. Six steps of one story; the next boards walk the same six.",
                states, cards_html, "replace (this board) or combine (38 and 41), when a phrase is found while a place is open.", 1361)


# ---------------------------------------------------------------- 38 B: the bar is the focus, chips AND
def board38():
    states = []
    states.append((mk_stage(pic_map(), strip_for("map", ALLTIME), bar("Type a phrase, a place, “in this box”…", LENS0), map_panel()),
                   caption("01", "The bar is the focus", "Empty bar: the whole map. Everything that changes the focus writes a chip here, and the panel's title is the bar read as a sentence.")))
    states.append((mk_stage(pic_region(), strip_for("region", ALLTIME), bar([chip(RNAME, "where")], LENS0),
                            region_panel(None, "WORKS IN", title=RNAME)),
                   caption("02", "A click on the region writes a chip", f"“in {RNAME}”. The map shows the chip: dim outside, one outline, one tag ({fmt(R_N)} works).")))
    st = S["both"]
    states.append((mk_stage(pic_phrase_in_region(), strip_for("both", ALLTIME), bar([chip(RNAME, "where"), chip(PH, "what")], LENS0),
                            panel(None, "WORKS THAT SAY", f"“{PH}” in {RSHORT}", f"{fmt(RP_N)} works (of {fmt(P_N)} on the whole map)", st,
                                  f"{fmt(OUT_N)} more say “{PH}” outside this region ({where_else()}). Remove the place chip to see all {fmt(P_N)}. {lean_sentence(st)}")),
                   caption("03", "A phrase adds a chip: the two combine", f"Chips AND together: {fmt(RP_N)} works say “{PH}” inside the region. The region keeps its outline; inside it, the phrase's works are full and the rest quiet.")))
    st = S["box_both"]
    states.append((mk_stage(pic_box(what=True, where_region=True), strip_for("box_both", ALLTIME), bar([chip(RSHORT, "where"), chip(PH, "what"), chip("this box", "where")], LENS0),
                            panel(None, "WORKS THAT SAY", f"“{PH}” in {RSHORT}, in this box", f"{fmt(S['box_both']['n'])} works", st,
                                  f"Three chips. The box lies almost wholly inside the region ({fmt(BR_N)} of its {fmt(B_N)} works), so the region chip changes little here. {lean_sentence(st)}")),
                   caption("04", "A box adds a third chip", "Pure AND: region and phrase and box. Powerful, and the reader now holds three conditions in their head; the map draws only the tightest shape, the box.")))
    states.append((mk_stage(pic_phrase_in_region(), strip_for("both", ALLTIME), bar([chip(RNAME, "where"), chip(PH, "what")], LENS0),
                            panel(None, "WORKS THAT SAY", f"“{PH}” in {RSHORT}", f"{fmt(RP_N)} works (of {fmt(P_N)} on the whole map)", S["both"],
                                  f"Back removed the last chip. Any chip's × removes that one, in any order. {lean_sentence(S['both'])}")),
                   caption("05", "Back removes the last chip", "The bar is the history too: Back pops a chip, × drops any one. Nothing stays on the map that is not in the bar.")))
    st = S["both_w6"]
    states.append((mk_stage(pic_phrase_in_region(win=True), strip_for("both", SIXMO, True), bar([chip(RNAME, "where"), chip(PH, "what")], LENS6),
                            panel(None, f"WORKS THAT SAY · {WIN6.upper()}", f"“{PH}” in {RSHORT}", f"{fmt(RP6)} works in {WIN6} (of {fmt(RP_N)})", st,
                                  f"{fmt(RP6)} of the {fmt(RP_N)} appeared in {WIN6_LONG}. {lean_sentence(st)}")),
                   caption("06", "Lenses are chips too, at the right", f"A time chip and a side chip live in the same bar, after the focus chips; they filter everything ({fmt(RP6)} works in {WIN6}).")))
    cards_html = cards([
        ("The rule", "The bar is the one source of truth, like a Google Maps search box. Clicks on the map, ⌘K picks and a drawn box all write chips; chips combine with AND; lenses are chips at the end. The panel reads the bar as a sentence."),
        ("Region AND phrase", f"Automatic: picking “{PH}” with the region open gives {fmt(RP_N)} works, not {fmt(P_N)}. That is what a reader usually means near a place, and it is said in the bar, so it is never a surprise."),
        ("What it costs", "Nothing stops a pile-up: three or four chips are hard to read and easy to forget. Two “where” chips (a region and a box) mean their overlap, which is rarely what a second drag means. Clicking on the map now edits a query."),
    ])
    story_board(38, "the-bar-is-the-focus", "The bar is the focus", "ONE FOCUS, NOT FOUR · 38 · DIRECTION B",
                "Everything that chooses writes a chip into the ⌘K bar; chips combine; the map and the panel show the bar. The same six steps as 37.",
                states, cards_html, "AND for everything (this board), or one chip per kind, a new place replacing the old (41).", 1361)


# ---------------------------------------------------------------- 39 C: compare A against B
def two_col(a_name, a, b_name, b, overlap, note):
    def col(nm, st, c):
        return (f'<div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 6px; border-top: 4px solid {c}; padding-top: 6px">'
                f'<div style="font-size: 14px; font-weight: 600; line-height: 1.25">{esc(nm)}</div>'
                f'<div style="font-family: {MONO}; font-size: 20px">{fmt(st["n"])}</div>'
                f'<div style="font-size: 12px; color: {INK2}">works · research {pct(st["rshare"])}</div>'
                f'<div style="display: flex; height: 6px"><div style="width: {100 * st["rshare"]:.0f}%; background: {RES}"></div><div style="flex: 1; background: {BLD}"></div></div>'
                + "".join(f'<div style="font-size: 12px; border-bottom: 1px solid #DCD5C3; padding: 2px 0">{esc(p["label"])} <span style="font-family: {MONO}; font-size: 10.5px; color: {MUTED}">{p["n"]}</span></div>'
                          for p in st["phrases"][:5]) + "</div>")
    return (f'<div style="display: flex; flex-direction: column; gap: 10px"><div style="display: flex; gap: 14px">{col("A · " + a_name, a, "#1E1E2E")}{col("B · " + b_name, b, "#8E8676")}</div>'
            f'<div style="font-size: 13px; line-height: 1.45; border-left: 3px solid {INK}; padding-left: 10px">A and B share <b>{fmt(overlap)}</b> works. {note}</div></div>')


def cmp_panel(trail, title, body, kicker="COMPARE"):
    tr = ""
    if trail:
        tr = (f'<div style="display: flex; gap: 8px; align-items: center; font-size: 11.5px; color: {INK2}"><span style="border: 1.5px solid {INK}; padding: 1px 7px; background: {WHITE}">‹ Back</span>'
              f'<span>{esc(trail)}</span></div>')
    return (f'<div style="width: {PW}px; height: {MH}px; box-sizing: border-box; padding: 14px 20px; background: {WHITE}; border-left: 1.5px solid {INK}; '
            f'display: flex; flex-direction: column; gap: 10px; overflow: hidden">{tr}<div style="font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.06em; color: {MUTED}">{kicker}</div>'
            f'<div style="font-size: 21px; line-height: 1.2">{esc(title)}</div>{body}</div>')


def pic_ab(view, b_kind, win=False):
    """A: the region, outlined and tagged A; B: the phrase's dots or the box, tagged B"""
    pth, top = region_tag(view)
    if b_kind == "phrase":
        hole = pth
        ov = (wash(pth, 0.72) + dots(view, IS_P, r=2.8, op=0.95, win=win) + outline(pth))
        b_lab = ink_word(view, PH, *DES_AT, 17)
        n = RP6 if win else P_N
        b_tag = tag(MW - 16, 16, f"B · {PH}", f"{fmt(S['phrase_w6']['n'] if win else P_N)} works", anchor="r")
    else:
        bp, (x0, y0, x1, y1) = BOX_P(view)
        ov = (wash(pth, 0.72) + dots(view, IS_B, r=2.8, op=0.95) + outline(pth) + outline(bp, 2.0, "6 4"))
        b_lab = ""
        b_tag = tag(x1 + 8, y1 - 24, "B · this box", f"{fmt(B_N)} works")
    a_tag = tag(top[0] - 40, top[1] - 32, f"A · {RSHORT}", f"{fmt(R6 if win else R_N)} works")
    return ("zoom6" if win else view), svg(ov), a_tag + b_tag + b_lab


def board39():
    states = []
    rs = S["map"]
    sides_body = (f'<div style="font-size: 13px; line-height: 1.5">With nothing pinned, the built-in compare is the two sides: research {fmt(rs["research"])} works '
                  f'against industry {fmt(rs["industry"])}. Any focus shows its own sides row; the old research-against-industry mode is just this.</div>')
    states.append((mk_stage(pic_map(), strip_for("map", ALLTIME), bar("Find a place, a phrase or a work", LENS0), map_panel()),
                   caption("01", "The whole map", "Same start as 37: no box, nothing chosen. Compare is not a mode you are in; it starts when you pin something.")))
    states.append((mk_stage(pic_region(), strip_for("region", ALLTIME), bar([chip(RNAME, "where")], LENS0),
                            region_panel(["Map", RSHORT], actions=["Pin as A, then compare", "Zoom into it"])),
                   caption("02", "A focus, with “Pin as A”", f"The region is the focus ({fmt(R_N)} works). The panel offers Pin as A; the reader presses it before the next step.")))
    a, b = S["region"], S["phrase"]
    states.append((mk_stage(pic_ab("zoom", "phrase"), strip_for("phrase", ALLTIME), bar([chip(RSHORT, "a"), chip(PH, "b")], LENS0),
                            cmp_panel(f"A pinned · B: {PH}", f"{RSHORT} against “{PH}”", two_col(RSHORT, a, PH, b, RP_N,
                                      f"{pct(RP_N / P_N)} of B lies in A; B leans to research ({pct(b['rshare'])} against {pct(a['rshare'])})."))),
                   caption("03", "A new focus becomes B", f"A keeps its outline and the letter A; B's works are full colour wherever they are. Two things show, and both are named in the bar and the panel. The overlap is a number ({fmt(RP_N)}), not a colour.")))
    bx = S["box"]
    states.append((mk_stage(pic_ab("zoom", "box"), strip_for("box", ALLTIME), bar([chip(RSHORT, "a"), chip("this box", "b")], LENS0),
                            cmp_panel(f"A pinned · B: this box", f"{RSHORT} against this box", two_col(RSHORT, a, "this box", bx, BR_N,
                                      f"The box is almost all inside A; it leans to industry ({pct(1 - bx['rshare'])} against {pct(1 - a['rshare'])} for A)."))),
                   caption("04", "A box replaces B", "B is the slot that changes; A stays until unpinned. The box is dashed because it is B; A's line is solid.")))
    states.append((mk_stage(pic_ab("zoom", "phrase"), strip_for("phrase", ALLTIME), bar([chip(RSHORT, "a"), chip(PH, "b")], LENS0),
                            cmp_panel(f"A pinned · B: {PH}", f"{RSHORT} against “{PH}”", two_col(RSHORT, a, PH, b, RP_N, "Back returned B to the phrase; A never moved."))),
                   caption("05", "Back walks B's trail", "Back changes B only. Unpin A (its × in the bar) to return to one focus.")))
    a6, b6 = S["region_w6"], S["phrase_w6"]
    states.append((mk_stage(pic_ab("zoom", "phrase", win=True), strip_for("phrase", SIXMO, True), bar([chip(RSHORT, "a"), chip(PH, "b")], LENS6),
                            cmp_panel(f"A pinned · B: {PH}", f"{RSHORT} against “{PH}”, {WIN6}", two_col(RSHORT, a6, PH, b6, RP6,
                                      f"The lens applies to both sides of the compare ({fmt(R6)} and {fmt(P6)} in {WIN6}).", ), kicker=f"COMPARE · {WIN6.upper()}")),
                   caption("06", "Lenses apply to A and B alike", "One window for both, so the two columns stay comparable. A window per side would be a different question (then against now) and gets its own button.")))
    cards_html = cards([
        ("The rule", "One focus, as in 37, plus one pinned A. While A is pinned, every new focus fills B; the map shows A as a solid outline and B as itself; the panel shows two columns and their overlap."),
        ("Region AND phrase", f"Shown as an overlap, not a filter: A and B share {fmt(RP_N)} works. It answers “how is this phrase different from this place?”, which neither 37 nor 38 can show."),
        ("What it costs", "A second mode to learn and two shapes on the map at once (the thing Peter asked to avoid), made honest by the letters. Worth it only if comparing is a main job; it could come later, on top of 37 or 41."),
    ])
    story_board(39, "compare-a-b", "Compare: A against B", "ONE FOCUS, NOT FOUR · 39 · DIRECTION C",
                "Two things on the map only when you ask for two: pin a focus as A, make B, read them side by side. It absorbs the old research-against-industry mode.",
                states, cards_html, "compare now (Pin as A in the panel), later, or never (the sides row is enough).", 1361)


# ---------------------------------------------------------------- 40 D: spotlight, three ways to draw one focus
def board40():
    view = "zoom"
    pth, top = region_tag(view)
    bp, (x0, y0, x1, y1) = BOX_P(view)
    steps = [("region", pth, IS_R, top, f"{RNAME}", f"{fmt(R_N)} works"),
             ("both", pth, lambda b: IS_R(b) and IS_P(b), top, f"{PH} in {RSHORT}", f"{fmt(RP_N)} works"),
             ("box", bp, lambda b: IS_B(b) and IS_P(b), (x0 + 40, y0), f"{PH} in this box", f"{fmt(BP_N)} works")]
    renders = ["Dim outside", "Outline only", "Halo"]
    body = pills(3, "STEP") + pills(3, "DRAW", "renders", "q")
    for i, (k, shape, want, tp, name, sub) in enumerate(steps):
        whole = k == "region"
        for j in range(3):
            uid = f"h{i}{j}"
            if j == 0:
                ov = wash(shape, 0.8) + ("" if whole else inner_wash(shape, 0.55)) + dots(view, want, r=2.8 if not whole else 2.4, op=0.95) + outline(shape)
                defs = ""
            elif j == 1:
                ov = dots(view, want, r=3.0, op=1.0) + outline(shape, 2.2)
                if not whole:
                    ov = "".join(f'<path d="{circles([proj(view, x, y) for x, y, s_, b, w in D["dots"] if want(b)], 4.4)}" fill="none" stroke="{INK}" stroke-width="0.9"></path>') + ov
                defs = ""
            else:
                defs = f'<defs><filter id="{uid}" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="9"></feGaussianBlur></filter></defs>'
                ov = (wash(shape, 0.55) + f'<path d="{shape}" fill="none" stroke="{WHITE}" stroke-width="26" stroke-opacity="0.9" filter="url(#{uid})"></path>'
                      + f'<path d="{shape}" fill="{WHITE}" fill-opacity="0.16"></path>' + ("" if whole else inner_wash(shape, 0.4))
                      + dots(view, want, r=2.8 if not whole else 2.4, op=0.95))
            lab = tag(tp[0] - 40, tp[1] - 32, name, sub) + ("" if whole else ink_word(view, PH, *DES_AT, 17))
            m = (f'<div data-frame="1" style="position: relative; width: {MW}px; height: {MH}px; flex: none; overflow: hidden; background: {MAPBG}; border: 1.5px solid {INK}">'
                 f'<img src="img/{IMG[view]}" alt="The atlas-v3 map around the region, from the live canvas" style="position: absolute; left: 0; top: 0; width: {MW}px; height: {MH}px">'
                 f'{svg(ov, defs)}{lab}</div>')
            body += f'<div style="display: {{{{show.s{i}r{j}}}}}; gap: 20px">{m}<div style="flex: 1; display: flex; flex-direction: column; gap: 12px">'
            notes = [
                ("Dim outside", "Reads at once: lit is in, grey is out. One outline gives the shape a name to hang on. The words outside fade too, which is the price: context is quieter, not gone.",
                 "Works for any focus with a shape (place, box) and for a phrase alone (dim all, keep its dots). It is the treatment the State of Neuroscience map uses for a hovered term."),
                ("Outline only", "Keeps the whole map at full strength. Fine for a region alone; once a phrase is inside it, the phrase's dots need their own mark (rings here) and we are back to two treatments at once.",
                 "Cheapest to draw, weakest at saying “this, not that”. Good as the hover preview of a place before the click."),
                ("Halo", "A soft light around the shape, with a lighter dim outside. Calm and pretty; the edge is vague, so a box loses its exact corners and a reader cannot tell if a dot on the edge is in.",
                 "Best for a fuzzy focus (a compass ring, a current) where an exact edge would lie."),
            ][j]
            body += (f'<div style="border: 1.5px solid {INK}; background: {WHITE}; padding: 14px 16px; font-size: 14px; line-height: 1.5"><div style="font-size: 17px; font-weight: 600; margin-bottom: 4px">{notes[0]}</div>{notes[1]}</div>'
                     f'<div style="border: 1.5px solid {INK}; background: {WHITE}; padding: 14px 16px; font-size: 14px; line-height: 1.5">{notes[2]}</div>'
                     f'<div style="font-size: 13px; color: {INK2}; line-height: 1.5">Step: <b>{esc(name)}</b>, {esc(sub)}. The map is the same camera in every cell, so the treatments compare.</div></div></div>')
    body += cards([
        ("What all three share", "One focus, one tag with its name and count, no pink. The two side colours stay on the focus's dots, so the map's colour rule (research against industry) survives a selection."),
        ("Lenses on top", f"Whatever the treatment, a time lens fades dots outside the window inside the focus too (41, step 06). The legend gets one line per lens, the focus none: it has its tag."),
        ("Hover", "Hovering a region name or a word previews its shape with the outline only, before the click makes it the focus. That gives Outline only a job without a second focus."),
    ])
    body += choice("the focus treatment: dim outside with one outline (recommended), outline only, or halo. And how strong the dim is (80% here).") + foot(SRC)
    js = logic_two([n for _, _, _, _, n, _ in steps], renders).replace("pick: () => this.setState({ [key]: i })", "pick: () => this.setState({ [key]: i })")
    # the second pill row uses its own list and variable
    write("40-spotlight.dc.html", page("Spotlight: three ways to draw a focus", "ONE FOCUS, NOT FOUR · 40 · DIRECTION D",
                                       "Spotlight: three ways to draw a focus",
                                       "Not a rival model but a part of every model: how the map draws the one focus. Three steps of the story (41's rule) in three treatments.",
                                       body, 1329, js))


# ---------------------------------------------------------------- 41 the pick
def board41():
    states = []
    states.append((mk_stage(pic_map(), strip_for("map", ALLTIME), bar("Find a place, a phrase or a work", LENS0), map_panel()),
                   caption("01", "Open on the whole map", "No starting box. The bar is empty and the panel's one template says “The whole map”.")))
    states.append((mk_stage(pic_region(), strip_for("region", ALLTIME), bar([chip(RNAME, "where")], LENS0), region_panel(["Map", RSHORT])),
                   caption("02", "A place is a where", f"Click the region: the where chip, the camera flies to it, dim outside, one outline, one tag ({fmt(R_N)}).")))
    st = S["both"]
    states.append((mk_stage(pic_phrase_in_region(), strip_for("both", ALLTIME), bar([chip(RNAME, "where"), chip(PH, "what")], LENS0),
                            panel(["Map", RSHORT, PH], "PLACE AND PHRASE", f"“{PH}” in {RSHORT}", f"{fmt(RP_N)} works (of {fmt(P_N)} on the whole map)", st,
                                  f"{fmt(OUT_N)} more say “{PH}” elsewhere ({where_else()}). {lean_sentence(st)}", [f"Whole map ({fmt(P_N)})"])),
                   caption("03", "A phrase is a what: it combines with the where", f"At most two chips, one of each kind. “{PH}” narrows the place to {fmt(RP_N)}; “Whole map” drops the where in one click.")))
    st = S["box_phrase"]
    states.append((mk_stage(pic_box(what=True), strip_for("box_phrase", ALLTIME), bar([chip("this box", "where"), chip(PH, "what")], LENS0),
                            panel(["Map", RSHORT, PH, "box"], "BOX AND PHRASE", f"“{PH}” in this box", f"{fmt(BP_N)} works (the box holds {fmt(B_N)})", st,
                                  f"The box replaced the region as the where; the phrase stayed. {lean_sentence(st)}", [f"Whole box ({fmt(B_N)})"])),
                   caption("04", "A box is a where: it replaces the place", f"Same kind replaces, other kind stays. The bar still reads as one short sentence: “{PH} in this box”, {fmt(BP_N)} works.")))
    st = S["both"]
    states.append((mk_stage(pic_phrase_in_region(), strip_for("both", ALLTIME), bar([chip(RNAME, "where"), chip(PH, "what")], LENS0),
                            panel(["Map", RSHORT, PH], "PLACE AND PHRASE", f"“{PH}” in {RSHORT}", f"{fmt(RP_N)} works (of {fmt(P_N)} on the whole map)", st,
                                  f"Back undid the box: the region is the where again. {lean_sentence(st)}", ["Forward: the box"])),
                   caption("05", "Back undoes one step", "Each change of where or what is a step in the trail; Back and Forward walk it. A chip's × removes that chip.")))
    st = S["both_w6"]
    states.append((mk_stage(pic_phrase_in_region(win=True), strip_for("both", SIXMO, True), bar([chip(RNAME, "where"), chip(PH, "what")], LENS6),
                            panel(["Map", RSHORT, PH], f"PLACE AND PHRASE · {WIN6.upper()}", f"“{PH}” in {RSHORT}", f"{fmt(RP6)} works in {WIN6} (of {fmt(RP_N)})", st,
                                  f"{fmt(RP6)} of the {fmt(RP_N)} appeared in {WIN6_LONG}. {lean_sentence(st)}")),
                   caption("06", "Lenses filter, never focus", f"Time, side and source are lens chips at the right of the bar, set apart by a rule. Dots outside fade; every count names its window.")))
    rules = (f'<div style="display: grid; grid-template-columns: 1.1fr 1fr; gap: 16px">'
             f'<div style="border: 1.5px solid {INK}; background: {WHITE}; padding: 16px 18px; font-size: 15px; line-height: 1.55">'
             f'<div style="font-size: 18px; font-weight: 600; margin-bottom: 6px">The model in six rules</div>'
             f'<ol style="margin: 0; padding-left: 20px; display: flex; flex-direction: column; gap: 4px">'
             f'<li><b>One focus</b> = a <b>where</b> and an optional <b>what</b>. Where: the whole map, a region or cluster, or a box. What: a phrase, a compass term, or typed words.</li>'
             f'<li><b>Same kind replaces, other kind combines.</b> A box replaces a region; a phrase replaces a phrase (a compass hop too); a where and a what AND together.</li>'
             f'<li><b>The bar shows it</b> as at most two chips. The panel reads them as one sentence and uses one template for every focus.</li>'
             f'<li><b>Lenses</b> (time, side, source) are chips at the right of the bar. They filter the map and every count; they never change the focus.</li>'
             f'<li><b>The map draws one focus</b>: dim outside the where, one outline, the what\'s works in their side colours, one tag. No starting box, no pink.</li>'
             f'<li><b>A clicked work</b> opens as a card over the focus; Esc returns. Back and Forward walk every change of where or what.</li></ol></div>'
             f'<div style="border: 1.5px solid {INK}; background: {WHITE}; padding: 16px 18px; font-size: 14px; line-height: 1.55">'
             f'<div style="font-size: 18px; font-weight: 600; margin-bottom: 6px">Where it comes from</div>'
             f'37\'s trail and its one-thing panel; 38\'s bar as the single source of truth and its AND, capped at one where and one what so it never piles up; '
             f'40\'s dim-outside treatment. 39\'s compare is left for later, as a Pin as A button on top of this. What goes: the Box, Place and Found tabs (one template), '
             f'the starting box, the pink found colour, the yellow region box, and the second meaning of a click on a word.</div></div>')
    ch = [
        ("1 · A phrase while a place is open", [("Narrow: the phrase in this place", True), ("Replace: the phrase on the whole map, the place offered as a button (37)", False), ("Ask once, then remember", False)]),
        ("2 · A clicked work", [("A card over the focus; the focus stays", True), ("The work becomes the focus (its neighbours lit)", False)]),
        ("3 · The focus on the map", [("Dim outside, one outline (80%)", True), ("Outline only", False), ("Halo", False)]),
        ("4 · Compare", [("Later: Pin as A on top of this model (39)", True), ("Now", False), ("Never: the sides row is enough", False)]),
    ]
    chs = ('<div style="display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px">' + "".join(
        f'<div style="border: 1.5px solid {INK}; background: {WHITE}; padding: 12px 14px; display: flex; flex-direction: column; gap: 7px">'
        f'<div style="font-size: 15px; font-weight: 600">{esc(t)}</div>' + "".join(
            f'<div style="display: flex; gap: 8px; align-items: flex-start; font-size: 13.5px; line-height: 1.4"><span style="flex: none; width: 12px; height: 12px; margin-top: 3px; '
            f'border-radius: 6px; border: 1.5px solid {INK}; background: {INK if pick else WHITE}"></span><span>{esc(o)}{" <b>(my pick)</b>" if pick else ""}</span></div>'
            for o, pick in opts) + "</div>" for t, opts in ch) + "</div>")
    body = rules + pills(len(STEPS))
    for i, (stg, cap) in enumerate(states):
        body += layer(f"st{i}", stg + cap)
    body += f'<div style="font-size: 20px; margin-top: 4px">The choices that are yours</div>' + chs
    body += choice("the four above; the filled dot is my pick. The rest (the tabs going, no starting box, no pink) follows from the model.") + foot(SRC)
    write("41-my-pick.dc.html", page("My pick and the open choices", "ONE FOCUS, NOT FOUR · 41 · RECOMMENDED", "My pick and the open choices",
                                     "One focus made of a where and a what, shown as at most two chips in the bar; lenses apart; one way to draw it; one panel. "
                                     "The same six steps as 37 to 39.", body, 1796, logic_one(STEPS)))


if __name__ == "__main__":
    base_images()
    write("36-what-competes.dc.html", board36())
    board37(); board38(); board39(); board40(); board41()
