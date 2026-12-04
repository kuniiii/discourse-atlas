#!/usr/bin/env python3
"""Atlas, renderer spike (atlas-v4-spike, 4 Dec 2026): a speed spike for a possible rebuild of "Atlas, open map" (atlas-v3).

Peter: "i'm not sure if we made a big fucking mess and should build from scratch ... i'm still not satisfied neither
with the performance nor the experience." The spike asks one question: with the map drawn in layers (WebGL2 for the
ground and the dots, a Canvas2D label layer moved by a CSS transform during a gesture, DOM for the cards), do pan,
zoom and hover cost near nothing on his Mac, with the same picture?

  python3 atlas-v4-spike/build.py

Reads   atlas-v3/data.json (the data atlas-v3/build.py made: the same works, terrain grid, words, regions)
        atlas-v3/src/page.html (read only: the pure data model and the drawing rules named in PULL are taken from it
        verbatim at build time, so word placement, colours, dot sizes, the lean tint and the focus outline are v3's own
        code, not a copy that can drift)
Writes  atlas-v4-spike/index.html (src/page.html + src/spike.js + the pulled v3 code + the data)
"""
import json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
V3 = ROOT / "atlas-v3"

# v3 declarations taken verbatim (top level of v3's page script, two-space indent). Order follows v3's source.
PULL = [
    "hex3", "rgb3", "mixc", "PALETTES", "GN", "owner", "ownerAtWorld", "mctx", "SANS", "FONTS", "LINE", "REG_TRACK", "mcache", "measure",
    "GI", "nearestItem", "ORDER",
    "K_MIN", "VX", "VY", "WX", "WY", "clampV", "zoomAround", "panPx",
    "TG", "TBASE", "boxBlur", "blur3", "SMOOTH_R", "MS", "hasPath",
    "LG", "leanCache", "peakMemo", "onePeak", "leanLayer",
    "TERMS", "TLV", "LV_N", "TRANK", "LV_BAND", "TLO", "TONE", "TSIZE", "TWT", "TCOL", "HALO", "termFS", "termText", "tw10", "termW10",
    "BANDS", "REG_OFF", "MARK_OFF", "bandOf", "tplace", "regionShape", "placement",
    "JDEF", "J",
    "zoomT", "dotRad", "dotAlpha", "DOT_IN", "dotFade", "bilin", "groundT", "groundFrame", "groundRGB", "halo",
    "drawTag", "DIM", "inRing", "ringBox", "ringArea", "pieceStats", "OG", "ownSigma", "ownShape", "insideRings",
]


def strip_strings(s):
    return re.sub(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|`(?:\\.|[^`\\])*`", "''", s)


def pull(src, names):
    """The top-level statements of v3's page script that declare `names`, in source order, each once."""
    lines = src.split("\n")
    got, found = {}, set()
    for i, ln in enumerate(lines):
        m = re.match(r"^  (function|const|let) ", ln)
        if not m:
            continue
        head = strip_strings(ln)
        if m.group(1) == "function":
            nm = re.match(r"^  function ([\w$]+)\(", ln)
            declared = {nm.group(1)} if nm else set()
        else:
            # names declared on the first line at depth 0: "const A = ..., B = ..."
            declared, depth, k, body = set(), 0, 0, head[len(m.group(0)):]
            first = re.match(r"([\w$]+)\s*=", body)
            if first:
                declared.add(first.group(1))
            for ch_i, ch in enumerate(body):
                if ch in "([{":
                    depth += 1
                elif ch in ")]}":
                    depth -= 1
                elif ch == "," and depth == 0:
                    nx = re.match(r"\s*([\w$]+)\s*=", body[ch_i + 1:])
                    if nx:
                        declared.add(nx.group(1))
        want = declared & set(names)
        if not want:
            continue
        # the statement's extent
        if m.group(1) == "function":
            t = strip_strings(ln)
            j = i
            if sum(t.count(c) for c in "{") != sum(t.count(c) for c in "}"):   # not a one-line function
                while lines[j] != "  }":
                    j += 1
        else:
            depth, j = 0, i
            while True:
                t = strip_strings(lines[j])
                t = re.sub(r"//.*$", "", t) if "//" in t and "://" not in t else t
                depth += sum(t.count(c) for c in "([{") - sum(t.count(c) for c in ")]}")
                if depth <= 0 and t.rstrip().endswith(";"):
                    break
                j += 1
        got[i] = "\n".join(lines[i:j + 1])
        found |= want
    missing = [n for n in names if n not in found]
    assert not missing, f"not found in atlas-v3/src/page.html: {missing}"
    return "\n".join(got[k] for k in sorted(got))


def main():
    src = (V3 / "src" / "page.html").read_text()
    a, b = src.index("  /* ==== PURE START"), src.index("  /* ==== PURE END ==== */")
    pure = src[a:b]
    pulled = pull(src, PULL)
    js = (HERE / "src" / "spike.js").read_text()
    js = js.replace("/*{{V3_PURE}}*/", pure).replace("/*{{V3_PULL}}*/", pulled)
    tmp = HERE / "checks" / "_spike_built.js"
    tmp.write_text(js)
    r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[:2000]
    tmp.unlink()
    data = json.loads((V3 / "data.json").read_text())
    safe = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = (HERE / "src" / "page.html").read_text()
    page = page.replace("/*{{DATA}}*/", "window.DATA = " + safe + ";").replace("/*{{SPIKE_JS}}*/", js)
    assert "{{" not in page.split("window.DATA")[0], "a placeholder is left"
    assert not re.search(r"['\"]Inter( Tight)?['\"]", page.split("window.DATA")[0]), "Inter named in the page"
    (HERE / "index.html").write_text(page)
    print(f"atlas-v4-spike/index.html {len(page) / 1e6:.2f} MB; pulled {len(PULL)} v3 declarations ({pulled.count(chr(10)) + 1} lines) and the pure block ({pure.count(chr(10))} lines)")


if __name__ == "__main__":
    main()
