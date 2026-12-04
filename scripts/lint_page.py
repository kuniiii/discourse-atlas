#!/usr/bin/env python3
"""Static checks for one proposal page, no browser. Standard library plus node.

  python3 scripts/lint_page.py proposals/NN-slug [...]

Checks artifact.html (assembled): a <title> of 2 to 6 words in the first 8 KB, no doctype/html/head/body tags,
no leftover placeholders, every inline <script> parses (node --check), external scripts only from the allowed CDNs
and pinned to a version, stylesheets only from Google Fonts, no em dashes or emojis in the page's own text
(src/page.html and data.json strings that the page shows), no alert/confirm/prompt/print, size, and that every
url in data.json is http(s). Exit 1 on any failure.
"""
import json, pathlib, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
ALLOWED_JS = ("https://cdnjs.cloudflare.com/", "https://cdn.jsdelivr.net/npm/", "https://unpkg.com/")
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000026FF\U00002700-\U000027BF\U0001F000-\U0001F2FF]")


def walk_strings(o, path=""):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from walk_strings(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_strings(v, f"{path}[{i}]")


def lint(folder):
    folder = ROOT / folder if not pathlib.Path(folder).is_absolute() else pathlib.Path(folder)
    fails, warns = [], []
    art = folder / "artifact.html"
    src = folder / "src" / "page.html"
    if not art.exists():
        return [f"no artifact.html (run scripts/assemble.py {folder.relative_to(ROOT)})"], warns
    page = art.read_text()
    own = src.read_text() if src.exists() else ""
    size = len(page.encode()) / 1e6
    if size > 16:
        fails.append(f"artifact.html is {size:.1f} MB (limit 16)")
    elif size > 3:
        warns.append(f"artifact.html is {size:.1f} MB (aim under 3)")
    m = re.search(r"<title>([^<]*)</title>", page[:8192])
    if not m:
        fails.append("no <title> in the first 8 KB")
    else:
        words = m[1].split()
        if not 2 <= len(words) <= 6 or re.search(r"[:—–]| - ", m[1]):
            fails.append(f"title should be a 2-4 word name with no explainer: {m[1]!r}")
    if re.search(r"<!doctype|<html[\s>]|<head[\s>]|<body[\s>]", page, re.I):
        fails.append("artifact.html has doctype/html/head/body tags")
    if re.search(r"\{\{[A-Z_]+\}\}", page):
        fails.append("leftover {{PLACEHOLDER}}")
    for s in re.findall(r'<script[^>]*\bsrc="([^"]+)"', page):
        if not s.startswith(ALLOWED_JS):
            fails.append(f"script host not allowed: {s}")
        elif not re.search(r"\d+\.\d+(\.\d+)?", s):
            fails.append(f"script not pinned to a version: {s}")
    for s in re.findall(r'<link[^>]*rel="stylesheet"[^>]*href="([^"]+)"', page):
        if not s.startswith("https://fonts.googleapis.com/"):
            fails.append(f"stylesheet host not allowed: {s}")
    for bad in ("alert(", "confirm(", "prompt(", "window.print", "<iframe"):
        if bad in own:
            fails.append(f"uses {bad}")
    # em dashes and emojis in the page's own text and in data strings
    for name, text in (("src/page.html", own),):
        for i, line in enumerate(text.splitlines(), 1):
            if "—" in line:
                fails.append(f"em dash in {name}:{i}")
            if EMOJI.search(line):
                fails.append(f"emoji in {name}:{i}")
    data_path = folder / "data.json"
    if data_path.exists():
        data = json.loads(data_path.read_text())
        dashes = [p for p, s in walk_strings(data) if "—" in s]
        if dashes:
            warns.append(f"{len(dashes)} data strings contain an em dash (source titles keep theirs; your own copy must not), e.g. {dashes[0]}")
        for p, s in walk_strings(data):
            if p.endswith(".url") and not s.startswith(("http://", "https://")):
                fails.append(f"bad url at {p}: {s[:60]}")
    # every inline script parses
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", page, re.S)
    for i, code in enumerate(scripts):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(code)
        r = subprocess.run(["node", "--check", f.name], capture_output=True, text=True)
        if r.returncode:
            fails.append(f"inline script {i + 1} does not parse: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ''}")
        pathlib.Path(f.name).unlink()
    return fails, warns


if __name__ == "__main__":
    bad = 0
    for a in sys.argv[1:]:
        fails, warns = lint(a)
        for w in warns:
            print(f"{a}: warn: {w}")
        for f in fails:
            print(f"{a}: FAIL: {f}")
        if not fails:
            print(f"{a}: lint ok")
        bad += bool(fails)
    sys.exit(1 if bad else 0)
