#!/usr/bin/env python3
"""Make a narrow fresh copy of this repository: the files on the allow list below, copied into a new folder with a new
history (one first commit), never this repository's history.

The public repository was not made this way: it is a filtered copy of the project's history, and pipeline/PUBLISHED.md
says what it carries. This copy is narrower: the pipeline, its configuration and labels, the atlas-v3 page code and the
tests. It leaves out the map page (atlas-v4/) and the derived corpus files (corpus/*.json), which the public
repository carries.

  .venv/bin/python -I scripts/export_public.py DEST [--no-git] [--allow-unfinished]      (make export DEST=...)

What it does, in order:
  1. refuses a DEST that exists and is not empty;
  2. copies the allowlisted files that git tracks (so nothing local or ignored leaks in), minus the deny list;
  3. drops every label file that areas/<area>/labels/MANIFEST.json marks "publishable": false; the copied MANIFEST
     lists only what was copied. The Jev answer files are copied: model answers go into git (decided 5 Dec 2026), and
     those files hold probabilities per item id, no source text;
  4. clears fetch.user_agent in the exported area.yaml, so a clone's fetchers refuse to run until its owner names
     themselves (area.local.yaml or DAP_USER_AGENT);
  5. runs the leak guard as a release (scripts/corpus/leak_guard.py: tailnet hosts, home folders, the maintainer's
     local patterns, and the placeholder marker unless --allow-unfinished) and fails on any hit;
  6. reports what a person should still look at: long text fields in JSON files (possible fetched text) and the words
     in SCAN_WORDS;
  7. git init and one commit in DEST, unless --no-git (nothing is pushed);
  8. runs `make test` in the export when it has a .venv (or says how).
Publishing the result needs the maintainer's explicit OK at that moment.
"""
import fnmatch, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import leak_guard  # noqa: E402
import paths  # noqa: E402

ALLOW = [  # path patterns (fnmatch on the repo-relative path of tracked files)
    "README.md", "Makefile", "pyproject.toml", "uv.lock", ".python-version", ".gitignore", ".env.example", "LICENSE*",
    "NOTICE",
    "scripts/corpus/*.py", "scripts/net/polite.py", "scripts/assemble.py", "scripts/export_public.py",
    "pipeline/DESIGN.md", "pipeline/PUBLISHED.md", "pipeline/parity.py", "pipeline/golden-hashes.json",
    "pipeline/determinism-refit.json",
    "areas/*/area.yaml", "areas/*/lexicon/*", "areas/*/exclude_orgs.example.txt", "areas/*/labels/*",
    "areas/examples/*",                   # the example areas: made-up fixture items, their vectors and generator
    "atlas-v3/build.py", "atlas-v3/src/*", "site/system/*",
    "atlas-v3/checks/*.py", "atlas-v3/checks/*.mjs", "atlas-v3/checks/cases.json", "atlas-v3/checks/package.json",
    "atlas-v3/checks/package-lock.json", "atlas-v3/checks/README.md",
    "jev-compass/precompute.py", "jev-compass/compass.js", "jev-compass/worker/src/index.ts",
    "jev-compass/worker/src/secrets.d.ts", "jev-compass/worker/package.json", "jev-compass/worker/package-lock.json",
    "jev-compass/worker/tsconfig.json", "jev-compass/worker/wrangler.jsonc", "jev-compass/worker/worker-configuration.d.ts",
    "jev-compass/worker/.gitignore",
    "tests/*", "tests/fixtures/*", "corpus/README.md",
]
DENY = [  # kept out: tooling for a private setup, local files, built files with page data, the corpus files
    "scripts/context/*", "scripts/sheet.py", "scripts/common.py", "scripts/lint_page.py", "scripts/check_research_links.py",
    "areas/*/exclude_orgs.local.txt", "areas/*/area.local.yaml", "areas/*/leak_patterns.local.txt",
    "jev-compass/compass.json", "jev-compass/worker/src/fixed.json", "atlas-v3/data.json", "atlas-v3/index.html",
    "atlas-v3/compass.json", "corpus/*.json", "corpus/*.jsonl",
]
SCAN_WORDS = ["dotclaude", ".config/jev", "Bluesky", "Peter", "sketches/", "proposals/", "design/round", r"agent [A-Z]"]
LONG = 400   # a JSON string field this long may be fetched text


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [p for p in out.decode().split("\0") if p]


def pick(files):
    keep = [f for f in files if any(fnmatch.fnmatch(f, a) for a in ALLOW) and not any(fnmatch.fnmatch(f, d) for d in DENY)]
    return sorted(keep)


def unpublishable_labels():
    """Label files MANIFEST.json marks publishable: false, per area (patterns expanded)."""
    out = set()
    for man in sorted(os.listdir(os.path.join(ROOT, "areas"))):
        mp = os.path.join(ROOT, "areas", man, "labels", "MANIFEST.json")
        if not os.path.exists(mp):
            continue
        M = json.load(open(mp))
        for name, meta in M.get("files", {}).items():
            if meta.get("publishable") is False:
                out.add(f"areas/{man}/labels/{name}")
    return out


def long_fields(dest):
    """(file, key, length) for JSON or JSONL string values of LONG characters or more."""
    hits = []
    def walk(x, f, key=""):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, f, k)
        elif isinstance(x, list):
            for v in x:
                walk(v, f, key)
        elif isinstance(x, str) and len(x) >= LONG:
            hits.append((f, key, len(x)))
    for d, _, fs in os.walk(dest):
        if ".git" in d.split(os.sep):
            continue
        for name in fs:
            p = os.path.join(d, name)
            try:
                if name.endswith(".json"):
                    walk(json.load(open(p)), os.path.relpath(p, dest))
                elif name.endswith(".jsonl"):
                    for line in open(p):
                        walk(json.loads(line), os.path.relpath(p, dest))
            except (ValueError, UnicodeDecodeError):
                continue
    return hits


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    dest = os.path.abspath(args[0])
    if dest == ROOT or dest.startswith(ROOT + os.sep):
        sys.exit("DEST must be outside this repository")
    if os.path.exists(dest) and os.listdir(dest):
        sys.exit(f"{dest} exists and is not empty")
    drop = unpublishable_labels()
    files = [f for f in pick(tracked()) if not any(fnmatch.fnmatch(f, d) for d in drop)]
    for f in files:
        os.makedirs(os.path.join(dest, os.path.dirname(f)), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, f), os.path.join(dest, f))
    # the copied MANIFESTs list only the label files that were copied
    for man in sorted(os.listdir(os.path.join(dest, "areas"))):
        mp = os.path.join(dest, "areas", man, "labels", "MANIFEST.json")
        if os.path.exists(mp):
            M = json.load(open(mp))
            have = set(os.listdir(os.path.dirname(mp)))
            M["files"] = {n: v for n, v in M["files"].items() if any(fnmatch.fnmatch(h, n) for h in have)}
            M["export_note"] = "made by scripts/export_public.py: label files marked unpublishable are left out"
            open(mp, "w").write(json.dumps(M, indent=1, ensure_ascii=False) + "\n")
        ap = os.path.join(dest, "areas", man, "area.yaml")
        if os.path.exists(ap):   # a clone must name itself before it fetches
            s = open(ap).read()
            s = re.sub(r"(?m)^(\s*user_agent:).*$", r"\1 null   # set yours in area.local.yaml or DAP_USER_AGENT", s)
            open(ap, "w").write(s)
    print(f"export: {len(files)} files into {dest} (left out by MANIFEST: {sorted(drop) or 'none'})")
    leak_guard.check([dest], release="--allow-unfinished" not in sys.argv, base=dest)
    print("export: leak guard passed" + (" (unfinished text allowed)" if "--allow-unfinished" in sys.argv else ""))
    lf = long_fields(dest)
    if lf:
        by = {}
        for f, k, n in lf:
            by.setdefault((f, k), []).append(n)
        print(f"export: look at these long text fields ({LONG}+ characters; fetched text must not ship):")
        for (f, k), ns in sorted(by.items())[:20]:
            print(f"   {f} [{k}]: {len(ns)} values, longest {max(ns)}")
    words = leak_guard.scan([dest], [re.escape(w) if not w.startswith("agent") else w for w in SCAN_WORDS])
    if words:
        print("export: words to check by hand: "
              + "; ".join(f"{os.path.relpath(f, dest)}: {t}" for f, _, t in words[:15]) + (" ..." if len(words) > 15 else ""))
    print("export: nothing was pushed or published; that needs the maintainer's explicit OK")
    if "--no-git" not in sys.argv:
        subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
        subprocess.run(["git", "add", "-A"], cwd=dest, check=True)
        subprocess.run(["git", "commit", "-q", "-m", "First commit of the Discourse Atlas pipeline export"], cwd=dest, check=True)
        print("export: one first commit in a fresh repository (not pushed)")
    if os.path.exists(os.path.join(dest, ".venv")):
        subprocess.run(["make", "test"], cwd=dest, check=True)
    else:
        print(f"export: to test it: cd {dest} && uv sync --frozen && make test")


if __name__ == "__main__":
    main()
