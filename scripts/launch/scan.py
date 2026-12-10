#!/usr/bin/env python3
"""The public-site scan: what must never ship in the public build.

  python3 scripts/launch/scan.py DIR [--json]      scan a built folder, print every hit, exit 1 when one is not waived

It reads every text file in the folder (binary fonts and images are skipped by extension) and reports each match with
its file, line, the text around it and, inside the bundled app script, the src/ module and line it came from.
Nothing is ever hidden: a waiver (scan-waivers.json, next to this file) only marks a hit as reviewed, with the reason;
the hit is still listed. The rules follow pipeline/PUBLISHED.md; each says what it guards against.

One rule is not written here: the organisations the maintainer keeps out of the data. Their patterns live in the git
ignored areas/*/exclude_orgs.local.txt, the list scripts/corpus/build_corpus.py reads (one Python regex per line; blank
and # lines are skipped). With the file, every line is a pattern of the rule "local-exclude" (letter case ignored), and
a hit shows where it is but never the text it matched. Without it (a fresh clone) the scan says so in one line and
runs its other rules.
"""
import json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
WAIVERS = HERE / "scan-waivers.json"
LOCAL_LIST = "exclude_orgs.local.txt"   # under areas/<area>/, git ignored
LOCAL_RULE, LOCAL_MASK = "local-exclude", "[on the local exclude list]"
TEXT = {".html", ".js", ".mjs", ".css", ".json", ".txt", ".svg", ".xml", ".md", ".webmanifest", ""}

# name, pattern, flags, what it guards against
RULES = [
    ("tailnet", r"(?<![\w.-])[\w-]+(?:\.[\w-]+)*\.ts\.net|the-box[\w-]*|tailnet", re.I, "Peter's private tailnet: dead for a visitor, and it names his machines"),
    ("workers.dev", r"workers\.dev", re.I, "the Jev Worker: a paid key behind it, off at launch"),
    ("old-name", r"AI[\s_-]+Discourse[\s_-]+Atlas", re.I, "the old name: the product is \"Discourse Atlas\" (only text is read: the PNG "
                 "cards in og/ are images, scripts/launch/og.py draws their words)"),
    ("working-title", r"\bAtlas v4\b", 0, "the app's working title from before the launch: the product is \"Discourse Atlas\""),
    ("dotclaude", r"dotclaude", re.I, "Peter's private agent setup"),
    ("jev-key-path", r"\.config/jev", re.I, "where the Jev key lives"),
    ("local-path", r"/home/pk\b|/Users/peterkun", 0, "a path on Peter's machines"),
    ("key", r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{20,}|(?<![A-Za-z0-9+/])AKIA[0-9A-Z]{16}(?![A-Za-z0-9+/])|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}"
            r"|AIza[0-9A-Za-z_-]{35}|-----BEGIN [A-Z ]*PRIVATE KEY-----|[Bb]earer [A-Za-z0-9._-]{24,}"
            r"|(?:api[_-]?key|secret|token)['\"]?\s*[:=]\s*['\"][A-Za-z0-9._-]{16,}['\"]", 0, "a credential"),
    ("bluesky", r"bluesky|bsky\.(?:app|social)", re.I, "Peter's Bluesky follows left the corpus on 1 Dec; any trace needs a look"),
    ("google-fonts", r"googleapis|gstatic", re.I, "a third-party request an HN reader sees"),
    ("third-party-request", r"""(?:<(?:link(?![^>]*\brel=["']?canonical)|script|img|iframe|source|video|audio|embed|object|image|use)\b[^>]*?\b(?:src|href|srcset|poster|data)\s*=\s*["']?"""
                            r"""|url\(\s*["']?|@import\s+["']?)(?:https?:)?//(?!www\.w3\.org/)"""
                            r"""|\b(?:fetch|import|new\s+URL|new\s+Worker|new\s+EventSource|new\s+WebSocket|sendBeacon)\(\s*['"`](?:https?:|wss?:)?//""",
     re.I, "a request to another host on load (an outbound link a person clicks is fine and is not matched in JS strings)"),
]
LONG = 300
B64 = re.compile(r"^[A-Za-z0-9+/_-]+={0,2}$")   # base64 or base64url: packed numbers, not text

# the published files: anything else in the folder is a hit
ALLOW = [r"index\.html", r"404\.html", r"favicon\.svg", r"favicon\.ico", r"apple-touch-icon\.png", r"robots\.txt", r"_headers",
         r"assets/app\.[0-9a-f]{10}\.(?:js|css)", r"assets/atlas\.v1\.[0-9a-f]{10}\.json", r"assets/picks\.v1\.[0-9a-f]{10}\.json",
         r"assets/fonts/[a-z0-9-]+\.[0-9a-f]{10}\.woff2", r"licences/[a-z0-9-]+-OFL\.txt",
         r"p/[a-z0-9-]+(?:/index)?\.html", r"method/index\.html", r"method/[a-z0-9-]+\.(?:svg|png|webp)",
         r"og/[a-z0-9-]+\.(?:png|jpg)", r"data/[a-z0-9.-]+\.(?:json|csv|txt)",
         # share-links-og: the works' keys, the place pages and their card images, the place codes' redirects
         r"assets/(?:keys|graph)\.v1\.[0-9a-f]{10}\.json", r"assets/poster\.[0-9a-f]{10}\.webp", r"assets/fonts\.[0-9a-f]{10}\.css", r"_redirects",
         r"p/(?:p\.css|go\.js|index\.json)", r"og/(?:home|[rc]\d+)\.[0-9a-f]{10}\.png"]


def map_paths(path=REPO / "areas" / "public.yaml"):
    """The addresses of the site's other maps (areas/public.yaml): files under any other folder stay a hit."""
    return [p for p in re.findall(r'\{\s*path:\s*"?([a-z][a-z0-9-]*)"?\s*,', path.read_text())] if path.exists() else []


MAPS = map_paths()
if MAPS:
    ALLOW.append("(?:" + "|".join(MAPS) + r")/(?:index\.html|method/index\.html|(?:method/)?page\.[0-9a-f]{10}\.css|app\.[0-9a-f]{10}\.js"
                 r"|(?:atlas|picks|keys|graph)\.v1\.json)")
ALLOW_RE = re.compile("^(?:" + "|".join(ALLOW) + ")$")
# rules about the AI map's own past, which say nothing about the titles of another public map's works
NOT_FOR_MAPS = {"bluesky"}


def local_rules(repo=REPO):
    """The rule made from the local exclude list, and a sentence to print when there is no list: ([rule], None) or
    ([], sentence). A git worktree has no ignored files of its own, so the main checkout's list counts too."""
    roots = [pathlib.Path(repo)]
    dotgit = roots[0] / ".git"
    if dotgit.is_file():   # a worktree: .git is a file that names <main checkout>/.git/worktrees/<name>
        m = re.match(r"gitdir: (.+)/\.git/worktrees/", dotgit.read_text())
        if m:
            roots.append(pathlib.Path(m.group(1)))
    files = next((fs for fs in (sorted(r.glob("areas/*/" + LOCAL_LIST)) for r in roots) if fs), [])
    if not files:
        return [], (f"scan: no areas/*/{LOCAL_LIST} here, so the rule \"{LOCAL_RULE}\" is off and the other rules run "
                    "(areas/ai-discourse/exclude_orgs.example.txt says how to make the list)")
    pats = []
    for f in files:
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if line.strip() and not line.lstrip().startswith("#"):
                try:
                    re.compile(line.strip())
                except re.error as e:   # name the line, not its text
                    sys.exit(f"scan: line {n} of {f} is not a Python regex ({e.msg})")
                pats.append(line.strip())
    why = "an organisation on the maintainer's local exclude list: off limits"
    return [(LOCAL_RULE, pat, re.I, why) for pat in pats], None


def _module_of(text, pos):
    """In the bundled app script, the src/ module a position came from and the line inside it."""
    marks = [(m.start(), m.group(1), m.end()) for m in re.finditer(r"/\* ======== src/([\w.-]+) ======== \*/\n", text[:pos])]
    if not marks:
        return None
    _, name, body = marks[-1]
    return f"src/{name}:{text.count(chr(10), body, pos) + 1}"


def _context(text, a, b, pad=70):
    s = text[max(0, a - pad):min(len(text), b + pad)]
    return re.sub(r"\s+", " ", s).strip()


def _long_strings(obj, path, out):
    if isinstance(obj, str):
        if len(obj) > LONG and not B64.match(obj):
            out.append((path, obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _long_strings(v, f"{path}.{k}", out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _long_strings(v, f"{path}[{i}]", out)


def load_waivers(path=WAIVERS):
    return json.loads(path.read_text()) if path.exists() else []


def _waiver_for(hit, waivers, text=None, start=None):
    """A waiver names a rule, a file pattern and a piece of text that holds the match. It covers this hit only when that
    piece, laid over the match, is exactly the text around it (so a waiver never spreads to a neighbour)."""
    for w in waivers:
        if w["rule"] != hit["rule"] or not re.fullmatch(w.get("file", ".*"), hit["file"]):
            continue
        ctx = w["context"]
        if text is None:
            if ctx in hit["context"]:
                return w["why"]
            continue
        k = ctx.lower().find(hit["match"].lower())
        if k >= 0 and text[start - k:start - k + len(ctx)] == ctx:
            return w["why"]
    return None


def scan(root, waivers=None, local=None):
    """Every hit in the folder: a list of dicts {rule, why, file, line, where, match, context, waived}.
    local: the rules of the local exclude list (default: read it; pass [] to scan without it)."""
    root = pathlib.Path(root)
    waivers = load_waivers() if waivers is None else waivers
    local = local_rules()[0] if local is None else local
    hits = []
    for f in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = f.relative_to(root).as_posix()
        if not ALLOW_RE.match(rel):
            hits.append({"rule": "not-allowlisted", "why": "a file the allowlist does not name", "file": rel, "line": 0,
                         "where": None, "match": rel, "context": f"{f.stat().st_size} bytes"})
        if f.suffix.lower() not in TEXT:
            continue
        text = f.read_text(errors="replace")
        is_app = rel.startswith("assets/app.") and rel.endswith(".js")
        other = rel.split("/")[0] in MAPS
        for name, pat, flags, why in RULES + list(local):
            if other and name in NOT_FOR_MAPS:
                continue
            for m in re.finditer(pat, text, flags):
                h = {"rule": name, "why": why, "file": rel, "line": text.count("\n", 0, m.start()) + 1,
                     "where": _module_of(text, m.start()) if is_app else None,
                     "match": m.group(0), "context": _context(text, m.start(), m.end())}
                if name == LOCAL_RULE:   # the report says where, never what: the names stay in the local file
                    h["match"], h["context"], h["waived"] = LOCAL_MASK, LOCAL_MASK, None
                else:
                    h["waived"] = _waiver_for(h, waivers, text, m.start())
                hits.append(h)
        if f.suffix.lower() == ".json":
            found = []
            _long_strings(json.loads(text), "$", found)
            for path, s in found:
                hits.append({"rule": "long-text", "why": f"a string over {LONG} characters that is not packed numbers: fetched or "
                             "written text does not ship (pipeline/PUBLISHED.md)", "file": rel, "line": 0, "where": path,
                             "match": f"{len(s)} characters", "context": re.sub(r"\s+", " ", s[:160]) + "..."})
    for h in hits:
        if "waived" not in h:
            h["waived"] = _waiver_for(h, waivers)
    return hits


def summary(hits):
    from collections import Counter
    live = [h for h in hits if not h["waived"]]
    c = Counter(h["rule"] for h in live)
    return {"hits": len(hits), "failing": len(live), "waived": len(hits) - len(live), "by_rule": dict(c.most_common())}


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    local, note = local_rules()
    if note:
        print(note, file=sys.stderr)   # beside the report, so --json stays one JSON document
    hits = scan(argv[0], local=local)
    if "--json" in argv:
        print(json.dumps({"summary": summary(hits), "hits": hits}, indent=1, ensure_ascii=False))
    else:
        for h in hits:
            tag = "waived" if h["waived"] else "HIT"
            loc = f"{h['file']}:{h['line']}" + (f" ({h['where']})" if h["where"] else "")
            print(f"{tag:6} {h['rule']:20} {loc}\n       {h['context'][:200]}")
        print(json.dumps(summary(hits)))
    return 1 if summary(hits)["failing"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
