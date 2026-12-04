"""Write the round 2 canvas: one Claude Design artboard per option (plus a few second boards and phone frames) and
canvas.json. Every number on a board comes from numbers.json (build_numbers.py); every picture from render.py.

Usage: .venv/bin/python design/round-2/build_boards.py [heights.json]
heights.json (optional, from the DOM check) gives each board's measured height for canvas.json.
"""
import colorsys, datetime, html, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
PROJ = HERE / "canvas" / "project"
N = json.load(open(HERE / "numbers.json"))
OPT = json.load(open(HERE / "options.json"))       # stances, written in options.md, shared with the Main board


def v(k):
    return N[k]["value"]


def s(k):
    return N[k]["shown"]


def e(t):
    return html.escape(str(t), quote=True)


# ------------------------------------------------------------------ colour helpers
def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb2hex(c):
    return "#" + "".join(f"{max(0, min(255, round(x * 255))):02x}" for x in c)


def lum(c):
    def ch(x):
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = lum(hex2rgb(a)), lum(hex2rgb(b))
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def ink_of(col, bg, target=5.0):
    """darken (on light bg) or lighten (on dark bg) a colour until it reaches the contrast target"""
    c = hex2rgb(col)
    h, l, sat = colorsys.rgb_to_hls(*c)
    dark_bg = lum(hex2rgb(bg)) < 0.2
    for _ in range(100):
        out = rgb2hex(colorsys.hls_to_rgb(h, l, sat))
        if contrast(out, bg) >= target:
            return out
        l = l + 0.01 if dark_bg else l - 0.01
    return out


def tint(col, bg, t):
    a, b = hex2rgb(col), hex2rgb(bg)
    return rgb2hex(tuple(x * (1 - t) + y * t for x, y in zip(a, b)))


REG = v("regions_list")
STREAMS = ["Talks", "Venue papers", "arXiv preprints", "Hacker News", "YC companies", "Podcasts"]
SKEYS = ["talks", "venue", "arxiv", "news", "yc", "podcasts"]
SCOL = ["#c0612b", "#2f6f8f", "#6d8fb0", "#d29b2a", "#7a5aa6", "#4d8a5b"]


# ------------------------------------------------------------------ the skeleton
def fonts(*fams):
    q = "&amp;".join("family=" + f for f in fams)
    return f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{q}&amp;display=swap">'


def board(title, css, body, w=1440, h=1800, fontlink=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{e(title)}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{fontlink}
<style>
body{{margin:0}}
a{{color:#555}}a:hover{{color:#222}}
{css}
</style>
</helmet>
{body}
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{
renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
"""


def note_band(o, extra=""):
    """the design note over each option board, set apart from the page mockup"""
    return f"""<div class="dn">
  <div class="dn-in">
    <p class="dn-k">Option {o['nn']} of 9{extra}</p>
    <p class="dn-t"><b>{e(o['name'])}.</b> {e(o['idea'])}</p>
    <p class="dn-s">HN bar: {e(o['hn_meets'])} Risk: {e(o['hn_risk'])}</p>
  </div>
</div>"""


DN_CSS = """.dn{background:#2a2724;color:#f2eee7;font-family:'Noto Sans',system-ui,sans-serif}
.dn-in{max-width:1360px;margin:0 auto;padding:14px 40px 16px}
.dn p{margin:0}.dn-k{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:#cfc8bd}
.dn-t{font-size:16px;line-height:1.45;margin-top:4px}.dn-s{font-size:13px;line-height:1.45;color:#ddd6cb;margin-top:6px}"""

ICON_ARROW = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"></path><path d="M13 6l6 6-6 6"></path></svg>'
ICON_SEARCH = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4-4"></path></svg>'
ICON_UP = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5"></path><path d="M6 11l6-6 6 6"></path></svg>'
ICON_DOWN = '<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 5v14"></path><path d="M6 13l6 6 6-6"></path></svg>'
ICON_PLAY = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M7 5l12 7-12 7z"></path></svg>'
ICON_DL = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 4v11"></path><path d="M7 10l5 5 5-5"></path><path d="M5 20h14"></path></svg>'
ICON_BACK = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"></path><path d="M11 6l-6 6 6 6"></path></svg>'


def find(ink, line, bg, w=260, ph="Find a title or a phrase"):
    """A5: every front page can find a work by title"""
    return (f'<label style="display:flex;align-items:center;gap:8px;border:1px solid {line};background:{bg};color:{ink};'
            f'padding:6px 10px;border-radius:4px;width:{w}px;font-family:inherit">{ICON_SEARCH}'
            f'<input type="text" placeholder="{e(ph)}" aria-label="{e(ph)}" style="border:0;background:transparent;font:inherit;'
            f'font-size:14px;color:{ink};width:100%"></label>')


def credits(col, link):
    """C5 and E4: maker, tools and credits; E1 to E3: data, code, method"""
    return (f'<p style="font-size:13px;line-height:1.5;color:{col};margin:10px 0 0">Made by Peter Kun with Claude Code, '
            f'December 2026. Thank you to arXiv for use of its open access interoperability. '
            f'<a href="#data" style="color:{link}">Data</a>, <a href="#code" style="color:{link}">code</a>, '
            f'<a href="#method" style="color:{link}">method</a> and <a href="#credits" style="color:{link}">credits</a>.</p>')


NEAR = "Near means similar in meaning. The axes mean nothing."


def month_strip(bg, bar, h=56, label_col="#5c574f", cls="ms"):
    mw = v("monthly_works")
    tot = [sum(mw[st][m] for st in range(6)) for m in range(23)]
    mx = max(tot)
    labs = v("month_labels")
    cols = []
    for m in range(23):
        hh = round(tot[m] / mx * h)
        lab = labs[m] if m % 3 == 0 else ""
        cols.append(f'<div class="{cls}-c"><div class="{cls}-b" style="height:{hh}px;background:{bar}"></div>'
                    f'<span class="{cls}-l" style="color:{label_col}">{e(lab)}</span></div>')
    return f'<div class="{cls}" style="height:{h + 22}px">' + "".join(cols) + "</div>"


def ms_css(cls="ms"):
    return (f".{cls}{{display:flex;align-items:flex-end;gap:3px}}.{cls}-c{{flex:1;display:flex;flex-direction:column;"
            f"justify-content:flex-end;height:100%;position:relative}}.{cls}-b{{width:100%}}"
            f".{cls}-l{{font-size:11px;position:absolute;bottom:0;left:0;white-space:nowrap}}"
            f".{cls}-c{{padding-bottom:18px;box-sizing:border-box}}")


def item_li(it, cls="it", extra=""):
    sig = f' <span class="{cls}-g">{e(it["signal"])}</span>' if it.get("signal") else ""
    return (f'<li class="{cls}"><a href="{e(it["url"])}">{e(it["title"])}</a>'
            f'<span class="{cls}-m">{e(it["source"])}, {e(it["date"])}{sig}{extra}</span></li>')


# ================================================================== 01 The Plate
def b01():
    o = OPT["01"]; bg = "#f3efe6"; ink = "#1f1d1a"; mut = "#5c574f"
    css = DN_CSS + ms_css() + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Serif',Georgia,serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:baseline;gap:28px;padding:22px 0 14px;border-bottom:1px solid #cfc7b8}}
.brand{{font-variant:small-caps;letter-spacing:.08em;font-size:20px;font-weight:700}}
.brand small{{font-variant:normal;letter-spacing:0;font-size:12px;font-weight:400;color:{mut};margin-left:8px}}
.nav{{display:flex;gap:20px;font-family:'Noto Sans',sans-serif;font-size:14px}}.nav a{{color:{ink};text-decoration:none}}
.nav a[aria-current]{{border-bottom:2px solid {ink}}}
.sp{{flex:1}}.ed{{font-family:'Noto Sans',sans-serif;font-size:13px;color:{mut}}}
h1{{font-size:30px;line-height:1.25;font-weight:400;margin:26px 0 6px;max-width:980px}}
.sub{{font-size:16px;color:{mut};margin:0 0 18px;max-width:980px;line-height:1.5}}
.plate{{border:1px solid #cfc7b8;padding:10px;background:{bg}}}
.under{{display:grid;grid-template-columns:330px 1fr;gap:40px;margin:22px 0 10px}}
.leg h2,.idx h2{{font-family:'Noto Sans',sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:{mut};margin:0 0 10px}}
.leg p{{font-size:14px;line-height:1.5;margin:0 0 8px}}
.idx ol{{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,1fr);column-gap:36px;row-gap:10px}}
.idx li{{display:grid;grid-template-columns:14px 1fr auto;gap:10px;align-items:baseline;font-size:15px;border-bottom:1px solid #ddd5c6;padding-bottom:7px}}
.sw{{width:12px;height:12px;border-radius:2px;display:inline-block}}
.idx .n{{font-family:'Noto Sans',sans-serif;font-size:13px;color:{mut};text-align:right}}
.idx .ph{{grid-column:2 / 4;font-size:13px;font-style:italic;color:{mut}}}
.time{{margin:26px 0 8px}}.time h2{{font-family:'Noto Sans',sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:{mut};margin:0 0 6px}}
.ctl{{display:flex;gap:8px;font-family:'Noto Sans',sans-serif;margin:0 0 8px}}
.ctl button{{font:inherit;font-size:13px;padding:5px 12px;border:1px solid #b9b0a0;background:{bg};color:{ink};border-radius:3px}}
.ctl button[aria-pressed=true]{{background:{ink};color:{bg};border-color:{ink}}}
.foot{{border-top:1px solid #cfc7b8;margin-top:30px;padding:18px 0 40px;display:grid;grid-template-columns:2fr 1fr;gap:40px;font-size:14px;line-height:1.55}}
.foot p{{margin:0 0 8px}}.foot a{{color:{ink}}}
.dl{{display:inline-flex;align-items:center;gap:6px}}"""
    idx = []
    for r in sorted(REG, key=lambda r: -r["n_top"]):
        idx.append(f'<li><span class="sw" style="background:{tint(r["colour"], bg, 0.45)}"></span><span>{e(r["name"])}</span>'
                   f'<span class="n">{r["n_top_s"]}</span><span class="ph">{e(", ".join(p for p, _ in r["phrases"][:3]))}</span></li>')
    body = f"""<div class="root">
{note_band(o)}
<div class="wrap">
  <header class="top">
    <span class="brand">AI Discourse Atlas<small>working name</small></span>
    <nav class="nav" aria-label="Sections"><a href="#map" aria-current="page">Map</a><a href="#regions">Regions</a><a href="#method">Method</a><a href="#data">Data</a></nav>
    <span class="sp"></span>{find(ink, "#b9b0a0", "#fbf9f4")}<span class="ed">Plate 2, December 2026</span>
  </header>
  <h1>A map of {s('works')} talks, papers, stories, companies and podcast episodes about AI products, interfaces and design, January 2025 to November 2026.</h1>
  <p class="sub">Placed by meaning. Fourteen regions written by hand (a draft), with a model's soft membership for every work. It is an opinionated map: read it as one way to see the field.</p>
  <figure class="plate" style="margin:0"><img src="img/01-plate.png" alt="The plate: {s('works')} works as ink dots over 14 tinted regions, with region names and phrases set in the map" style="width:100%;height:auto;display:block"></figure>
  <div class="time">
    <h2>Works per month</h2>
    <div class="ctl"><button type="button" aria-pressed="true">All months</button><button type="button" aria-pressed="false">2025</button><button type="button" aria-pressed="false">2026</button><button type="button" aria-pressed="false">Last 6 months</button></div>
    {month_strip(bg, "#8a8174")}
  </div>
  <div class="under">
    <section class="leg"><h2>How to read this plate</h2>
      <p>Each ink dot is one work. {NEAR}</p>
      <p>Tint is the region a work belongs to. Where works are split between two regions, the tints blend.</p>
      <p>Names in capitals are the 14 regions (a draft codebook). Names in italics are phrases that set a region apart.</p>
      <p>{s('band_clear_pct')} of works sit clearly in one region, {s('band_split_pct')} are split between two, {s('band_nohome_all_pct')} have no clear home.</p>
    </section>
    <section class="idx" id="regions"><h2>Index of regions, works on top</h2><ol>{''.join(idx)}</ol></section>
  </div>
  <footer class="foot" id="method">
    <div><p><b>Method in one paragraph.</b> {s('items')} items from AI Engineer talks, Config and Hatch, CHI, UIST, DIS, IUI, C&amp;C and PACM HCI papers, arXiv cs.HC, Hacker News stories with {s('hn_min_points')} or more points, YC companies and five podcasts. Placed by a text embedding (UMAP). Regions are written text; a model (Jev) read every work and gave a probability for each region; asked twice it picked the same top region {s('repeat_top1')} of the time.</p>{credits(mut, ink)}</div>
    <div id="data"><p><a class="dl" href="#data">{ICON_DL}<span>Download the {s('items')} items (CSV)</span></a></p><p><a href="#method">Full method and what this map cannot show</a></p></div>
  </footer>
</div>
</div>"""
    return board("The Plate", css, body, fontlink=fonts("Noto+Serif:ital,wght@0,400;0,700;1,400", "Noto+Sans:wght@400;600"))


def b01r():
    o = OPT["01"]; bg = "#f3efe6"; ink = "#1f1d1a"; mut = "#5c574f"
    r = REG[2]
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Serif',Georgia,serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:baseline;gap:28px;padding:22px 0 14px;border-bottom:1px solid #cfc7b8}}
.brand{{font-variant:small-caps;letter-spacing:.08em;font-size:20px;font-weight:700}}
.back{{font-family:'Noto Sans',sans-serif;font-size:14px;display:inline-flex;gap:6px;align-items:center;color:{ink}}}
.g{{display:grid;grid-template-columns:820px 1fr;gap:40px;margin-top:24px}}
.ey{{font-family:'Noto Sans',sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:{mut};margin:0}}
h1{{font-size:34px;font-weight:700;margin:6px 0 8px;font-variant:small-caps;letter-spacing:.03em}}
.desc{{font-size:15px;line-height:1.55;margin:0 0 14px}}
.stats{{display:flex;gap:28px;font-family:'Noto Sans',sans-serif;margin:0 0 16px}}
.stats div{{font-size:13px;color:{mut}}}.stats b{{display:block;font-size:24px;color:{ink};font-weight:600}}
h2{{font-family:'Noto Sans',sans-serif;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:{mut};margin:24px 0 8px}}
.ph{{list-style:none;margin:0;padding:0;columns:2;font-size:15px}}.ph li{{padding:3px 0;font-style:italic}}.ph span{{font-family:'Noto Sans',sans-serif;font-style:normal;font-size:13px;color:{mut};margin-left:6px}}
.it{{list-style:none;padding:9px 0;border-bottom:1px solid #ddd5c6;font-size:15px;line-height:1.4}}
.it a{{color:{ink}}}.it-m{{display:block;font-family:'Noto Sans',sans-serif;font-size:13px;color:{mut};margin-top:2px}}.it-g{{margin-left:8px}}
ul.items{{margin:0;padding:0}}
.cap{{font-family:'Noto Sans',sans-serif;font-size:13px;color:{mut};margin:6px 0 0;line-height:1.5}}
.mix{{display:flex;height:14px;border-radius:2px;overflow:hidden;margin:6px 0 4px}}
.mixl{{display:flex;flex-wrap:wrap;gap:4px 14px;font-family:'Noto Sans',sans-serif;font-size:12px;color:{mut}}}
.mixl i{{display:inline-block;width:10px;height:10px;margin-right:5px;border-radius:2px;vertical-align:-1px}}"""
    tot = sum(r["raw"])
    mix = "".join(f'<div style="width:{r["raw"][k] / tot * 100:.2f}%;background:{SCOL[k]}"></div>' for k in range(6))
    mixl = "".join(f'<span><i style="background:{SCOL[k]}"></i>{STREAMS[k]} {r["raw"][k]:,}</span>' for k in range(6))
    phr = "".join(f'<li>{e(p)}<span>{n:,} works</span></li>' for p, n in r["phrases"])
    items = "".join(item_li(it) for it in r["typical"])
    body = f"""<div class="root">
{note_band(o, ': one region opened')}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas</span><a class="back" href="#map">{ICON_BACK}<span>Back to the whole plate</span></a></header>
  <div class="g">
    <div>
      <img src="img/01-plate-region-map.png" alt="The plate with Building agents and LLM apps lit and the rest faded" style="width:100%;height:auto;display:block;border:1px solid #cfc7b8">
      <h2>Share of each source's works in this region, by quarter</h2>
      <img src="img/01-plate-region-lines.png" alt="Quarterly share of each source's works in the region" style="width:100%;max-width:560px;height:auto;display:block">
      <p class="cap">Hacker News and arXiv are steady streams and get lines. Talks, venue papers, YC batches and podcasts come in events and get points. A hollow point stands on fewer than 20 works.</p>
    </div>
    <div>
      <p class="ey">Region 3 of 14 (draft name)</p>
      <h1>{e(r['name'])}</h1>
      <p class="desc">{e(r['desc'])}</p>
      <div class="stats"><div><b>{r['n_top_s']}</b>works on top</div><div><b>{r['clear_s']}</b>clearly here</div><div><b>{r['base_s']} to {r['rec_s']}</b>of all works, {e(s('window_base'))} to {e(s('window_rec'))}</div></div>
      <h2>Who carries it, works on top</h2>
      <div class="mix">{mix}</div><div class="mixl">{mixl}</div>
      <h2>Phrases that set it apart</h2><ul class="ph">{phr}</ul>
      <h2>Its edge</h2><p class="desc">Shares most split works with <b>{e(r['partner'])}</b> ({r['partner_n']:,} works).</p>
      <h2>Most typical works, one source at a time</h2><ul class="items">{items}</ul>
    </div>
  </div>
</div>
</div>"""
    return board("The Plate, a region", css, body, fontlink=fonts("Noto+Serif:ital,wght@0,400;0,700;1,400", "Noto+Sans:wght@400;600"))


# ================================================================== 02 Weather
WARM, COOL = "#8c3512", "#24557c"


def b02():
    o = OPT["02"]; bg = "#faf9f6"; ink = "#1c1b19"; mut = "#58544d"
    ri, fa = v("rising"), v("falling")
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.mast{{display:flex;align-items:center;gap:24px;padding:18px 0;border-bottom:3px double {ink}}}
.brand{{font-family:'Noto Serif Display',Georgia,serif;font-size:30px;font-weight:700;letter-spacing:-.01em}}
.brand small{{font-family:'Noto Sans',sans-serif;font-size:12px;font-weight:400;color:{mut};margin-left:8px;letter-spacing:0}}
.sp{{flex:1}}
.ed{{display:flex;align-items:center;gap:8px;font-size:14px}}
.ed label{{color:{mut}}}.ed select{{font:inherit;font-size:14px;padding:5px 8px;border:1px solid #a9a397;background:#fff;color:{ink}}}
.kick{{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:{mut};margin:22px 0 6px}}
h1{{font-family:'Noto Serif Display',Georgia,serif;font-size:40px;line-height:1.12;font-weight:700;margin:0 0 10px;max-width:1100px}}
.dek{{font-size:17px;line-height:1.5;color:#34312c;margin:0 0 18px;max-width:900px}}
.key{{display:flex;align-items:center;gap:14px;font-size:13px;color:{mut};margin:0 0 10px}}
.steps{{display:flex}}.steps span{{width:34px;height:12px;display:block}}
.cols{{display:grid;grid-template-columns:1fr 1fr 1.1fr;gap:40px;margin:26px 0 10px}}
h2{{font-size:13px;letter-spacing:.06em;text-transform:uppercase;margin:0 0 10px;padding-bottom:6px;border-bottom:1px solid {ink}}}
.lst{{list-style:none;margin:0;padding:0}}
.lst li{{display:grid;grid-template-columns:18px 1fr auto auto;gap:8px;align-items:baseline;padding:6px 0;border-bottom:1px solid #e2ded5;font-size:15px}}
.lst .x{{font-variant-numeric:tabular-nums;font-weight:700}}.lst .n{{font-size:13px;color:{mut};font-variant-numeric:tabular-nums;min-width:64px;text-align:right}}
.up{{color:{WARM}}}.dn2{{color:{COOL}}}
.rt{{width:100%;border-collapse:collapse;font-size:14px}}.rt td{{padding:5px 0;border-bottom:1px solid #e2ded5}}
.rt td.v{{text-align:right;font-variant-numeric:tabular-nums;color:{mut};width:58px}}.rt td.x{{text-align:right;font-weight:700;width:58px;font-variant-numeric:tabular-nums}}
.foot{{border-top:1px solid {ink};margin-top:26px;padding:14px 0 40px;font-size:14px;line-height:1.55;color:#34312c;max-width:1000px}}
.foot a{{color:{ink}}}"""
    steps = "".join(f'<span style="background:{c}"></span>' for c in ["#2f6390", "#7f9fbd", "#ece9e2", "#d29f84", "#a8431a"])
    def li(p, up):
        ic = ICON_UP if up else ICON_DOWN
        return (f'<li><span class="{"up" if up else "dn2"}">{ic}</span><a href="#phrase" style="color:{ink}">{e(p["p"])}</a>'
                f'<span class="x {"up" if up else "dn2"}">{e(p["ratio_s"])}</span><span class="n">{p["n_s"]} works</span></li>')
    rows = "".join(f'<tr><td>{e(r["name"])}</td><td class="v">{r["base_s"]}</td><td class="v">{r["rec_s"]}</td>'
                   f'<td class="x {"up" if r["ratio"] >= 1.25 else ("dn2" if r["ratio"] <= 0.8 else "")}">{r["ratio_s"]}</td></tr>'
                   for r in sorted(REG, key=lambda r: -r["ratio"]))
    head = (f"{ri[0]['p'].capitalize()}, {ri[1]['p']} and {ri[2]['p']} grew fastest. {fa[0]['p']}, {fa[1]['p']} and "
            f"{fa[2]['p']} faded.")
    body = f"""<div class="root">
{note_band(o)}
<div class="wrap">
  <header class="mast"><span class="brand">AI Discourse Atlas<small>working name</small></span><span class="sp"></span>
    {find(ink, "#a9a397", "#ffffff")}<div class="ed"><label for="ed">Edition</label><select id="ed"><option>{e(s('window_rec'))}</option></select></div></header>
  <p class="kick">{e(s('window_rec'))} against the 12 months before, all {s('works')} works</p>
  <h1>{e(head)}</h1>
  <p class="dek">Warm ground on the map gained share of the conversation in the last six months; cool ground lost it. Each label is a two- or three-word phrase, placed where its works sit, with how much its share changed. {NEAR}</p>
  <div class="key"><span>Lost share</span><span class="steps">{steps}</span><span>Gained share, full colour at 4x</span></div>
  <img src="img/02-weather.png" alt="The map shaded by change in share, with the phrases that rose and fell placed where their works sit" style="width:100%;height:auto;display:block">
  <div class="cols">
    <section><h2>Rose most</h2><ul class="lst">{''.join(li(p, True) for p in ri[:8])}</ul></section>
    <section><h2>Fell most</h2><ul class="lst">{''.join(li(p, False) for p in fa[:8])}</ul></section>
    <section><h2>Regions, share of all works</h2><table class="rt"><tr><td></td><td class="v">before</td><td class="v">last 6</td><td class="x">change</td></tr>{rows}</table></section>
  </div>
  <footer class="foot">Shares are pooled: arXiv and Hacker News count as {s('pool_cap')} works each so no single stream drowns the rest. A phrase needs a weight of at least 15 in the last six months to be listed. Hacker News for November is not complete yet. Regions are a draft codebook; their shares are soft, a work split 60 to 40 counts 0.6 and 0.4. <a href="#method">How this is computed</a>{credits(mut, ink)}</footer>
</div>
</div>"""
    return board("What Moved", css, body, fontlink=fonts("Noto+Serif+Display:wght@700", "Noto+Sans:wght@400;700"))


def b02p():
    o = OPT["02"]; bg = "#faf9f6"; ink = "#1c1b19"; mut = "#58544d"
    tg = v("ca_together")
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.mast{{display:flex;align-items:center;gap:24px;padding:18px 0;border-bottom:3px double {ink}}}
.brand{{font-family:'Noto Serif Display',Georgia,serif;font-size:30px;font-weight:700}}
.back{{display:inline-flex;align-items:center;gap:6px;font-size:14px;color:{ink}}}
.kick{{font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:{mut};margin:22px 0 6px}}
h1{{font-family:'Noto Serif Display',Georgia,serif;font-size:44px;font-weight:700;margin:0 0 8px}}
.dek{{font-size:17px;line-height:1.5;margin:0 0 16px;max-width:900px}}
.g{{display:grid;grid-template-columns:800px 1fr;gap:40px}}
h2{{font-size:13px;letter-spacing:.06em;text-transform:uppercase;margin:22px 0 8px;padding-bottom:6px;border-bottom:1px solid {ink}}}
.cap{{font-size:13px;color:{mut};line-height:1.5;margin:6px 0 0}}
.it{{list-style:none;padding:8px 0;border-bottom:1px solid #e2ded5;font-size:15px;line-height:1.4}}.it a{{color:{ink}}}
.it-m{{display:block;font-size:13px;color:{mut};margin-top:2px}}.it-g{{margin-left:8px}}
ul.items{{margin:0;padding:0}}
.src{{width:100%;border-collapse:collapse;font-size:14px}}.src td{{padding:5px 0;border-bottom:1px solid #e2ded5}}.src td.v{{text-align:right;font-variant-numeric:tabular-nums}}"""
    src = "".join(f'<tr><td>{STREAMS[k]}</td><td class="v">{s("ca_" + SKEYS[k])}</td></tr>' for k in range(6))
    body = f"""<div class="root">
{note_band(o, ': one phrase opened')}
<div class="wrap">
  <header class="mast"><span class="brand">AI Discourse Atlas</span><a class="back" href="#edition">{ICON_BACK}<span>Back to this edition</span></a></header>
  <p class="kick">Phrase, {s('ca_works')} works</p>
  <h1>coding agents</h1>
  <p class="dek">Up {s('ca_ratio')} in share from {e(s('window_base'))} to {e(s('window_rec'))}. Its busiest month was {e(s('ca_peak_month'))}, with {s('ca_peak_n')} works, {s('ca_peak_src_n')} of them talks from {e(s('ca_peak_src'))}. It moves with {e(tg[0]['p'])}, {e(tg[1]['p'])} and {e(tg[3]['p'])}.</p>
  <div class="g">
    <div>
      <h2>Works per month, by source</h2>
      <img src="img/02-weather-phrase-bars.png" alt="Bars of coding agents works per month, stacked by source; the last six months shaded" style="width:100%;height:auto;display:block">
      <h2>What moves with it</h2>
      <img src="img/02-weather-phrase-together.png" alt="Monthly share lines of coding agents and the five phrases that move most like it" style="width:100%;height:auto;display:block">
      <p class="cap">Each line is a phrase's share of the month's works (pooled), drawn to its own peak. r is the correlation over 23 months. Event months (a conference week) pull lines together; read r with that in mind.</p>
    </div>
    <div>
      <h2>Where it sits</h2>
      <img src="img/02-weather-phrase-map.png" alt="Map with the coding agents works marked" style="width:100%;height:auto;display:block">
      <h2>Works by source</h2><table class="src">{src}</table>
      <h2>Most watched, cited or upvoted</h2><ul class="items">{''.join(item_li(it) for it in v('ca_items'))}</ul>
    </div>
  </div>
</div>
</div>"""
    return board("What Moved, a phrase", css, body, fontlink=fonts("Noto+Serif+Display:wght@700", "Noto+Sans:wght@400;700"))


# ================================================================== 03 Contours
def b03():
    o = OPT["03"]; bg = "#ffffff"; ink = "#17181a"; mut = "#55585e"
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:24px;padding:18px 0;border-bottom:1px solid #d9dbdf}}
.brand{{font-weight:700;font-size:18px}}.brand small{{font-weight:400;font-size:12px;color:{mut};margin-left:8px}}
.nav{{display:flex;gap:18px;font-size:14px}}.nav a{{color:{ink}}}.sp{{flex:1}}
h1{{font-size:32px;line-height:1.2;margin:26px 0 8px;font-weight:700;max-width:1000px}}
.dek{{font-size:17px;line-height:1.5;color:#33363b;margin:0 0 20px;max-width:940px}}
.big{{display:grid;grid-template-columns:repeat(3,1fr);gap:0;border-top:1px solid {ink};border-bottom:1px solid #d9dbdf;margin:0 0 16px}}
.big div{{padding:12px 20px 14px 0}}.big b{{font-family:'Noto Sans Mono',monospace;font-size:34px;display:block;font-weight:600}}
.big span{{font-size:14px;color:{mut}}}
.leg{{display:flex;flex-wrap:wrap;gap:22px;font-size:13px;color:{mut};margin:0 0 8px;align-items:center}}
.leg svg{{vertical-align:middle;margin-right:6px}}
.g{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:40px;margin:24px 0}}
h2{{font-size:13px;letter-spacing:.05em;text-transform:uppercase;margin:0 0 10px;color:{ink}}}
table{{width:100%;border-collapse:collapse;font-size:14px}}td{{padding:6px 0;border-bottom:1px solid #e6e7ea;vertical-align:top}}
td.v{{text-align:right;font-family:'Noto Sans Mono',monospace;font-size:13px;width:64px}}
.bar{{height:6px;background:#e6e7ea;margin-top:4px}}.bar i{{display:block;height:6px}}
.ph{{margin:0;padding:0;list-style:none;font-size:15px}}.ph li{{padding:5px 0;border-bottom:1px solid #e6e7ea}}
p.t{{font-size:14px;line-height:1.55;color:#33363b;margin:0 0 10px}}
.foot{{border-top:1px solid #d9dbdf;padding:14px 0 40px;font-size:14px;line-height:1.55;color:#33363b}}.foot a{{color:{ink}}}"""
    regs = "".join(f'<tr><td><span style="color:{ink_of(r["colour"], bg)}">{e(r["name"])}</span><div class="bar"><i style="width:{r["clear"] * 100:.1f}%;background:{tint(r["colour"], bg, 0.2)}"></i></div></td><td class="v">{r["clear_s"]}</td></tr>'
                   for r in sorted(REG, key=lambda r: -r["clear"]))
    pairs = "".join(f'<tr><td>{e(p["a"])} <span style="color:{mut}">and</span> {e(p["b"])}</td><td class="v">{p["n_s"]}</td></tr>' for p in v("pairs_top"))
    nohome = "".join(f"<li>{e(p)}</li>" for p in v("nohome_phrases"))
    line = lambda dash: f'<svg width="30" height="10" aria-hidden="true"><path d="M1 5h28" stroke="#444" stroke-width="{1.2 if dash else 2.2}" {"stroke-dasharray=\"4 3\"" if dash else ""}></path></svg>'
    dot = lambda c, r=3: f'<svg width="10" height="10" aria-hidden="true"><circle cx="5" cy="5" r="{r}" fill="{c}"></circle></svg>'
    body = f"""<div class="root">
{note_band(o)}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas<small>working name</small></span>
    <nav class="nav" aria-label="Sections"><a href="#map">Map</a><a href="#borders">Borders</a><a href="#method">Method</a></nav><span class="sp"></span>{find(ink, "#b9bcc2", "#ffffff")}</header>
  <h1>Each region is drawn only where the model is sure of it.</h1>
  <p class="dek">{s('works')} works, placed by meaning. Fourteen regions are written down in plain words (a draft). A model read every work and said how much it belongs to each. The lines show where most works agree; the space between them is where the field is mixed.</p>
  <div class="big"><div><b>{s('band_clear_pct')}</b><span>of works sit clearly in one region ({s('band_clear')})</span></div><div><b>{s('band_split_pct')}</b><span>are split between two ({s('band_split')})</span></div><div><b>{s('band_nohome_all_pct')}</b><span>have no clear home ({s('band_nohome_all')})</span></div></div>
  <div class="leg"><span>{line(False)}core: 80% of nearby works belong here</span><span>{line(True)}edge: 50%</span><span>{dot('#7aa6d6')}clearly in one region</span><span>{dot('#b9b5ad')}split or leaning</span><span>{dot('#1b1a18', 3.5)}no clear home</span><span>{NEAR}</span></div>
  <img src="img/03-contours.png" alt="Contour lines of region membership at 50 and 80 percent, with works as dots by how sure their region is" style="width:100%;height:auto;display:block">
  <div class="g" id="borders">
    <section><h2>How sure, region by region</h2><table>{regs}</table></section>
    <section><h2>The busiest borders, split works</h2><table>{pairs}</table><p class="t" style="margin-top:12px">Click a border to see the works on it, with both probabilities.</p></section>
    <section><h2>No clear home</h2><p class="t">{s('band_nohome_all')} works fit no region well. The phrases that set them apart hint at regions the codebook lacks:</p><ul class="ph">{nohome}</ul></section>
  </div>
  <footer class="foot" id="method">Membership comes from Jev reading each work's text against the written regions; asked a second time it picked the same top region {s('repeat_top1')} of the time. The whole pass cost {s('jev_cost')}. Contours are drawn on the pooled, smoothed share of each region among nearby works. <a href="#method">Codebook and method</a>{credits(mut, ink)}</footer>
</div>
</div>"""
    return board("Sure and Unsure", css, body, fontlink=fonts("Noto+Sans:wght@400;600;700", "Noto+Sans+Mono:wght@400;600"))


def b03e():
    o = OPT["03"]; bg = "#ffffff"; ink = "#17181a"; mut = "#55585e"
    a, b = REG[2], REG[3]
    ca, cb_ = ink_of(a["colour"], bg), ink_of(b["colour"], bg)
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:24px;padding:18px 0;border-bottom:1px solid #d9dbdf}}
.brand{{font-weight:700;font-size:18px}}.back{{display:inline-flex;gap:6px;align-items:center;font-size:14px;color:{ink}}}
.g{{display:grid;grid-template-columns:820px 1fr;gap:40px;margin-top:24px}}
h1{{font-size:30px;margin:0 0 8px}}.dek{{font-size:16px;line-height:1.5;color:#33363b;margin:0 0 18px}}
h2{{font-size:13px;letter-spacing:.05em;text-transform:uppercase;margin:0 0 10px}}
ul{{list-style:none;margin:0;padding:0}}li{{padding:10px 0;border-bottom:1px solid #e6e7ea}}
li a{{color:{ink};font-size:15px;line-height:1.4}}.m{{display:block;font-size:13px;color:{mut};margin:2px 0 6px}}
.pp{{display:grid;grid-template-columns:1fr 1fr;gap:10px;font-family:'Noto Sans Mono',monospace;font-size:13px}}
.pp div{{display:flex;align-items:center;gap:8px}}.pp i{{display:block;height:8px}}"""
    lis = []
    for it in v("pair_ab_items"):
        lis.append(f'<li><a href="{e(it["url"])}">{e(it["title"])}</a><span class="m">{e(it["source"])}, {e(it["date"])}</span>'
                   f'<div class="pp"><div><i style="width:{it["pa"] * 160:.0f}px;background:{tint(a["colour"], bg, 0.15)}"></i><span style="color:{ca}">{it["pa_s"]}</span></div>'
                   f'<div><i style="width:{it["pb"] * 160:.0f}px;background:{tint(b["colour"], bg, 0.15)}"></i><span style="color:{cb_}">{it["pb_s"]}</span></div></div></li>')
    body = f"""<div class="root">
{note_band(o, ': one border opened')}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas</span><a class="back" href="#map">{ICON_BACK}<span>Back to the map</span></a></header>
  <div class="g">
    <div><img src="img/03-contours-edge.png" alt="The two regions' contour lines, with the works split between them as black dots" style="width:100%;height:auto;display:block"></div>
    <div>
      <h1><span style="color:{ca}">{e(a['name'])}</span> meets <span style="color:{cb_}">{e(b['name'])}</span></h1>
      <p class="dek">{s('pair_ab_n')} works are split between these two regions: the model gives them at least {s('thr_split')} together and neither {s('thr_clear')} alone. It is the busiest border on the map. These are the most even splits.</p>
      <h2>Most even splits, both probabilities</h2>
      <ul>{''.join(lis)}</ul>
    </div>
  </div>
</div>
</div>"""
    return board("Sure and Unsure, a border", css, body, fontlink=fonts("Noto+Sans:wght@400;600;700", "Noto+Sans+Mono:wght@400"))


# ================================================================== 04 Wordmap
def b04():
    o = OPT["04"]; bg = "#fbfaf7"; ink = "#22201c"; mut = "#5a554d"
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Serif',Georgia,serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:24px;padding:20px 0 12px}}
.brand{{font-size:22px;font-weight:700}}.brand small{{font-family:'Noto Sans',sans-serif;font-size:12px;font-weight:400;color:{mut};margin-left:8px}}
.sp{{flex:1}}
.find{{display:flex;align-items:center;gap:8px;border-bottom:1px solid {ink};padding:4px 2px;width:300px;color:{mut}}}
.find input{{border:0;background:transparent;font:inherit;font-size:16px;color:{ink};width:100%;outline-offset:2px}}
.lede{{font-size:18px;line-height:1.5;max-width:900px;margin:6px 0 14px}}
.key{{display:flex;gap:26px;font-family:'Noto Sans',sans-serif;font-size:13px;color:{mut};margin:0 0 6px;flex-wrap:wrap}}
.key b{{color:#8f2f10}}.key i{{color:#2f5f86}}
.zoom{{display:flex;gap:6px;font-family:'Noto Sans',sans-serif;font-size:13px;margin:0 0 10px;align-items:center;color:{mut}}}
.zoom button{{font:inherit;padding:4px 12px;border:1px solid #b6ae9f;background:{bg};color:{ink};border-radius:14px}}
.zoom button[aria-pressed=true]{{background:{ink};color:{bg}}}
.foot{{display:grid;grid-template-columns:1fr 1fr;gap:40px;font-size:15px;line-height:1.55;padding:20px 0 40px;border-top:1px solid #d8d1c4;margin-top:16px}}
.foot p{{margin:0 0 8px}}.foot a{{color:{ink}}}"""
    body = f"""<div class="root">
{note_band(o)}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas<small>working name</small></span><span class="sp"></span>
    <label class="find">{ICON_SEARCH}<input type="text" placeholder="Find a phrase or a title" aria-label="Find a phrase or a title"></label></header>
  <p class="lede">The words people use about AI products, interfaces and design, laid out by meaning. Each phrase sits where its talks, papers and posts sit. Bigger means more works. {NEAR}</p>
  <div class="key"><span><b>bold red</b>: share rose 1.6 times or more, {e(s('window_rec'))} against the year before</span><span><i>blue italic</i>: fell to 0.62 times or less</span><span>small capitals: the 14 regions (a draft)</span></div>
  <div class="zoom"><span>Zoom</span><button type="button" aria-pressed="true">Phrases</button><button type="button" aria-pressed="false">Finer phrases</button><button type="button" aria-pressed="false">Works</button></div>
  <img src="img/04-wordmap.png" alt="A map made of phrases: each two- or three-word phrase set at the median position of its works, sized by count and coloured by change" style="width:100%;height:auto;display:block">
  <footer class="foot">
    <div><p>{s('phrases_multi')} phrases of two or three words are kept from {s('items')} items; the ones on show are the biggest that fit without overlap. Zoom in and finer phrases appear, then the works themselves as dots.</p></div>
    <div><p>Phrases come from code (noun chunks, merged by rules), not from a model. Regions are a written draft with a model's membership. <a href="#method">Method</a></p>{credits(mut, ink)}</div>
  </footer>
</div>
</div>"""
    return board("The Words Map", css, body, fontlink=fonts("Noto+Serif:ital,wght@0,400;0,700;1,400", "Noto+Sans:wght@400;600"))


# ================================================================== 05 Flipbook
def b05():
    o = OPT["05"]; bg = "#ffffff"; ink = "#151719"; mut = "#53575c"
    qs = v("quarters")
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Ubuntu Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:24px;padding:18px 0;border-bottom:1px solid #dfe1e4}}
.brand{{font-weight:700;font-size:19px}}.brand small{{font-weight:400;font-size:12px;color:{mut};margin-left:8px}}.sp{{flex:1}}
.seg{{display:flex;border:1px solid #b8bcc2;border-radius:4px;overflow:hidden}}.seg button{{font:inherit;font-size:13px;padding:6px 12px;border:0;background:{bg};color:{ink}}}
.seg button[aria-pressed=true]{{background:{ink};color:{bg}}}
h1{{font-size:34px;margin:24px 0 8px;line-height:1.2}}
.dek{{font-size:17px;line-height:1.5;color:#33373c;max-width:920px;margin:0 0 20px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:26px 22px}}
.q figure{{margin:0}}.q img{{width:100%;height:auto;display:block;border:1px solid #e3e5e8}}
.q h2{{font-size:15px;margin:8px 0 2px;display:flex;justify-content:space-between}}.q h2 span{{font-weight:400;color:{mut};font-size:13px}}
.q p{{font-size:13px;line-height:1.45;color:#33373c;margin:0}}
.heat{{width:100%;border-collapse:collapse;font-size:13px;margin-top:8px}}
.heat th{{font-weight:600;text-align:right;padding:4px 6px;color:{mut};font-size:12px}}.heat th:first-child{{text-align:left}}
.heat td{{padding:5px 6px;text-align:right;font-variant-numeric:tabular-nums;border-top:1px solid #fff}}.heat td:first-child{{text-align:left;color:{ink}}}
h3{{font-size:13px;letter-spacing:.05em;text-transform:uppercase;margin:34px 0 4px}}
.foot{{border-top:1px solid #dfe1e4;margin-top:26px;padding:14px 0 40px;font-size:14px;line-height:1.55;color:#33373c}}.foot a{{color:{ink}}}"""
    cells = []
    for j, q in enumerate(qs):
        cells.append(f'<div class="q"><figure><img src="img/05-q{j + 1}.png" alt="Where the works of {e(q["q"])} sit on the map"></figure>'
                     f'<h2>{e(q["q"])}{" (Oct and Nov)" if j == 7 else ""} <span>{q["n_s"]} works</span></h2><p>Set apart by: {e(", ".join(q["phrases"]))}</p></div>')
    rq = v("region_quarter")
    mx = max(max(r) for r in rq)
    trs = []
    for r in sorted(range(len(REG)), key=lambda r: -REG[r]["n_top"]):
        tds = []
        for q in range(8):
            val = rq[r][q]
            t = 0.92 - 0.78 * (val / mx)
            cbg = tint("#24557c", "#ffffff", t)
            col = "#ffffff" if contrast("#ffffff", cbg) >= 4.5 else ink
            tds.append(f'<td style="background:{cbg};color:{col}">{v("region_quarter_s")[r][q]}</td>')
        trs.append(f'<tr><td>{e(REG[r]["name"])}</td>{"".join(tds)}</tr>')
    hdr = "".join(f"<th>{e(q['q'])}</th>" for q in qs)
    body = f"""<div class="root">
{note_band(o)}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas<small>working name</small></span><span class="sp"></span>
    {find(ink, "#b8bcc2", "#ffffff")}<div class="seg" role="group" aria-label="Step"><button type="button" aria-pressed="true">Quarters</button><button type="button" aria-pressed="false">Months</button></div></header>
  <h1>The same map, eight times.</h1>
  <p class="dek">Each panel is one quarter. Dark ground is where that quarter's works sat, as a share of the quarter, so a small quarter and a big one read the same way. Click a panel to open it full size with its works. {NEAR}</p>
  <div class="grid">{''.join(cells)}</div>
  <h3>Each region's share of the quarter, pooled</h3>
  <table class="heat"><tr><th>Region (draft)</th>{hdr}</tr>{''.join(trs)}</table>
  <footer class="foot">Quarters hold events of different sizes: an AI Engineer conference, a CHI or UIST proceedings, a YC batch. That is why the quarters differ in size; shares, not counts, are compared. 2026 Q4 holds October and November only. <a href="#method">Method</a>{credits(mut, ink)}</footer>
</div>
</div>"""
    return board("Eight Quarters", css, body, fontlink=fonts("Ubuntu+Sans:wght@400;600;700"))


# ================================================================== 06 Tiles
def b06():
    o = OPT["06"]; bg = "#f7f7f5"; ink = "#141412"; mut = "#55544f"
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Ubuntu Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:24px;padding:18px 0}}
.brand{{font-weight:700;font-size:20px}}.brand small{{font-weight:400;font-size:12px;color:{mut};margin-left:8px}}.sp{{flex:1}}
.nav{{display:flex;gap:18px;font-size:14px}}.nav a{{color:{ink}}}
h1{{font-size:36px;margin:10px 0 6px;line-height:1.15;max-width:1000px}}
.dek{{font-size:17px;line-height:1.5;color:#33322e;max-width:900px;margin:0 0 18px}}
.g{{display:grid;grid-template-columns:1fr 300px;gap:30px}}
.side h2{{font-size:13px;letter-spacing:.05em;text-transform:uppercase;margin:0 0 8px}}
.chips{{list-style:none;margin:0;padding:0}}.chips li{{display:flex;align-items:center;gap:8px;font-size:14px;padding:4px 0}}
.chips i{{width:14px;height:14px;display:block;clip-path:polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%)}}
.tile{{background:#fff;border:1px solid #dcdcd6;padding:14px 16px;margin-top:18px}}
.tile p{{margin:0 0 6px;font-size:14px;line-height:1.45}}.tile .k{{font-size:12px;color:{mut};letter-spacing:.05em;text-transform:uppercase}}
.perf{{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin:24px 0 0;border-top:1px solid #d6d6d0;padding-top:14px}}
.perf b{{font-size:24px;display:block}}.perf span{{font-size:13px;color:{mut}}}
.foot{{padding:20px 0 40px;font-size:14px;line-height:1.55;color:#33322e}}.foot a{{color:{ink}}}"""
    chips = "".join(f'<li><i style="background:{tint(r["colour"], "#ffffff", 0.12)}"></i>{e(r["name"])}</li>' for r in sorted(REG, key=lambda r: -r["n_top"]))
    r = REG[7]
    body = f"""<div class="root">
{note_band(o)}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas<small>working name</small></span><span class="sp"></span>
    <nav class="nav" aria-label="Sections"><a href="#map">Map</a><a href="#method">Method</a><a href="#data">Data</a></nav>{find(ink, "#bdbdb6", "#ffffff")}</header>
  <h1>{s('works')} works about AI products and design, in {s('tiles_n')} neighbourhoods.</h1>
  <p class="dek">Every tile holds at least ten works that sit close in meaning. Its colour is the region most of them belong to; a pale tile is a mixed one. Tap a tile to read what is in it. {NEAR}</p>
  <div class="g">
    <img src="img/06-tiles.png" alt="A hexagon tile map: {s('tiles_n')} tiles coloured by the region most of their works belong to, paler where mixed, with region names" style="width:100%;height:auto;display:block">
    <aside class="side">
      <h2>Regions (draft names)</h2><ul class="chips">{chips}</ul>
      <div class="tile"><p class="k">Selected tile</p><p><b>{e(r['name'])}</b></p><p>Phrases here: {e(', '.join(p for p, _ in r['phrases'][:3]))}</p><p><a href="#tile">See its works</a></p></div>
    </aside>
  </div>
  <div class="perf"><div><b>{s('tiles_n')}</b><span>tiles sent first, instead of every dot</span></div><div><b>{s('works')}</b><span>works, loaded one tile at a time</span></div><div><b>{s('tiles_phone_n')}</b><span>tiles on a phone, where the map turns to portrait</span></div></div>
  <footer class="foot" id="method">Tiles are hexagons laid over the map of meaning; a tile with fewer than ten works is left out of the picture but its works stay in search and in the data. <a href="#method">Method</a>{credits(mut, ink)}</footer>
</div>
</div>"""
    return board("Neighbourhoods", css, body, fontlink=fonts("Ubuntu+Sans:wght@400;600;700"))


def b06p():
    o = OPT["06"]; bg = "#f7f7f5"; ink = "#141412"; mut = "#55544f"
    css = f"""
.root{{background:{bg};color:{ink};font-family:'Ubuntu Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{padding:0 16px}}
.top{{display:flex;align-items:center;justify-content:space-between;padding:14px 0}}
.brand{{font-weight:700;font-size:17px}}
.top button{{font:inherit;font-size:14px;border:1px solid #bdbdb6;background:#fff;color:{ink};padding:6px 10px;border-radius:4px;display:flex;align-items:center;gap:6px}}
h1{{font-size:24px;line-height:1.2;margin:4px 0 6px}}.dek{{font-size:15px;line-height:1.45;margin:0 0 12px;color:#33322e}}
.note{{font-size:12px;color:{mut};margin:8px 0 14px}}
.rl{{list-style:none;margin:0;padding:0}}.rl li{{display:flex;justify-content:space-between;padding:10px 0;border-bottom:1px solid #dcdcd6;font-size:15px}}.rl span{{color:{mut};font-size:13px}}
.pn{{font-size:12px;letter-spacing:.05em;text-transform:uppercase;color:{mut};margin:0;padding:8px 16px;background:#e9e9e4}}"""
    rl = "".join(f'<li><a href="#r" style="color:{ink}">{e(r["name"])}</a><span>{r["n_top_s"]}</span></li>' for r in sorted(REG, key=lambda r: -r["n_top"])[:6])
    body = f"""<div class="root">
<p class="pn">Option 06 on a phone, 390 px</p>
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas</span><button type="button">{ICON_SEARCH}<span>Find</span></button></header>
  <h1>{s('works')} works in {s('tiles_phone_n')} neighbourhoods</h1>
  <p class="dek">The map turns to portrait so it scrolls with your thumb. Tap a tile to read it.</p>
  <img src="img/06-tiles-phone.png" alt="The tile map turned to portrait for a phone" style="width:100%;height:auto;display:block">
  <p class="note">Same tiles as on a laptop, turned a quarter.</p>
  <ul class="rl">{rl}</ul>
</div>
</div>"""
    return board("Neighbourhoods, phone", css, body, w=390, h=1200, fontlink=fonts("Ubuntu+Sans:wght@400;600;700"))


# ================================================================== 07 Guidebook
def b07():
    o = OPT["07"]; bg = "#fdfcf9"; ink = "#1d2a33"; mut = "#55606a"
    order = sorted(range(len(REG)), key=lambda r: -REG[r]["n_top"])
    sh = v("start_here")
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:24px;padding:18px 0;border-bottom:1px solid #d9dde0}}
.brand{{font-family:'Noto Serif',Georgia,serif;font-weight:700;font-size:21px}}.brand small{{font-family:'Noto Sans',sans-serif;font-weight:400;font-size:12px;color:{mut};margin-left:8px}}.sp{{flex:1}}
.nav{{display:flex;gap:18px;font-size:14px}}.nav a{{color:{ink}}}
h1{{font-family:'Noto Serif',Georgia,serif;font-size:34px;font-weight:700;margin:24px 0 6px;line-height:1.2}}
.dek{{font-family:'Noto Serif',Georgia,serif;font-size:18px;line-height:1.5;color:#2d3a43;max-width:900px;margin:0 0 18px}}
.key{{list-style:none;margin:22px 0 0;padding:0;display:grid;grid-template-columns:1fr 1fr;column-gap:40px}}
.key li{{display:grid;grid-template-columns:30px 1fr;gap:12px;padding:12px 0;border-bottom:1px solid #e2e5e8}}
.pin{{width:26px;height:26px;border-radius:50%;background:{ink};color:#fff;font-size:13px;font-weight:700;display:flex;align-items:center;justify-content:center}}
.key h2{{font-size:16px;margin:2px 0 4px}}.key h2 span{{font-weight:400;color:{mut};font-size:13px;margin-left:6px}}
.key p{{margin:0;font-size:14px;line-height:1.45}}.key p.s{{font-size:12px;color:{mut};margin-top:2px}}
.key a{{color:{ink}}}
.foot{{border-top:1px solid #d9dde0;margin-top:24px;padding:14px 0 40px;font-size:14px;line-height:1.55;color:#2d3a43}}.foot a{{color:{ink}}}"""
    lis = []
    for j, r in enumerate(order):
        it = sh[r]
        sig = f", {it['signal']}" if it["signal"] else ""
        lis.append(f'<li><span class="pin">{j + 1}</span><div><h2>{e(REG[r]["name"])} <span>{REG[r]["n_top_s"]} works</span></h2>'
                   f'<p>Start with <a href="{e(it["url"])}">{e(it["title"])}</a></p><p class="s">{e(it["source"])}, {e(it["date"])}{e(sig)}</p></div></li>')
    body = f"""<div class="root">
{note_band(o)}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas<small>working name</small></span><span class="sp"></span>
    <nav class="nav" aria-label="Sections"><a href="#map">Map</a><a href="#reading">Reading lists</a><a href="#method">Method</a></nav>{find(ink, "#c9d0d6", "#ffffff")}</header>
  <h1>Fourteen places to start reading about AI products, interfaces and design.</h1>
  <p class="dek">The map holds {s('works')} talks, papers, stories, companies and episodes. Each pin is a region; each comes with the one work that sits most squarely inside it. Open a region for a reading list, one work per source. {NEAR}</p>
  <img src="img/07-guidebook.png" alt="The map in pale region colours with 14 numbered pins" style="width:100%;height:auto;display:block">
  <ol class="key" id="reading">{''.join(lis)}</ol>
  <footer class="foot" id="method">"Most squarely inside" means the highest probability for that region in the model's reading, then the first source in a fixed order. Region names are a draft. <a href="#method">How regions are made</a>{credits(mut, ink)}</footer>
</div>
</div>"""
    return board("Start Here", css, body, fontlink=fonts("Noto+Serif:wght@400;700", "Noto+Sans:wght@400;600;700"))


def b07r():
    o = OPT["07"]; bg = "#fdfcf9"; ink = "#1d2a33"; mut = "#55606a"
    r = REG[7]
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Sans',system-ui,sans-serif;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:24px;padding:18px 0;border-bottom:1px solid #d9dde0}}
.brand{{font-family:'Noto Serif',Georgia,serif;font-weight:700;font-size:21px}}.back{{display:inline-flex;gap:6px;align-items:center;font-size:14px;color:{ink}}}
.g{{display:grid;grid-template-columns:400px 1fr;gap:48px;margin-top:24px}}
h1{{font-family:'Noto Serif',Georgia,serif;font-size:36px;margin:0 0 8px}}
.dek{{font-family:'Noto Serif',Georgia,serif;font-size:17px;line-height:1.5;margin:0 0 8px}}
.st{{font-size:14px;color:{mut};margin:8px 0 0;line-height:1.5}}
h2{{font-size:13px;letter-spacing:.05em;text-transform:uppercase;margin:24px 0 6px}}
ol,ul{{margin:0;padding:0;list-style:none}}
.rd li{{display:grid;grid-template-columns:150px 1fr;gap:16px;padding:12px 0;border-bottom:1px solid #e2e5e8}}
.rd .k{{font-size:13px;color:{mut}}}.rd a{{color:{ink};font-family:'Noto Serif',Georgia,serif;font-size:17px;line-height:1.35}}
.rd .m{{display:block;font-size:13px;color:{mut};margin-top:3px}}
.ph li{{display:inline-block;margin:0 8px 8px 0;padding:4px 10px;border:1px solid #c9d0d6;border-radius:14px;font-size:14px}}"""
    rows = "".join(f'<li><span class="k">{e(it["stream"])}</span><div><a href="{e(it["url"])}">{e(it["title"])}</a>'
                   f'<span class="m">{e(it["source"])}, {e(it["date"])}{(", " + e(it["signal"])) if it["signal"] else ""}, membership {it["p_s"]}</span></div></li>'
                   for it in v("design_reading"))
    edge = "".join(f'<li><span class="k">also {e(it["other"])}</span><div><a href="{e(it["url"])}">{e(it["title"])}</a>'
                   f'<span class="m">{e(it["source"])}, {e(it["date"])}, here {it["p_s"]}, there {it["q_s"]}</span></div></li>'
                   for it in v("design_edge"))
    ph = "".join(f"<li>{e(p)}</li>" for p, _ in r["phrases"])
    body = f"""<div class="root">
{note_band(o, ': one region as a reading list')}
<div class="wrap">
  <header class="top"><span class="brand">AI Discourse Atlas</span><a class="back" href="#map">{ICON_BACK}<span>All fourteen regions</span></a></header>
  <div class="g">
    <div>
      <img src="img/07-guidebook-locator.png" alt="Locator map with the region's works marked" style="width:100%;height:auto;display:block;border:1px solid #e2e5e8">
      <p class="st">{r['n_top_s']} works on top, {r['clear_s']} of them clearly here. Share of all works {r['base_s']} in {e(s('window_base'))}, {r['rec_s']} in {e(s('window_rec'))}.</p>
      <h2>Phrases that set it apart</h2><ul class="ph">{ph}</ul>
    </div>
    <div>
      <h1>{e(r['name'])}</h1>
      <p class="dek">{e(r['desc'])}</p>
      <h2>Read first, one per source</h2><ol class="rd">{rows}</ol>
      <h2>At its edge, works that also belong elsewhere</h2><ul class="rd">{edge}</ul>
    </div>
  </div>
</div>
</div>"""
    return board("Start Here, a reading list", css, body, fontlink=fonts("Noto+Serif:wght@400;700", "Noto+Sans:wght@400;600;700"))


# ================================================================== 08 Field Guide
def essay_parts():
    ri, fa, tg = v("rising"), v("falling"), v("ca_together")
    up = sorted(REG, key=lambda r: -r["ratio"])
    dn = sorted(REG, key=lambda r: r["ratio"])
    return [
        ("The field", "08-fig-field.png", "The whole map, coloured by region",
         f"These are {s('works')} talks, papers, Hacker News stories, YC companies and podcast episodes from January 2025 to November 2026, laid out so that works about similar things sit near each other. The colours are fourteen regions written down in plain words (a draft); a model then read every work and said how much it belongs to each."),
        ("What grew", "08-fig-slopes.png", "Slope chart of each region's share, before and after",
         f"In the last six months {up[0]['name']} went from {up[0]['base_s']} to {up[0]['rec_s']} of the conversation, and {up[1]['name']} from {up[1]['base_s']} to {up[1]['rec_s']}. {dn[0]['name']} fell from {dn[0]['base_s']} to {dn[0]['rec_s']}."),
        ("Moving together", "08-fig-together.png", "Monthly share lines of five agent phrases",
         f"Phrases rise in groups. Coding agents ({s('ca_works')} works) moves with {tg[0]['p']} (r = {tg[0]['r_s']}) and {tg[3]['p']} (r = {tg[3]['r_s']}). {ri[0]['p'].capitalize()}, the fastest riser, grew {ri[0]['ratio_s']} in share."),
        ("Where the map is unsure", "08-fig-unsure.png", "Map with the works that have no clear home in black",
         f"{s('band_nohome_all')} works ({s('band_nohome_all_pct')}) fit no region well. The phrases that set them apart are {v('nohome_phrases')[0]}, {v('nohome_phrases')[1]} and {v('nohome_phrases')[2]}: perhaps regions the next codebook needs."),
    ]


def b08():
    o = OPT["08"]; bg = "#fffdf8"; ink = "#1f1d1a"; mut = "#5a564f"
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Noto Serif',Georgia,serif;min-height:100%}}
.top{{max-width:1360px;margin:0 auto;padding:18px 40px;display:flex;align-items:center;gap:20px;font-family:'Noto Sans',sans-serif;font-size:14px}}
.brand{{font-weight:700}}.brand small{{font-weight:400;font-size:12px;color:{mut};margin-left:8px}}.sp{{flex:1}}.top a{{color:{ink}}}
.col{{max-width:720px;margin:0 auto;padding:0 40px}}
.kick{{font-family:'Noto Sans',sans-serif;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:{mut};margin:40px 0 10px}}
h1{{font-size:46px;line-height:1.12;margin:0 0 16px;font-weight:700}}
.dek{{font-size:21px;line-height:1.5;color:#3a3732;margin:0 0 10px}}
.by{{font-family:'Noto Sans',sans-serif;font-size:13px;color:{mut};margin:0 0 30px}}
h2{{font-size:26px;margin:48px 0 10px}}
p.b{{font-size:19px;line-height:1.65;margin:0 0 18px}}
.fig{{max-width:1000px;margin:8px auto 6px;padding:0 40px}}.fig img{{width:100%;height:auto;display:block}}
.cap{{max-width:1000px;margin:0 auto 10px;padding:0 40px;font-family:'Noto Sans',sans-serif;font-size:13px;color:{mut}}}
.open{{display:flex;justify-content:center;margin:46px 0 20px}}
.open a{{font-family:'Noto Sans',sans-serif;font-size:17px;display:inline-flex;align-items:center;gap:10px;padding:14px 22px;background:{ink};color:{bg};text-decoration:none;border-radius:4px}}
.foot{{max-width:720px;margin:0 auto;padding:20px 40px 50px;font-family:'Noto Sans',sans-serif;font-size:14px;line-height:1.55;color:#3a3732;border-top:1px solid #ddd6c8}}.foot a{{color:{ink}}}"""
    secs = []
    for j, (h, img, alt, txt) in enumerate(essay_parts()):
        secs.append(f'<div class="col"><h2>{j + 1}. {e(h)}</h2><p class="b">{e(txt)}</p></div>'
                    f'<figure class="fig" style="margin-top:0"><img src="img/{img}" alt="{e(alt)}"></figure>')
    body = f"""<div class="root">
{note_band(o)}
<header class="top"><span class="brand">AI Discourse Atlas<small>working name</small></span><span class="sp"></span>{find(ink, "#cdc5b6", "#ffffff", 240)}<a href="#map">Skip to the map</a></header>
<div class="col">
  <p class="kick">A field guide, December 2026</p>
  <h1>What builders and researchers said about AI products, in one map</h1>
  <p class="dek">Four things the map shows, each one a view you can open and change. Then the whole map is yours.</p>
  <p class="by">Peter Kun. Data and code are open; every number below is computed from them.</p>
</div>
{''.join(secs)}
<div class="open"><a href="#map"><span>Open the whole map</span>{ICON_ARROW}</a></div>
<footer class="foot">Sources: AI Engineer talks, Config and Hatch, six HCI venues, arXiv cs.HC, Hacker News stories with {s('hn_min_points')} or more points, YC companies and five podcasts. Shares are pooled so that arXiv and Hacker News count as {s('pool_cap')} works each. On every map, near means similar in meaning and the axes mean nothing. <a href="#method">Method</a>{credits(mut, ink)}</footer>
</div>"""
    return board("Field Guide", css, body, fontlink=fonts("Noto+Serif:wght@400;700", "Noto+Sans:wght@400;600;700"))


def b08p():
    bg = "#fffdf8"; ink = "#1f1d1a"; mut = "#5a564f"
    css = f"""
.root{{background:{bg};color:{ink};font-family:'Noto Serif',Georgia,serif;min-height:100%}}
.pn{{font-family:'Noto Sans',sans-serif;font-size:12px;letter-spacing:.05em;text-transform:uppercase;color:{mut};margin:0;padding:8px 16px;background:#efe9dc}}
.col{{padding:0 16px}}
.top{{display:flex;justify-content:space-between;align-items:center;padding:14px 0;font-family:'Noto Sans',sans-serif;font-size:14px}}.top a{{color:{ink}}}
h1{{font-size:28px;line-height:1.15;margin:8px 0 10px}}
.dek{{font-size:17px;line-height:1.5;margin:0 0 16px;color:#3a3732}}
h2{{font-size:21px;margin:26px 0 8px}}
p.b{{font-size:17px;line-height:1.6;margin:0 0 12px}}
img{{width:100%;height:auto;display:block}}
.open{{margin:26px 0 30px}}.open a{{font-family:'Noto Sans',sans-serif;font-size:16px;display:flex;justify-content:center;align-items:center;gap:8px;padding:14px;background:{ink};color:{bg};text-decoration:none;border-radius:4px}}"""
    parts = essay_parts()[:2]
    secs = "".join(f'<h2>{j + 1}. {e(h)}</h2><p class="b">{e(t)}</p><img src="img/{img}" alt="{e(alt)}">' for j, (h, img, alt, t) in enumerate(parts))
    body = f"""<div class="root">
<p class="pn">Option 08 on a phone, 390 px</p>
<div class="col">
  <header class="top"><b>AI Discourse Atlas</b><a href="#map">Map</a></header>
  <h1>What builders and researchers said about AI products, in one map</h1>
  <p class="dek">Four things the map shows. Each figure is a still on a phone; on a laptop it opens as a live view.</p>
  {secs}
  <div class="open"><a href="#map"><span>Open the map</span>{ICON_ARROW}</a></div>
</div>
</div>"""
    return board("Field Guide, phone", css, body, w=390, h=1600, fontlink=fonts("Noto+Serif:wght@400;700", "Noto+Sans:wght@400;600"))


# ================================================================== 09 Console
def b09(query=False):
    o = OPT["09"]; bg = "#101315"; ink = "#e3e6e8"; mut = "#a7aeb4"; line = "#2b3136"
    SC = ["#f08a4b", "#5fb0d6", "#9fb8d4", "#f2c14e", "#b494e0", "#7fc490"]
    css = DN_CSS + f"""
.root{{background:{bg};color:{ink};font-family:'Ubuntu Sans Mono',ui-monospace,monospace;min-height:100%}}
.wrap{{max-width:1360px;margin:0 auto;padding:0 40px}}
.top{{display:flex;align-items:center;gap:20px;padding:16px 0;border-bottom:1px solid {line};font-size:14px}}
.brand{{font-weight:700;font-size:16px}}.brand small{{font-weight:400;font-size:12px;color:{mut};margin-left:8px}}.sp{{flex:1}}.top a{{color:{ink}}}
.q{{display:flex;align-items:center;gap:10px;border:1px solid #4a535a;background:#171b1e;padding:10px 14px;margin:18px 0 8px;font-size:17px}}
.q span.p{{color:{mut}}}.q input{{flex:1;background:transparent;border:0;color:{ink};font:inherit;outline-offset:3px}}
.q kbd{{font:inherit;font-size:12px;color:{mut};border:1px solid #4a535a;padding:1px 6px;border-radius:3px}}
.hint{{font-size:13px;color:{mut};margin:0 0 14px}}.hint code{{color:{ink}}}
.g{{display:grid;grid-template-columns:{'860px' if query else '1000px'} 1fr;gap:28px}}
h2{{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:{mut};margin:0 0 8px;font-weight:400}}
table{{width:100%;border-collapse:collapse;font-size:14px}}td{{padding:5px 0;border-bottom:1px solid {line}}}td.v{{text-align:right}}
.sw{{display:inline-block;width:9px;height:9px;margin-right:8px;border-radius:50%}}
.res{{margin-top:22px}}.res table td{{padding:7px 8px 7px 0;font-size:14px;vertical-align:top}}.res a{{color:{ink}}}
.res td.m{{color:{mut};white-space:nowrap}}
.status{{display:flex;gap:26px;border-top:1px solid {line};margin-top:22px;padding:10px 0 6px;font-size:13px;color:{mut}}}
.status b{{color:{ink};font-weight:400}}"""
    if not query:
        qtxt = 'phrase:"coding agents"'
        n = s("ca_works"); pre = "ca_"
        items = v("ca_items")
        img, bars = "09-console.png", "09-console-bars.png"
        regline = ""
    else:
        qtxt = 'phrase:"design systems" sort:new'
        n = s("ds_works"); pre = "ds_"
        items = v("ds_items")
        img, bars = "09-console-query.png", "09-console-query-bars.png"
        regline = "".join(f'<tr><td>{e(r["name"])}</td><td class="v">{r["n_s"]}</td></tr>' for r in v("ds_regions"))
    src = "".join(f'<tr><td><span class="sw" style="background:{SC[k]}"></span>{STREAMS[k]}</td><td class="v">{s(pre + SKEYS[k])}</td></tr>' for k in range(6))
    res = "".join(f'<tr><td><a href="{e(it["url"])}">{e(it["title"])}</a></td><td class="m">{e(it["source"])}</td><td class="m">{e(it["date"])}</td><td class="m">{e(it["signal"])}</td></tr>' for it in items)
    side_extra = f'<h2 style="margin-top:20px">Region on top (draft)</h2><table>{regline}</table>' if query else ""
    body = f"""<div class="root">
{note_band(o, ': a second query' if query else '')}
<div class="wrap">
  <header class="top"><span class="brand">ai-discourse-atlas<small>working name</small></span><span class="sp"></span><a href="#method">method</a><a href="#data">data</a><a href="#api">api</a></header>
  <label class="q">{ICON_SEARCH}<span class="p">&gt;</span><input type="text" value='{e(qtxt)}' aria-label="Query"><kbd>/</kbd></label>
  <p class="hint">{n} works. Try <code>source:uist</code>, <code>region:design</code>, <code>after:2026-06</code>, <code>near:"agent harness"</code>. The address is the query. {NEAR}</p>
  <div class="g">
    <div><img src="img/{img}" alt="Dark map, works of the query lit in source colours, the rest dim" style="width:100%;height:auto;display:block">
      <img src="img/{bars}" alt="Works of the query per month, stacked by source" style="width:100%;height:auto;display:block;margin-top:10px"></div>
    <div><h2>By source</h2><table>{src}</table>{side_extra}</div>
  </div>
  <div class="res"><h2>{'Newest first' if query else 'By signal: views, citations, points'}</h2><table>{res}</table></div>
  <div class="status"><span>today's page: <b>{s('page_mb')}</b>, <b>{s('live_transfer')}</b> over the wire on a first visit</span><span>layout shift today <b>{s('live_cls')}</b></span><span>target: map in one round trip, works fetched per query</span></div>
  <div style="padding:0 0 30px">{credits(mut, ink)}</div>
</div>
</div>"""
    return board("Console" if not query else "Console, a query", css, body, fontlink=fonts("Ubuntu+Sans+Mono:wght@400;700", "Noto+Sans:wght@400;600"))


# ================================================================== Main: the design space
def main_board():
    bg = "#f6f4ef"; ink = "#1d1c1a"; mut = "#57534c"
    dims = OPT["_dims"]; layers = OPT["_layers"]; bar = OPT["_bar"]
    opts = [OPT[f"{k:02d}"] for k in range(1, 10)]
    css = f"""
.root{{background:{bg};color:{ink};font-family:'Noto Sans',system-ui,sans-serif;width:2400px;padding:48px 56px 60px;box-sizing:border-box}}
h1{{font-family:'Noto Serif',Georgia,serif;font-size:44px;margin:0 0 8px}}
.dek{{font-size:18px;line-height:1.5;max-width:1500px;margin:0 0 6px;color:#33312d}}
.q{{font-family:'Noto Serif',Georgia,serif;font-size:17px;font-style:italic;max-width:1500px;margin:10px 0 0;color:#33312d}}
.row{{display:grid;grid-template-columns:1.2fr 1fr;gap:56px;margin-top:36px}}
h2{{font-size:13px;letter-spacing:.07em;text-transform:uppercase;margin:0 0 14px;color:{ink}}}
.layers{{display:flex;align-items:stretch;gap:0}}
.ly{{flex:1;background:#fff;border:1px solid #cfc9bd;padding:14px 16px;border-radius:4px}}
.ly h3{{font-size:16px;margin:0 0 4px}}.ly .u{{font-size:12px;color:{mut};margin:0 0 8px}}.ly p{{font-size:14px;line-height:1.45;margin:0}}
.ar{{display:flex;align-items:center;padding:0 8px;color:{mut}}}
.cross{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:12px}}
.cx{{border:1px dashed #a9a294;padding:10px 12px;border-radius:4px;font-size:13px;line-height:1.4;background:{bg}}}.cx b{{display:block;font-size:14px;margin-bottom:2px}}
.bar{{list-style:none;margin:0;padding:0;counter-reset:b}}
.bar li{{display:grid;grid-template-columns:28px 1fr;gap:8px;padding:7px 0;border-bottom:1px solid #ddd7cb;font-size:14px;line-height:1.45}}
.bar li span.k{{font-weight:700;color:{mut}}}
table.m{{width:100%;border-collapse:collapse;margin-top:40px;table-layout:fixed}}
table.m th,table.m td{{border-bottom:1px solid #d6d0c3;padding:10px 10px;vertical-align:top;text-align:left;font-size:13px;line-height:1.4}}
table.m th{{font-size:14px;background:#fff}}
table.m th.d{{width:200px;background:{bg}}}
table.m td.d{{font-weight:700;font-size:13px}}table.m td.d span{{display:block;font-weight:400;color:{mut};font-size:12px;margin-top:2px}}
table.m th .nn{{display:block;font-size:12px;color:{mut};font-weight:400}}
table.m th .id{{display:block;font-weight:400;font-size:13px;color:#33312d;margin-top:4px}}
table.m tr.lead td,table.m th.lead{{background:#fff8e6}}
.tag{{display:inline-block;font-size:12px;padding:1px 7px;border-radius:9px;background:{ink};color:#fff;margin-left:6px;vertical-align:1px}}
.foot{{margin-top:22px;font-size:13px;color:{mut};line-height:1.5}}"""
    lay = []
    for j, l in enumerate(layers["main"]):
        lay.append(f'<div class="ly"><h3>{e(l["name"])}</h3><p class="u">{e(l["unit"])}</p><p>{e(l["asks"])}</p></div>')
        if j < len(layers["main"]) - 1:
            lay.append(f'<div class="ar">{ICON_ARROW}</div>')
    cross = "".join(f'<div class="cx"><b>{e(c["name"])}</b>{e(c["asks"])}</div>' for c in layers["cross"])
    barl = "".join(f'<li><span class="k">{e(b["id"])}</span><span>{e(b["text"])}</span></li>' for b in bar)
    lead, ru = OPT["_lead"], OPT["_runner"]
    ths = "".join(f'<th class="{"lead" if o["nn"] == lead else ""}"><span class="nn">{o["nn"]}{"<span class=\"tag\">lead</span>" if o["nn"] == lead else ("<span class=\"tag\" style=\"background:#6b665d\">runner-up</span>" if o["nn"] == ru else "")}</span>{e(o["name"])}<span class="id">{e(o["idea"])}</span></th>' for o in opts)
    trs = []
    for d in dims:
        tds = "".join(f'<td>{e(o["pos"][d["id"]])}</td>' for o in opts)
        trs.append(f'<tr><td class="d">{e(d["id"])} {e(d["name"])}<span>{e(d["range"])}</span></td>{tds}</tr>')
    for key, lab in [("hn_meets", "Meets the HN bar by"), ("hn_risk", "Risks failing on"), ("effort", "Effort"), ("keeps", "Keeps from today"), ("drops", "Drops")]:
        tds = "".join(f'<td>{e(o[key])}</td>' for o in opts)
        trs.append(f'<tr><td class="d">{e(lab)}</td>{tds}</tr>')
    body = f"""<div class="root">
  <h1>AI Discourse Atlas: design round 2</h1>
  <p class="dek">Nine stances for the public atlas, each a full front page drawn on the real data ({s('works')} works, {s('regions')} draft regions, {s('months')} months). Read this board first: the dimensions as rows, the options as columns, the layers a visitor goes through, and the bar they are judged against. "AI Discourse Atlas" is a working name. Written by an agent on the night of 2 Dec 2026; nothing here is Peter's decision.</p>
  <p class="q">Peter, 2 Dec 2026: "my goal for this AI discourse atlas is now to make it to the level that it could go to hackernews front page. define what that means for quality and expectations and let's target it."</p>
  <div class="row">
    <section><h2>The layers a visitor goes down through</h2><div class="layers">{''.join(lay)}</div><div class="cross">{cross}</div></section>
    <section><h2>The HN bar, short form (research/hn-bar.md)</h2><ol class="bar">{barl}</ol></section>
  </div>
  <table class="m"><tr><th class="d">Dimension</th>{ths}</tr>{''.join(trs)}</table>
  <p class="foot">Lead pick and runner-up are an agent's, with reasons in design/round-2/options.md. Every number on these boards is computed by design/round-2/build_numbers.py and listed in numbers.json; every map is drawn by render.py from corpus/ and the codebook build (v1).</p>
</div>"""
    return board("Design Space", css, body, w=2400, h=2400, fontlink=fonts("Noto+Serif:ital,wght@0,400;0,700;1,400", "Noto+Sans:wght@400;600;700"))


# ------------------------------------------------------------------ write and lay out
BOARDS = [
    # file, builder, column (option index 0..8, or None for Main), row, w
    ("Main.dc.html", main_board, None, 0, 2400),
    ("01-plate.dc.html", b01, 0, 1, 1440), ("02-what-moved.dc.html", b02, 1, 1, 1440),
    ("03-sure-unsure.dc.html", b03, 2, 1, 1440), ("04-words-map.dc.html", b04, 3, 1, 1440),
    ("05-eight-quarters.dc.html", b05, 4, 1, 1440), ("06-neighbourhoods.dc.html", b06, 5, 1, 1440),
    ("07-start-here.dc.html", b07, 6, 1, 1440), ("08-field-guide.dc.html", b08, 7, 1, 1440),
    ("09-console.dc.html", b09, 8, 1, 1440),
    ("01-plate-region.dc.html", b01r, 0, 2, 1440), ("02-what-moved-phrase.dc.html", b02p, 1, 2, 1440),
    ("03-sure-unsure-border.dc.html", b03e, 2, 2, 1440), ("06-neighbourhoods-phone.dc.html", b06p, 5, 2, 390),
    ("07-start-here-region.dc.html", b07r, 6, 2, 1440), ("08-field-guide-phone.dc.html", b08p, 7, 2, 390),
    ("09-console-query.dc.html", lambda: b09(True), 8, 2, 1440),
]
PAGES = {f for f, _, c, _, w in BOARDS if c is not None and w == 1440}


def main():
    heights = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else {}
    for f, fn, c, row, w in BOARDS:
        txt = fn()
        if f in heights:
            txt = re.sub(r'"\$preview":\{"width":(\d+),"height":\d+\}', lambda m: f'"$preview":{{"width":{m.group(1)},"height":{int(heights[f])}}}', txt)
        (PROJ / f).write_text(txt)
    # layout: Main alone in row 0; options as columns in row 1; their second boards and phones under them in row 2
    COLW, GAPX, GAPY, TITLE = 1440, 80, 120, 300
    boards, order, notes = {}, [], {}
    rows_h = {}
    for f, _, c, row, w in BOARDS:
        h = int(heights.get(f, 2400 if f == "Main.dc.html" else (1400 if w == 390 else 1800)))
        rows_h[row] = max(rows_h.get(row, 0), h)
    y = {0: 0}
    y[1] = rows_h[0] + GAPY + TITLE
    y[2] = y[1] + rows_h[1] + GAPY + TITLE
    for f, _, c, row, w in BOARDS:
        h = int(heights.get(f, 2400 if f == "Main.dc.html" else (1400 if w == 390 else 1800)))
        x = 0 if c is None else c * (COLW + GAPX)
        if row == 2 and w == 390:
            x = c * (COLW + GAPX)
        ttl = re.search(r"<title>(.*?)</title>", (PROJ / f).read_text()).group(1)
        title = ttl if c is None else f"{f[:2]} {html.unescape(ttl)}"
        ent = {"x": x, "y": y[row], "w": w, "h": h, "title": title}
        if f in PAGES:
            ent["expand"] = "fill"
        boards[f] = ent
        order.append(f)
    roww = 9 * COLW + 8 * GAPX
    notes["row1"] = {"x": 0, "y": y[1] - TITLE, "text": "Nine front pages, one stance each (the page at 1440, as a visitor first sees it)", "kind": "title1", "maxW": roww}
    notes["row2"] = {"x": 0, "y": y[2] - TITLE, "text": "One layer opened, and the phone, under the option it belongs to", "kind": "title1", "maxW": roww}
    canvas = {"v": 3, "createdOnFiles": {"v": 1, "at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")},
              "title": "AI Discourse Atlas: design round", "launch": {"view": "canvas"}, "pages": [], "boards": boards,
              "order": order, "notes": notes, "designSystems": []}
    json.dump(canvas, open(PROJ / "canvas.json", "w"), indent=1)
    print("wrote", len(BOARDS), "boards")


if __name__ == "__main__":
    main()
