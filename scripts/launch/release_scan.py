#!/usr/bin/env python3
"""Scan a folder that is meant to go public: a data release or a repo copy. Read only.

  python3 scripts/launch/release_scan.py data release/atlas-data-v1     # CSVs against release_fields.py, plus the text scan
  python3 scripts/launch/release_scan.py text release/repo-dryrun        # every text file, line by line
  add --json to print the findings as JSON; the exit code is 1 when a finding is not waived or a waiver is too large

The text scan looks for private hosts and paths, key patterns and the private deny list (employer names). The deny
list lives outside the repo: $ATLAS_DENY_FILE or ~/.config/canon-atlas/deny.txt, one regex per line. Without it the
scan fails, so a missing list can never pass for a clean scan. The patterns below are written so this file does not
match itself.

Waivers (text mode only): release-scan-waivers.json, next to this file, lists the hits that were looked at and stay,
each with its rule, a pattern for the file's path, how many hits it covers and why. A waived hit is still counted and
still in the JSON. One hit more than a waiver's number is a finding again, so the scan can gate a push: 0 on a tree
where every hit is known, 1 on a new one. Every match counts, also two on one line. A waiver whose number is larger
than the hits in the tree gives 1 as well: the room left in it would let a new hit pass, so lower the number when a
hit goes. A key or a name on the deny list can never be waived, and a waiver for a private host has to give the text
it is about. The numbers are for the copy that goes public (the kept files, with the private hosts already
rewritten). Run the gate on that copy: on the private working tree the files that are left out and the hosts that
are still real are findings, as they should be.
"""
import csv, json, os, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from release_fields import FILES, LEFT_OUT, LONG, LONG_OK  # noqa: E402

csv.field_size_limit(10_000_000)

PRIVATE = {
    "tailnet host": r"t[s]\.net\b",
    "box name": r"\bpk-[a-z][a-z0-9]{2,}(?:-[a-z0-9]+)*",   # by shape: the names themselves are not spelled here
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
WAIVERS = HERE / "release-scan-waivers.json"
WAIVERS_REL = WAIVERS.relative_to(HERE.parents[1]).as_posix()   # where the waiver file sits in a copy of the repo
DENY_RULE = "deny list (employer)"
NEVER_WAIVED = set(KEYS) | {DENY_RULE}                           # a credential or an off-limits name is fixed, not waived
NEEDS_CONTEXT = {"tailnet host", "box name", "workers host"}     # a host waiver names its text: never a whole file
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
        r.append((DENY_RULE, d))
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
        # the waiver file quotes the text it waives, so only the rules that are never waived read it
        here = [r for r in rs if r[0] in NEVER_WAIVED] if p == root / WAIVERS_REL else rs
        for i, line in enumerate(text.splitlines(), 1):
            for name, rx in here:
                # a rule that can be waived counts every match: a second hit on a line that holds a waived one (a data
                # file can be one long line) is then one hit more than the waiver's number. The others stop a line at one.
                for m in (rx.finditer(line) if name in PRIVATE else filter(None, [rx.search(line)])):
                    ex = line[max(0, m.start() - 40):m.end() + 40].strip()
                    if name.startswith("deny") or name in KEYS:
                        ex = ex.replace(m.group(0), "*" * len(m.group(0)))
                    out.append((name, str(p.relative_to(root)), i, ex[:160]))
    return out


def load_waivers(path=WAIVERS):
    """The waivers, checked: a list of {rule, file, hits, why} with an optional context. A bad entry stops the scan."""
    ws = json.loads(pathlib.Path(path).read_text()) if pathlib.Path(path).exists() else []
    known = set(PRIVATE)
    for n, w in enumerate(ws, 1):
        miss = [k for k in ("rule", "file", "hits", "why") if not w.get(k)]
        if miss:
            sys.exit(f"waiver {n}: no {', '.join(miss)}")
        if w["rule"] in NEVER_WAIVED:
            sys.exit(f"waiver {n}: the rule \"{w['rule']}\" can never be waived")
        if w["rule"] not in known:
            sys.exit(f"waiver {n}: no rule is called \"{w['rule']}\"")
        if w["rule"] in NEEDS_CONTEXT and not w.get("context"):
            sys.exit(f"waiver {n}: a waiver for \"{w['rule']}\" has to give a context, the text it is about")
        if not isinstance(w["hits"], int) or w["hits"] < 1:
            sys.exit(f"waiver {n}: hits has to be a whole number, 1 or more")
        re.compile(w["file"])
    return ws


def split_waived(found, waivers):
    """(open, waived, notes). A waiver covers a finding of its rule in a file its pattern matches whole and, when it
    gives a context, only where that text is in the excerpt (the 40 characters either side of the match). It covers
    at most `hits` findings; the first waiver that fits takes the finding, so one with a context goes before a wider
    one. waived is a list of (finding, why); notes say which waivers are too small or larger than the tree needs."""
    used = [0] * len(waivers)
    over = [0] * len(waivers)
    open_, waived = [], []
    for f in found:
        rule, path, _, excerpt = f
        fits = [k for k, w in enumerate(waivers) if w["rule"] == rule and re.fullmatch(w["file"], path)
                and w.get("context", "") in excerpt]
        k = next((k for k in fits if used[k] < waivers[k]["hits"]), None)
        if k is None:
            open_.append(f)
            for j in fits[:1]:
                over[j] += 1
        else:
            used[k] += 1
            waived.append((f, waivers[k]["why"]))
    notes = []
    for k, w in enumerate(waivers):
        name = f"\"{w['rule']}\" in {w['file']}" + (f" ({w['context']})" if w.get("context") else "")
        if over[k]:
            notes.append(f"more hits than the waiver allows: {name}: {w['hits']} waived, {over[k]} more found")
        elif used[k] < w["hits"]:
            notes.append(f"waiver larger than the tree needs: {name}: {used[k]} of {w['hits']} used, lower the number")
    return open_, waived, notes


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
    if sys.argv[1] == "data":
        found, waived, notes = scan_data(sys.argv[2]), [], []
    else:
        found, waived, notes = split_waived(scan_text(sys.argv[2]), load_waivers())
    if "--json" in sys.argv:
        keys = ("rule", "path", "line", "excerpt")
        print(json.dumps([dict(zip(keys, f), waived=None) for f in found]
                         + [dict(zip(keys, f), waived=why) for f, why in waived], indent=1, ensure_ascii=False))
        for n in notes:
            print(n, file=sys.stderr)
    else:
        by = {}
        for f in found:
            by.setdefault(f[0], []).append(f)
        for k, v in by.items():
            print(f"{k}: {len(v)} (first: {v[0][1]}:{v[0][2]} {v[0][3][:90]})")
        for n in notes:
            print(n)
        if waived:
            print(f"{len(waived)} known hits, waived in {WAIVERS.name}")
        print(f"{len(found)} findings" if found else f"no finding, but waivers larger than the tree needs: {len(notes)}" if notes
              else "clean")
    # a waiver with room left would let a new hit pass, so it fails the gate like a finding does
    sys.exit(1 if found or notes else 0)


if __name__ == "__main__":
    main()
