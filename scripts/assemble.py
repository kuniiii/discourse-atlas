#!/usr/bin/env python3
"""Assemble one proposal page from its source, the shared system and its data. Standard library only.

  python3 scripts/assemble.py proposals/NN-slug [--check]

Reads   proposals/NN-slug/src/page.html   the page fragment (title, meta, style, markup, script)
        proposals/NN-slug/data.json       the data the page draws, written by that proposal's build script
        atlas-v3/system/atlas.css, atlas.js   the shared visual system
        site/links.json                   where the atlas home and the other proposals live (optional)
Writes  proposals/NN-slug/artifact.html   the fragment to publish as a Claude artifact (no doctype/html/head/body:
                                          the artifact host wraps it in its own skeleton)
        proposals/NN-slug/index.html      the same page as a full document for the shelf and browser checks

Placeholders in src/page.html:
  /*{{ATLAS_CSS}}*/   inside a <style>: the shared CSS
  /*{{ATLAS_JS}}*/    inside a <script>: the shared helpers (window.Atlas)
  /*{{DATA}}*/        inside a <script>: becomes  window.DATA = {...};
  {{ATLAS_HOME}}      the link back to the site (shelf link in index.html, artifact link in artifact.html)
  {{FONTS}}           the Google Fonts <link> for the shared faces
  {{LINK_NN}}         another proposal (NN = 01..09): its shelf page in index.html, its artifact in artifact.html
                      (falls back to the shelf page until site/links.json has the artifact url)
"""
import json, os, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..700'
         '&family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&display=swap">')
# where the proposal pages are served (ATLAS_SHELF_URL, for example https://HOST/pages/); unset, the cross links are "#"
SHELF_BASE = (os.environ.get("ATLAS_SHELF_URL", "").rstrip("/") + "/") if os.environ.get("ATLAS_SHELF_URL") else ""
SHELF_HOME = SHELF_BASE + "canon-atlas/" if SHELF_BASE else "#"


def shelf_link(nn):
    return f"{SHELF_BASE}canon-atlas-{nn}/" if SHELF_BASE else "#"


def link_for(nn, L, target):
    art = ((L.get("proposals") or {}).get(nn) or {}).get("artifact")
    return art if (target == "artifact" and art) else shelf_link(nn)
# the artifact host's skeleton, reproduced for the shelf copy so both render the same
SKELETON_HEAD = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
                 '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                 '<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);'
                 'padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font:14px system-ui,sans-serif}'
                 'img{max-width:100%}[hidden]{display:none!important}</style>\n')


def safe_json(obj):
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def links():
    p = ROOT / "site" / "links.json"
    return json.loads(p.read_text()) if p.exists() else {}


def build(folder, check=False):
    folder = (ROOT / folder).resolve() if not pathlib.Path(folder).is_absolute() else pathlib.Path(folder)
    src = (folder / "src" / "page.html").read_text()
    data_path = folder / "data.json"
    data = json.loads(data_path.read_text()) if data_path.exists() else {}
    css = (ROOT / "atlas-v3/system/atlas.css").read_text()
    js = (ROOT / "atlas-v3/system/atlas.js").read_text()
    L = links()
    page = (src.replace("/*{{ATLAS_CSS}}*/", css)
               .replace("/*{{ATLAS_JS}}*/", js)
               .replace("/*{{DATA}}*/", "window.DATA = " + safe_json(data) + ";")
               .replace("{{FONTS}}", FONTS))
    left = re.findall(r"\{\{[A-Z_]+\}\}|/\*\{\{[A-Z_]+\}\}\*/", re.sub(r"\{\{LINK_0[1-9]\}\}", "", page.replace("{{ATLAS_HOME}}", "")))
    if left:
        sys.exit(f"{folder.name}: unknown placeholders {sorted(set(left))}")
    if re.search(r"<!doctype|<html[\s>]|<head[\s>]|<body[\s>]", page, re.I):
        sys.exit(f"{folder.name}: src/page.html must be a fragment (no doctype, html, head or body tags)")
    if not re.search(r"<title>[^<]{3,}</title>", page[:8192]):
        sys.exit(f"{folder.name}: needs a <title> in the first 8 KB")
    # the site's own brand link would point at itself; in the artifact it stays on the page
    home_art = "#" if folder.name == "site" else (L.get("home_artifact") or L.get("home_shelf") or SHELF_HOME)
    artifact = page.replace("{{ATLAS_HOME}}", home_art)
    shelf = page.replace("{{ATLAS_HOME}}", L.get("home_shelf") or SHELF_HOME)
    artifact = re.sub(r"\{\{LINK_(0[1-9])\}\}", lambda m: link_for(m[1], L, "artifact"), artifact)
    shelf = re.sub(r"\{\{LINK_(0[1-9])\}\}", lambda m: link_for(m[1], L, "shelf"), shelf)
    # hoist title/meta/link to the head for the shelf copy
    head_bits = re.findall(r"<title>.*?</title>|<meta [^>]*>|<link [^>]*>", shelf[:8192], re.S)
    body = shelf
    for b in head_bits:
        body = body.replace(b, "", 1)
    full = SKELETON_HEAD + "\n".join(head_bits) + "\n</head>\n<body>\n" + body.strip() + "\n</body>\n</html>\n"
    if check:
        print(f"{folder.name}: ok, artifact {len(artifact.encode())/1e6:.2f} MB")
        return
    (folder / "artifact.html").write_text(artifact)
    (folder / "index.html").write_text(full)
    print(f"{folder.name}: artifact.html {len(artifact.encode())/1e6:.2f} MB, index.html written")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    for a in args:
        build(a, check="--check" in sys.argv)
