#!/usr/bin/env python3
"""Atlas v4 (atlas-v4, 5 Dec 2026): the rebuild of "Atlas, open map" (atlas-v3) on the spike's layered renderer.

  python3 atlas-v4/build.py           bundle src/ into index.html (reads atlas.v1.json, writes nothing else but compass files)
  python3 atlas-v4/build.py --data    first make atlas.v1.json from corpus/ with atlas-v3/build.py's own data code (read only)

The page: src/page.html (markup and CSS) and the modules in src/ (MODULES, in order) concatenated into one script inside
one closure, so every module sees the names the ones before it declare. No npm, no bundler. The data is a separate
file, atlas.v1.json ({"version": "atlas.v1", ...}): the contract the new data pipeline will later write.
"""
import json, pathlib, re, subprocess, sys, importlib.util

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "atlas.v1.json"
MODULES = ["model", "ui", "data", "state", "view", "geom", "sprites", "labels", "render", "focus", "scene", "cards", "panel",
           "jev", "find", "time", "jig", "lens", "input", "debug", "address", "selftest", "main"]
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:ital,wght@0,400..900;1,400..900'
         '&family=Spline+Sans+Mono:wght@400;500;600&display=swap">')


def make_data():
    """atlas-v3/build.py's main() makes the data from corpus/ (incl. the 388 stranded works fix_stranded.py moved). It is
    imported, never edited: its output path is pointed at a scratch file here and its page steps are switched off."""
    spec = importlib.util.spec_from_file_location("v3build", ROOT / "atlas-v3" / "build.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    tmp = HERE / "checks" / "_v3data.json"
    m.OUT = tmp
    m.assemble = lambda: None
    m.copy_compass = lambda: None
    m.HERE = HERE / "checks"            # the page-size guard reads HERE/index.html: give it ours (or skip)
    (HERE / "checks" / "index.html").write_text("x")
    try:
        m.main()
    finally:
        (HERE / "checks" / "index.html").unlink(missing_ok=True)
    d = json.loads(tmp.read_text())
    tmp.unlink()
    out = {"version": "atlas.v1", "made": "atlas-v4/build.py --data (atlas-v3/build.py's data code on corpus/)", **d}
    s = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    DATA.write_text(s)
    print(f"atlas.v1.json {len(s.encode()) / 1e6:.2f} MB")


def bundle():
    d = json.loads(DATA.read_text())
    assert d.get("version") == "atlas.v1", "atlas.v1.json has no version atlas.v1"
    parts = []
    for name in MODULES:
        src = (HERE / "src" / (name + ".js")).read_text()
        parts.append(f"/* ======== src/{name}.js ======== */\n" + src.rstrip() + "\n")
    js = "(async function () {\n'use strict';\n" + "\n".join(parts) + "})();\n"
    # no top-level name declared twice across modules
    decl = re.findall(r"^(?:const|let|function|class) ([A-Za-z_$][\w$]*)", js, re.M)
    dup = sorted({n for n in decl if decl.count(n) > 1})
    assert not dup, f"declared in two modules: {dup}"
    tmp = HERE / "checks" / "_bundle.js"
    tmp.write_text(js)
    r = subprocess.run(["node", "--check", str(tmp)], capture_output=True, text=True)
    tmp.unlink()
    assert r.returncode == 0, r.stderr[:3000]
    page = (HERE / "src" / "page.html").read_text()
    page = page.replace("{{FONTS}}", FONTS).replace("/*{{JS}}*/", js.replace("</script", "<\\/script"))
    assert "{{" not in page.replace("{{FONTS}}", ""), "a placeholder is left"
    assert not re.search(r"['\"]Inter( Tight)?['\"]|family=Inter", page), "Inter named in the page"
    (HERE / "index.html").write_text(page)
    for name in ("compass.js", "compass.json"):
        b = (ROOT / "jev-compass" / name).read_bytes()
        if not (HERE / name).exists() or (HERE / name).read_bytes() != b:
            (HERE / name).write_bytes(b)
    print(f"atlas-v4/index.html {len(page) / 1e3:.0f} kB, {len(MODULES)} modules, {js.count(chr(10))} lines of script; atlas.v1.json {DATA.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    if "--data" in sys.argv:
        make_data()
    bundle() if "--data-only" not in sys.argv else None
