"""The committed labels (areas/ai-discourse/labels/) must be the files MANIFEST.json describes, byte for byte.

MANIFEST.json gives each file (or each file of a pattern such as review-out-*.tsv) a sha256. `check` fails when a file
and its hash disagree, when a file has no entry, or when an entry has no file, so a label cannot change unnoticed.
After a deliberate change (a new Jev run, a new review, renaming a group), run `stamp` and commit the MANIFEST with it.
For the model-made files the MANIFEST also records the sha256 of the brief each was made from, where that brief is
still on disk (corpus/work/naming-brief.json, corpus/work/review-in-*.tsv); those were recorded after the fact.

  .venv/bin/python scripts/corpus/labels_check.py check     exit 1 on any difference (pipeline/parity.py runs it)
  .venv/bin/python scripts/corpus/labels_check.py stamp     write the hashes into MANIFEST.json
"""
import fnmatch
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
LABELS = paths.LABELS
MANIFEST = os.path.join(LABELS, "MANIFEST.json")
WORK = os.path.join(ROOT, "corpus", "work")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def files_of(name):
    """The label files an entry covers: the file itself, or every file matching its pattern."""
    return sorted(f for f in os.listdir(LABELS) if fnmatch.fnmatch(f, name)) if "*" in name else [name]


def now_hashes(M):
    out = {}
    for name in M["files"]:
        out[name] = {f: sha(os.path.join(LABELS, f)) for f in files_of(name) if os.path.exists(os.path.join(LABELS, f))}
    return out


def compare(manifest_files, on_disk, got):
    """The check on data: manifest_files is MANIFEST.json's "files", on_disk the names in labels/, got the sha256 of
    each file each entry covers ({entry: {file: sha256}}). Returns the problems (empty when all match)."""
    bad = []
    covered = set().union(*[set(g) for g in got.values()], {n for n in manifest_files if "*" not in n}, {"MANIFEST.json"})
    for f in sorted(set(on_disk) - covered):
        bad.append(f"{f}: in labels/ but not in MANIFEST.json")
    for name in manifest_files:
        want = manifest_files[name].get("sha256")
        if want is None:
            bad.append(f"{name}: no sha256 in MANIFEST.json (labels_check.py stamp)")
            continue
        want = want if isinstance(want, dict) else {name: want}
        have = got.get(name, {})
        for f in sorted(set(want) | set(have)):
            if want.get(f) != have.get(f):
                bad.append(f"{f}: " + ("missing" if f not in have else "not in the MANIFEST" if f not in want else "changed since it was stamped"))
    return bad


def check():
    M = json.load(open(MANIFEST))
    bad = compare(M["files"], os.listdir(LABELS), now_hashes(M))
    if bad:
        print("labels: " + "; ".join(bad))
        return 1
    print(f"labels: {sum(len(files_of(n)) for n in M['files'])} files match MANIFEST.json")
    return 0


def stamp():
    raw = open(MANIFEST).read()
    M = json.loads(raw)
    for name, got in now_hashes(M).items():
        M["files"][name]["sha256"] = got[name] if "*" not in name else got
    # the briefs the model-made labels came from, where they are still on disk (recorded once, after the fact)
    if os.path.exists(os.path.join(WORK, "naming-brief.json")) and "input_sha256" not in M["files"]["names-map.json"]:
        M["files"]["names-map.json"]["input_sha256"] = {"corpus/work/naming-brief.json": sha(os.path.join(WORK, "naming-brief.json")),
                                                        "recorded": f"{time.strftime('%Y-%m-%d')}, after the fact: the brief on disk then"}
    rev = M["files"].get("review-out-*.tsv")
    if rev is not None and "input_sha256" not in rev:
        ins = {f"corpus/work/{f}": sha(os.path.join(WORK, f)) for f in sorted(os.listdir(WORK)) if fnmatch.fnmatch(f, "review-in-*.tsv")}
        if ins:
            rev["input_sha256"] = {**ins, "recorded": f"{time.strftime('%Y-%m-%d')}, after the fact: the briefs on disk then "
                                                      "(not every review-out file has its review-in file any more)"}
    open(MANIFEST, "w").write(json.dumps(M, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print("stamped", len(M["files"]), "entries")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    sys.exit(stamp() if cmd == "stamp" else check())
