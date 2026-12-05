#!/usr/bin/env python3
"""Scan a folder that is meant to go public: a data release or a repo copy. Read only.

  python3 scripts/launch/release_scan.py data release/atlas-data-v1     # CSVs against release_fields.py, plus the text scan
  python3 scripts/launch/release_scan.py text release/repo-dryrun        # every text file, line by line
  add --json to print the findings as JSON; the exit code is 1 when anything is found

The text scan looks for private hosts and paths, key patterns and the private deny list (employer names). The deny
list lives outside the repo: $ATLAS_DENY_FILE or ~/.config/canon-atlas/deny.txt, one regex per line. Without it the
scan fails, so a missing list can never pass for a clean scan. The patterns below are written so this file does not
match itself.
"""
import csv, json, os, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from release_fields import FILES, LEFT_OUT, LONG, LONG_OK  # noqa: E402

csv.field_size_limit(10_000_000)

PRIVATE = {
    "tailnet host": r"t[s]\.net\b",
    "box name": r"pk-optipl[e]x|pk-mb[p]-m4",
    "workers host": r"worker[s]\.dev\b",
    "private tool path": r"dot[c]laude",
    "Jev key path": r"\.config/je[v]\b",
    "home path": r"/home/p[k]\b|/Users/peterku[n]\b",
    "social feed": r"[B]luesky|bsky\.ap[p]",
    "personal records": r"mine\.json[l]|related\.jso[n]\b",
    "google fonts or APIs": r"googleapi[s]\.com",
    "maker's name in a code note": r"\bPete[r]'s\b|\bPete[r] (?:said|wants|asked|decides|picked)\b",
}
KEYS = {
    "Anthropic or OpenAI key": r"\bsk-(?:ant-)?[A-Za-z0-9_-]{24,}",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "AWS key id": r"\bAKI[A][0-9A-Z]{16}\b",
    "Google API key": r"\bAI[z]a[0-9A-Za-z_-]{35}\b",
    "Slack token": r"\bxox[baprs]-[A-Za-z0-9-]{10,}",
    "private key block": r"-----BEGIN [A-Z ]*PRIVAT[E] KEY-----",
    "bearer literal": r"Bearer [A-Za-z0-9._~+/-]{24,}",
}
TEXT_EXT = {".py", ".js", ".mjs", ".json", ".jsonl", ".md", ".html", ".css", ".csv", ".tsv", ".txt", ".yaml", ".yml",
            ".toml", ".sh", ".svg", ""}


def deny_patterns():
    p = pathlib.Path(os.environ.get("ATLAS_DENY_FILE") or os.path.expanduser("~/.config/canon-atlas/deny.txt"))
    if not p.exists():
        return None
    pats = [l.strip() for l in p.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]
    return re.compile("|".join(f"(?:{x})" for x in pats), re.I) if pats else None


def rules():
    r = [(k, re.compile(v, re.I)) for k, v in PRIVATE.items()] + [(k, re.compile(v)) for k, v in KEYS.items()]
    d = deny_patterns()
    if d is not None:
        r.append(("deny list (employer)", d))
    return r, d is not None


# In the data's own words (titles, abstracts, links) these rules hit real research and real links, not leaks.
SOURCE_WORDS = {"title", "abstract", "url", "ext_url", "display", "phrase", "label_by_code"}
SOURCE_WORDS_OK = {"social feed", "google fonts or APIs"}


def scan_text(root, files=None):
    """Findings for every text file under root: (rule, path, line, excerpt). Excerpts of deny-list hits are masked."""
    root = pathlib.Path(root)
    rs, have_deny = rules()
    out = []
    if not have_deny:
        out.append(("deny list missing", "", 0, "set ATLAS_DENY_FILE or write ~/.config/canon-atlas/deny.txt"))
    paths = files if files is not None else sorted(p for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)
    for p in paths:
        p = pathlib.Path(p)
        if p.suffix.lower() not in TEXT_EXT:
            continue
        try:
            text = p.read_text(errors="replace")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for name, rx in rs:
                m = rx.search(line)
                if m:
                    ex = line[max(0, m.start() - 40):m.end() + 40].strip()
                    if name.startswith("deny") or name in KEYS:
                        ex = ex.replace(m.group(0), "*" * len(m.group(0)))
                    out.append((name, str(p.relative_to(root)), i, ex[:160]))
    return out


def scan_data(root):
    """The release's CSVs against the field list: the files, their columns, no left-out field, the long-text rule,
    links that are links. Then the text scan."""
    root = pathlib.Path(root)
    rs, have_deny = rules()
    out = [] if have_deny else [("deny list missing", "", 0, "set ATLAS_DENY_FILE or write ~/.config/canon-atlas/deny.txt")]
    for name, (_, cols) in FILES.items():
        p = root / name
        if not p.exists():
            out.append(("file missing", name, 0, ""))
            continue
        want = [c[0] for c in cols]
        with open(p, newline="") as f:
            rd = csv.reader(f)
            head = next(rd)
            if head != want:
                out.append(("columns differ from release_fields.py", name, 1, f"{head} != {want}"))
            for col in head:
                if col in LEFT_OUT:
                    out.append(("left-out field present", name, 1, col))
            url_cols = [i for i, c in enumerate(head) if c in ("url", "ext_url")]
            for ln, row in enumerate(rd, 2):
                for i, v in enumerate(row):
                    for rname, rx in rs:
                        if rname in SOURCE_WORDS_OK and head[i] in SOURCE_WORDS:
                            continue
                        m = rx.search(v)
                        if m:
                            hide = rname.startswith("deny") or rname in KEYS
                            ex = "*" * len(m.group(0)) if hide else v[max(0, m.start() - 40):m.end() + 40]
                            out.append((rname, name, ln, f"{head[i]}: {ex[:120]}"))
                    if len(v) > LONG and (name, head[i]) not in LONG_OK:
                        out.append((f"value over {LONG} characters", name, ln, f"{head[i]}: {v[:60]}..."))
                for i in url_cols:
                    if row[i] and not row[i].startswith(("https://", "http://")):
                        out.append(("link is not http(s)", name, ln, row[i][:80]))
    extra = sorted(p.name for p in root.glob("*.csv") if p.name not in FILES)
    for e in extra:
        out.append(("csv not in release_fields.py", e, 0, ""))
    rest = [p for p in sorted(root.rglob("*")) if p.is_file() and p.suffix != ".csv" and ".git" not in p.parts]
    return out + [f for f in scan_text(root, rest) if f[0] != "deny list missing"]


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("data", "text"):
        print(__doc__)
        sys.exit(2)
    found = scan_data(sys.argv[2]) if sys.argv[1] == "data" else scan_text(sys.argv[2])
    if "--json" in sys.argv:
        print(json.dumps([dict(zip(("rule", "path", "line", "excerpt"), f)) for f in found], indent=1, ensure_ascii=False))
    else:
        by = {}
        for f in found:
            by.setdefault(f[0], []).append(f)
        for k, v in by.items():
            print(f"{k}: {len(v)} (first: {v[0][1]}:{v[0][2]} {v[0][3][:90]})")
        print("clean" if not found else f"{len(found)} findings")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
