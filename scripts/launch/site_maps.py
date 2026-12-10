#!/usr/bin/env python3
"""The other maps of the public site, and the menu that switches between them.

  .venv/bin/python scripts/launch/site_maps.py [--out public-maps] [--runs runs]

Reads areas/public.yaml (the only list of maps the site may hold) and builds each map but the home one with
atlas-v4/build_area.py into OUT/<path>/, from runs/<area>/. build_site.py --maps OUT then puts them on the site: each at
its own address, with its scripts and styles in files of their own (the site's Content-Security-Policy allows no inline
script), and the menu in every map's top bar. Nothing here deploys.

What keeps a private map off the site: the list itself; guard() below, before a map is built; and check(), on the
built site (build_site.py runs it, and scripts/launch/test_public_build.py tests both).
"""
import argparse, hashlib, html, json, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIST = ROOT / "areas" / "public.yaml"
COLUMNS = {"id", "x", "y", "c", "l", "m", "t", "p", "u", "d", "s", "sg", "w", "mo", "se"}   # all a public map's data says of a work
MARK = "<!--maps-->"
NAME = re.compile(r'<a class="name" href="\./">[^<]*</a>')
CHEVRON = '<svg class="mc" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 4.5 6 8l3.5-3.5"/></svg>'


class Refused(SystemExit):
    pass


def _on(v):   # a switch of area.yaml: anything but a plain off counts
    return bool(v) and str(v).strip().lower() not in ("off", "no", "false")


def maps(path=LIST):
    import yaml
    rows = yaml.safe_load(path.read_text())["maps"]
    paths = [m["path"] for m in rows]
    if len(set(paths)) != len(paths) or "" not in paths:
        raise Refused(f"{path.name}: every map needs an address of its own, and one of them is the home page (\"\")")
    for m in rows:
        if m["path"] and not re.fullmatch(r"[a-z][a-z0-9-]*", m["path"]) or m["path"] in ("p", "method", "og", "data", "assets", "licences"):
            raise Refused(f"{path.name}: {m['path']!r} cannot be an address on the site")
    return rows


def guard(m, areas=ROOT / "areas", runs=ROOT / "runs", tracked=None):
    """Stops the build when a listed map is not plainly a public one. Returns its area folder and its output folder."""
    import yaml
    name, area, run = m["area"], (areas / m["area"]), (runs / m["area"])
    if not re.fullmatch(r"[a-z0-9-]+", name) or area.resolve().parent != areas.resolve():
        raise Refused(f"{name}: not a folder under areas/")
    f = area / "area.yaml"
    if not f.exists():
        raise Refused(f"{name}: areas/{name}/area.yaml is missing")
    if tracked is None:
        tracked = lambda p: subprocess.run(["git", "ls-files", "--error-unmatch", str(p)], cwd=ROOT, capture_output=True).returncode == 0
    if not tracked(f):
        raise Refused(f"{name}: its area.yaml is not committed, so it is not public")
    cfg = yaml.safe_load(f.read_text()) or {}
    local = (yaml.safe_load((area / "area.local.yaml").read_text()) or {}) if (area / "area.local.yaml").exists() else {}
    if any((c.get("page") or {}).get("private") for c in (cfg, local)):
        raise Refused(f"{name}: area.yaml says page.private")
    if any(_on((c.get("page") or {}).get("preview")) for c in (cfg, local)):
        raise Refused(f"{name}: area.yaml says page.preview, and a public map never carries the text of its works")
    if not m["path"]:
        return area, None
    if run.resolve().parent != runs.resolve():
        raise Refused(f"{name}: runs/{name} points outside runs/")
    items = run / "items.jsonl"
    if not items.exists():
        raise Refused(f"{name}: runs/{name} is not built (make atlas AREA={name})")
    for line in items.open(encoding="utf-8"):
        r = json.loads(line)
        if r.get("ref") or r.get("project") or not str(r.get("url") or "").startswith(("https://", "http://")):
            raise Refused(f"{name}: work {r.get('id')} has no public address, or points into somebody's own records")
    return area, run


def count(folder):
    return json.loads((folder / "atlas.v1.json").read_text())["meta"]["works"]


def line(m, n):
    return m["line"].replace("{n}", f"{n:,}")


def menu(rows, counts, here):
    """The button and the list, for the map at address `here`. Plain links and a native popover: it needs no script."""
    up = "../" if here else ""
    now = next(m for m in rows if m["path"] == here)
    e = html.escape
    links = "".join(
        f'<a href="{e("./" if m["path"] == here else up + (m["path"] + "/" if m["path"] else "") or "./")}"'
        + (' aria-current="page"' if m["path"] == here else "")
        + f'><span class="mn">{e(m["name"])}</span><span class="ml">{e(line(m, counts[m["path"]]))}</span></a>' for m in rows)
    return (f'<button class="maps-btn" type="button" popovertarget="maps" aria-label="Maps. This one: {e(now["name"])}">'
            f'<span>{e(now["name"])}</span>{CHEVRON}</button>'
            f'<nav class="maps" id="maps" popover aria-label="Maps">{links}</nav>')


def h10(b):
    return hashlib.sha256(b).hexdigest()[:10]


def own_files(page, folder, up, csp, fonts):
    """page with its inline styles and script moved to files beside it, and the site's one set of fonts and icon (up: from
    this page to the site's root)."""
    def shared(m):
        if m.group(1) not in fonts:
            raise Refused(f"the site has no font {m.group(1)}")
        return f"{up}assets/fonts/{fonts[m.group(1)]}"
    page = re.sub(r"(?:\.\./)?fonts/([a-z0-9-]+)\.woff2", shared, page)
    page = re.sub(r'href="(?:\.\./)?favicon\.svg"', f'href="{up}favicon.svg"', page)
    css = "\n".join(re.findall(r"<style>(.*?)</style>", page, re.S)).encode()
    cname = f"page.{h10(css)}.css"
    (folder / cname).write_bytes(css)
    first = [True]

    def sheet(_):
        out = f'<link rel="stylesheet" href="{cname}">' if first[0] else ""
        first[0] = False
        return out
    page = re.sub(r"<style>.*?</style>", sheet, page, flags=re.S)
    js = re.findall(r"<script>(.*?)</script>", page, re.S)
    if js:
        b = js[0].strip().encode() + b"\n"
        jname = f"app.{h10(b)}.js"
        (folder / jname).write_bytes(b)
        page = page.replace("<script>" + js[0] + "</script>", f'<script src="{jname}" defer></script>')
    page = re.sub(r'\sstyle="[^"]*"', "", page)
    page = re.sub(r'<meta http-equiv="Content-Security-Policy"[^>]*>\n?', "", page)
    page = re.sub(r'<meta name="referrer"[^>]*>\n?', "", page)      # the site's own rule: a source may see that the atlas sent a reader
    if re.search(r"<script>|<style>", page):
        raise Refused("a map's page still holds an inline script or style")
    return page.replace('<meta charset="utf-8">', f'<meta charset="utf-8">\n<meta http-equiv="Content-Security-Policy" content="{csp}">', 1)


def add(stage, built, home_shell, csp, site=None):
    """Puts the other maps on the site in stage (from built, this script's output) and returns the home page with the menu."""
    rows = maps()
    counts = {}
    home_data = next((stage / "assets").glob("atlas.v1.*.json"))
    for m in rows:
        guard(m)
        counts[m["path"]] = count(built / m["path"]) if m["path"] else json.loads(home_data.read_text())["meta"]["works"]
    fonts = {re.sub(r"\.[0-9a-f]{10}\.woff2$", "", f.name): f.name for f in (stage / "assets" / "fonts").glob("*.woff2")}
    if home_shell.count(MARK) != 1:
        raise Refused("the home page has no place for the map menu")
    for m in rows:
        if not m["path"]:
            continue
        src, out = built / m["path"], stage / m["path"]
        shutil.copytree(src, out, ignore=shutil.ignore_patterns("_headers", "robots.txt", "fonts", "favicon.svg"))
        page = (out / "index.html").read_text()
        if page.count(MARK) != 1 or len(NAME.findall(page)) != 1:
            raise Refused(f"{m['path']}: the page has no place for the map menu")
        title = re.search(r"<title>(.*?)</title>", page, re.S).group(1)
        page = NAME.sub('<a class="name" href="../">Discourse Atlas</a>', page).replace(MARK, menu(rows, counts, m["path"]))
        page = page.replace(f"<title>{title}</title>", f"<title>{title} · Discourse Atlas</title>", 1)
        desc = re.search(r'<meta name="description" content="([^"]*)"', page)
        tags = ['<meta property="og:type" content="website">', '<meta property="og:site_name" content="Discourse Atlas">', f'<meta property="og:title" content="{title}">',
                *([f'<meta property="og:description" content="{desc.group(1)}">'] if desc else []),
                *([f'<link rel="canonical" href="{site.rstrip("/")}/{m["path"]}/">', f'<meta property="og:url" content="{site.rstrip("/")}/{m["path"]}/">'] if site else []),
                '<meta name="twitter:card" content="summary">']
        page = page.replace("</title>", "</title>\n" + "\n".join(tags), 1)
        (out / "index.html").write_text(own_files(page, out, "../", csp, fonts))
        mp = out / "method" / "index.html"
        (mp).write_text(own_files(mp.read_text(), out / "method", "../../", csp, fonts).replace("../index.html", "../"))
    return home_shell.replace(MARK, menu(rows, counts, ""))


def check(stage):
    """What is wrong with the maps of a built site. An empty list when clean."""
    rows, bad = maps(), []
    listed = {m["path"] for m in rows}
    for f in stage.rglob("atlas.v1*.json"):      # every map's data on the site, listed or not
        where = f.relative_to(stage).parts[0]
        if where != "assets" and where not in listed:
            bad.append(f"{where}/ holds a map that areas/public.yaml does not list")
        d = json.loads(f.read_text())
        extra = set(d["items"]) - COLUMNS
        if extra or (d["meta"].get("page") or {}).get("private"):
            bad.append(f"{f.relative_to(stage)}: its data says more than a public map's may ({', '.join(sorted(extra)) or 'it is marked private'})")
    for f in stage.rglob("graph.v1*.json"):      # the names on a public map: no person, nobody's own projects
        g = json.loads(f.read_text())
        mine = sorted({g["kinds"][k] for k in g["nodes"]["k"]} & {"person", "project"})
        if mine:
            bad.append(f"{f.relative_to(stage)}: its graph names things of the kind {', '.join(mine)}")
    for f in stage.rglob("*"):                    # the text of works: a private map's only
        if f.is_dir() and f.name == "preview" or f.suffix == ".html" and 'data-tab="preview"' in f.read_text(errors="replace"):
            bad.append(f"{f.relative_to(stage)}: previews of works' text never go on the public site")
    for m in rows:
        f = stage / m["path"] / "index.html"
        if not f.exists():
            bad.append(f"/{m['path']} is missing")
            continue
        t = f.read_text()
        nav = re.search(r'<nav class="maps".*?</nav>', t, re.S)
        links = re.findall(r'<a href="([^"]*)"', nav.group(0)) if nav else []
        to = {(f.parent / u).resolve() for u in links}
        if to != {(stage / p).resolve() for p in listed}:
            bad.append(f"/{m['path']}: its menu does not lead to every map")
        if nav and nav.group(0).count('aria-current="page"') != 1:
            bad.append(f"/{m['path']}: its menu does not say which map this is")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "public-maps")
    ap.add_argument("--runs", type=pathlib.Path, default=ROOT / "runs")
    a = ap.parse_args(argv)
    for m in maps():
        area, run = guard(m, runs=a.runs)
        if run:
            r = subprocess.run([sys.executable, str(ROOT / "atlas-v4" / "build_area.py"), "--run", str(run), "--area-dir", str(area),
                                "--out", str(a.out / m["path"]), "--site"])
            if r.returncode:
                return r.returncode
    print(f"{len(maps()) - 1} maps in {a.out}; next: build_site.py --maps {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
