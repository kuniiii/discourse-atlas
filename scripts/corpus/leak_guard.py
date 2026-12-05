"""Stops private hosts and local paths from shipping in a page or an export, and unfinished text from a release.

  .venv/bin/python -I scripts/corpus/leak_guard.py FILE_OR_FOLDER...   [--release]

PRIVATE patterns always fail: a tailnet host (*.ts.net), a home folder (/home/<user>/, /Users/<user>/), and any line
of areas/<area>/leak_patterns.local.txt (gitignored: the maintainer's own host names, one regex per line).
UNFINISHED patterns (the placeholder marker, in capitals) warn in a working build and fail with --release (the export
runs with it).
atlas-v3/build.py runs check() on the files it writes.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402

PRIVATE = [r"[A-Za-z0-9-]+\.[A-Za-z0-9-]+\.ts\.net\b", r"/home/[a-z_][a-z0-9_-]*/", r"/Users/[A-Za-z][A-Za-z0-9._-]*/"]
UNFINISHED = ["PLACE" "HOLDER"]   # written in two parts so this file does not trip its own scan
LOCAL = os.path.join(paths.AREA, "leak_patterns.local.txt")
TEXT = (".html", ".js", ".mjs", ".json", ".jsonl", ".md", ".py", ".txt", ".css", ".yaml", ".yml", ".toml", ".tsv", ".csv",
        ".ts", ".jsonc", ".svg", ".sh", ".cfg", ".ini", "")


def private_patterns():
    pats = list(PRIVATE)
    if os.path.exists(LOCAL):
        pats += [l.strip() for l in open(LOCAL) if l.strip() and not l.lstrip().startswith("#")]
    return pats


def files_in(targets):
    for t in targets:
        if os.path.isdir(t):
            for d, dirs, fs in os.walk(t):
                dirs[:] = [x for x in dirs if x not in (".git", "node_modules", ".venv", "__pycache__")]
                for f in sorted(fs):
                    yield os.path.join(d, f)
        else:
            yield t


def scan(targets, patterns):
    """(file, pattern, the matched text) for every hit in a text file under the targets."""
    rx = [(p, re.compile(p)) for p in patterns]
    hits = []
    for f in files_in(targets):
        if os.path.splitext(f)[1].lower() not in TEXT:
            continue
        try:
            s = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for p, r in rx:
            for m in r.finditer(s):
                hits.append((f, p, m.group(0)))
    return hits


def check(targets, release=False, quiet=False, base=None):
    rel = (lambda f: os.path.relpath(f, base)) if base else paths.rel
    bad = scan(targets, private_patterns())
    unfinished = scan(targets, UNFINISHED)
    if unfinished and not release and not quiet:
        print("leak_guard: warning, unfinished text a release would refuse: "
              + "; ".join(sorted({f"{rel(f)}: {t}" for f, _, t in unfinished})[:5]))
    if release:
        bad += unfinished
    if bad:
        shown = sorted({f"{rel(f)}: {t}" for f, _, t in bad})
        sys.exit(f"leak_guard: {len(bad)} private or unfinished strings in shipped files, e.g.\n  " + "\n  ".join(shown[:12]))
    return True


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check(args or ["."], release="--release" in sys.argv)
    print("leak_guard: no private strings" + (" and nothing unfinished" if "--release" in sys.argv else ""))
