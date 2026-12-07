#!/usr/bin/env python3
"""Share images, 1200 x 630, one per place and one for the whole map. A place's card is drawn by code from the data, no
browser: every dot grey, the place's dots in the two group colours (researchers, AI builders), its name in Schibsted Grotesk,
one count. The home card is the map's first frame as the page draws it (paper, contours, phrases, region names), which
scripts/launch/poster.mjs took from the page into atlas-v4/og-map.webp, with the map's title beside it.

  .venv/bin/python scripts/launch/og.py [--out DIR] [--only c:11,home]

Reads atlas-v4/atlas.v1.json (positions, clusters, groups), atlas-v4/picks.v1.json (each place's works and research
share, as the page counts them) and atlas-v4/og-map.webp (scripts/launch/check_poster.mjs says when it is out of date). Writes DIR/<key>.<hash>.png (key: home, r<id>, c<id>; hash: 10 hex of the image, so a
changed image gets a new address and no network shows an old card) and DIR/index.json {place key: file name}, plus
"data": the first 16 hex of atlas.v1.json's sha256, so build_site.py can tell cards drawn from other data.
Default DIR: public-pages/og (git ignored; scripts/launch/build_site.py --plugins public-pages plugs it in).
Needs Pillow (its FreeType reads the woff2 fonts in atlas-v4/fonts/ and sets the variable weight).
"""
import argparse, hashlib, io, json, pathlib, sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[2]
V4 = ROOT / "atlas-v4"
W, H, SS = 1200, 630, 2            # the card, drawn at twice the size and scaled down
GROUND, INK, MUTED, GREY = "#EEEAE0", "#1E1E2E", "#5C5F77", (196, 190, 176)
SIDE = {"research": (136, 57, 239), "builders": (226, 88, 10)}   # --side-r, --side-b
MAP_BOX = (566, 30, 1170, 600)     # where the map sits on the card
TEXT_X, TEXT_W = 60, 470
SANS = V4 / "fonts" / "schibsted-grotesk-latin-wght-normal.woff2"
MONO = V4 / "fonts" / "spline-sans-mono-latin-wght-normal.woff2"


def font(path, size, weight):
    f = ImageFont.truetype(str(path), size * SS)
    f.set_variation_by_axes([weight])
    return f


def wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur] if cur else lines


def card(D, pts, lit, title, lines, eyebrow="Discourse Atlas", tag=None):
    """pts: [(x, y, side)] for every work; lit: the indices of the place's works (all of them for the whole map)."""
    im = Image.new("RGB", (W * SS, H * SS), GROUND)
    dr = ImageDraw.Draw(im)
    x0, y0, x1, y1 = MAP_BOX
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    s = min((x1 - x0) / (bx1 - bx0), (y1 - y0) / (by1 - by0))
    ox, oy = x0 + ((x1 - x0) - s * (bx1 - bx0)) / 2, y0 + ((y1 - y0) - s * (by1 - by0)) / 2
    at = lambda p: ((ox + s * (p[0] - bx0)) * SS, (oy + s * (p[1] - by0)) * SS)
    r0, r1 = 1.05 * SS, (1.9 if len(lit) < 5000 else 1.2) * SS   # the whole map: small dots, no colour field
    on = set(lit)
    for k, p in enumerate(pts):
        if k in on:
            continue
        x, y = at(p)
        dr.ellipse((x - r0, y - r0, x + r0, y + r0), fill=GREY)
    order = list(lit)
    if len(order) > 5000:   # the whole map: a fixed shuffle, so neither group is always on top (as the page draws it)
        r = 11
        for k in range(len(order) - 1, 0, -1):
            r = (r * 1103515245 + 12345) % 2147483648
            j = r % (k + 1)
            order[k], order[j] = order[j], order[k]
    for k in order:
        x, y = at(pts[k])
        dr.ellipse((x - r1, y - r1, x + r1, y + r1), fill=SIDE[pts[k][2]])
    # the words
    fe, fm = font(SANS, 19, 500), font(MONO, 17, 400)
    dr.text((TEXT_X * SS, 58 * SS), eyebrow, font=fe, fill=MUTED)
    size = 58
    while True:
        ft = font(SANS, size, 640)
        tl = wrap(dr, title, ft, TEXT_W * SS)
        if len(tl) <= 4 or size <= 36:
            break
        size -= 4
    y = 104 * SS
    for ln in tl:
        dr.text((TEXT_X * SS, y), ln, font=ft, fill=INK)
        y += int(size * 1.12 * SS)
    y += 14 * SS
    if tag:
        tw = dr.textlength(tag, font=fm)
        dr.rectangle((TEXT_X * SS, y, TEXT_X * SS + tw + 20 * SS, y + 30 * SS), outline=INK, width=int(1.5 * SS))
        dr.text((TEXT_X * SS + 10 * SS, y + 5 * SS), tag, font=fm, fill=INK)
        y += 52 * SS
    fc = font(SANS, 27, 480)
    for ln in lines:
        for part in wrap(dr, ln, fc, TEXT_W * SS):
            dr.text((TEXT_X * SS, y), part, font=fc, fill=INK)
            y += 38 * SS
    # the key to the colours, bottom left, on one row
    fk = font(SANS, 19, 450)
    kx, ky = TEXT_X * SS, (H - 66) * SS
    for side, label in (("research", "Researchers"), ("builders", "AI builders")):
        dr.ellipse((kx, ky + 7 * SS, kx + 14 * SS, ky + 21 * SS), fill=SIDE[side])
        dr.text((kx + 22 * SS, ky), label, font=fk, fill=MUTED)
        kx += 22 * SS + dr.textlength(label, font=fk) + 28 * SS
    out = im.resize((W, H), Image.LANCZOS).quantize(colors=96, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def home_card(D, mname):
    """the map as the page first draws it, on the right; the title, its months and the site's name on the left"""
    im = Image.new("RGB", (W * SS, H * SS), GROUND)
    dr = ImageDraw.Draw(im)
    m = Image.open(V4 / "og-map.webp").convert("RGB")
    mh = (H - 30) * SS                                   # the map's height on the card, 15 px of paper above and below
    mw = round(m.width * mh / m.height)
    m = m.resize((mw, mh), Image.LANCZOS)
    mx = W * SS - mw - 12 * SS
    im.paste(m, (mx, 15 * SS))
    tx, tw = TEXT_X * SS, mx - TEXT_X * SS - 8 * SS       # the title's column ends where the map's paper begins
    size = 52
    while True:
        ft = font(SANS, size, 640)
        tl = wrap(dr, "AI building × Human-Computer Interaction", ft, tw)
        if (len(tl) <= 3 and all(dr.textlength(t, font=ft) <= tw for t in tl)) or size <= 34:
            break
        size -= 2
    months = D["meta"]["months"]
    fs, fn = font(MONO, 21, 400), font(SANS, 22, 560)
    lh = int(size * 1.12 * SS)
    y = (H * SS - (len(tl) * lh + 50 * SS)) // 2 - 20 * SS
    for ln in tl:
        dr.text((tx, y), ln, font=ft, fill=INK)
        y += lh
    dr.text((tx, y + 18 * SS), f"{mname(months[0])} to {mname(months[-1])}", font=fs, fill=MUTED)
    dr.text((tx, (H - 72) * SS), "Discourse Atlas", font=fn, fill=INK)
    out = im.resize((W, H), Image.LANCZOS).quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "public-pages" / "og")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    raw = (V4 / "atlas.v1.json").read_bytes()
    D, data = json.loads(raw), hashlib.sha256(raw).hexdigest()[:16]
    PK = json.loads((V4 / "picks.v1.json").read_text())
    if PK.get("atlas", {}).get("sha256") != data:   # the cards print each place's count from the picks file
        sys.exit(f"og.py: atlas-v4/picks.v1.json was made for data {PK.get('atlas', {}).get('sha256')}, "
                 f"atlas.v1.json is {data}: run node scripts/launch/build_picks.mjs first")
    it, twins = D["items"], {t for t, _ in D["twins"]}
    keep = [i for i in range(len(it["id"])) if i not in twins]          # a preprint sits on its paper's dot
    pos = {i: k for k, i in enumerate(keep)}
    pts = [(it["x"][i] / 1e4, it["y"][i] / 1e4, "research" if it["l"][i] == 1 else "builders") for i in keep]
    region_of = {c["id"]: c["region"] for c in D["clusters"]}
    months = D["meta"]["months"]
    mname = lambda m: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(m[5:]) - 1] + " " + m[:4]
    jobs = [("home", None)] + [("r:%d" % r["id"], r) for r in D["regions"]] + [("c:%d" % c["id"], c) for c in D["clusters"]]
    only = set(filter(None, a.only.split(",")))
    a.out.mkdir(parents=True, exist_ok=True)
    idx_path = a.out / "index.json"
    index = json.loads(idx_path.read_text()) if only and idx_path.exists() else {}
    if index.get("data", data) != data:   # --only keeps the other cards: they must be of this data too
        sys.exit(f"og.py: the cards in {a.out} were drawn from data {index['data']}, atlas.v1.json is {data}: "
                 "run without --only to draw them all again")
    index["data"] = data
    for key, g in jobs:
        if only and key not in only:
            continue
        if key == "home":
            png = home_card(D, mname)
        else:
            kind = key[0]
            lit = [pos[i] for i in keep if (region_of[it["c"][i]] if kind == "r" else it["c"][i]) == g["id"]]
            P = PK["places"][key]
            png = card(D, pts, lit, g["name"], [f"{P['works']:,} works · {round(100 * P['share'])}% by researchers"])
        name = key.replace(":", "") + "." + hashlib.sha256(png).hexdigest()[:10] + ".png"
        for old in a.out.glob(key.replace(":", "") + ".*.png"):
            old.unlink()
        (a.out / name).write_bytes(png)
        index[key] = name
        print(f"{name} {len(png) / 1e3:.0f} kB")
    idx_path.write_text(json.dumps(index, indent=1) + "\n")


if __name__ == "__main__":
    sys.exit(main())
