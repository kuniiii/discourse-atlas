#!/usr/bin/env python3
"""Parity check for the pipeline migration (pipeline/DESIGN.md section 7).

Runs the full page build (atlas-v3/build.py, which also runs names_guard and assembles index.html), then
atlas-v3/checks/recompute.py, then compares atlas-v3/data.json with the golden copy as canonical JSON and reports the
first differing keys. It also says which build inputs differ from the golden snapshot (information, not a failure:
step 4 changes items.jsonl on purpose).

  .venv/bin/python pipeline/parity.py              # build, recompute, compare
  .venv/bin/python pipeline/parity.py --no-build   # compare the data.json on disk only
  .venv/bin/python pipeline/parity.py --twice      # build twice and say whether the two data.json are identical
  .venv/bin/python pipeline/parity.py --snapshot   # (re)write GOLDEN/hashes.json from the files on disk

Run heavy builds under the memory cap:
  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 .venv/bin/python pipeline/parity.py

Determinism (measured 5 Dec 2026): see GOLDEN/determinism.json. Floats are compared with a relative tolerance of
FLOAT_TOL (0 means exact); everything else must be equal.
Exit 0 on parity, 1 on any difference or failed step.
"""
import hashlib, json, math, pathlib, shutil, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
V3 = ROOT / "atlas-v3"
PY = ROOT / ".venv" / "bin" / "python"
GOLDEN = ROOT / "attic" / "golden-2026-12-05"
DATA = V3 / "data.json"
COPY_MAX = 20_000_000          # bigger files are recorded by sha256 only
FLOAT_TOL = 0.0                # the build is byte-deterministic (determinism.json); keep exact
SHOW = 20                      # differences to print

# what the page build reads (atlas-v3/build.py load(), names_guard.check(), the foot's ai-audit-history), plus the
# output itself. phrase_map.json is not read by build.py; it is kept for the other corpus consumers.
INPUTS = ["corpus/items.jsonl", "corpus/map.json", "corpus/phrases.json", "corpus/item_phrases.json",
          "corpus/currents.json", "corpus/counts.json", "corpus/phrase_map.json",
          "corpus/work/names-map.json", "corpus/work/names-currents.json", "corpus/work/names-members.json",
          "corpus/work/ai-audit-history.json"]
OUTPUTS = ["atlas-v3/data.json"]
LABELS = ROOT / "areas" / "ai-discourse" / "labels"
# where each golden input lives now (step 2 moved the work files the build reads into the committed labels folder)
NOW = {rel: (f"areas/ai-discourse/labels/{rel.rsplit('/', 1)[1]}" if rel.startswith("corpus/work/") else rel) for rel in INPUTS}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def snapshot():
    """Copy small files into GOLDEN (keeping relative paths) and record every file's sha256 in hashes.json."""
    rec = {"made": "pipeline/parity.py --snapshot: the golden state the migration must keep (taken 5 Dec 2026, after "
                   "fix_stranded.py). Files over 20 MB are not copied; their sha256 is the record.",
           "files": {}}
    for rel in INPUTS + OUTPUTS:
        src = ROOT / rel
        size = src.stat().st_size
        copied = size <= COPY_MAX
        if copied:
            dst = GOLDEN / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists() or sha(dst) != sha(src):
                shutil.copy2(src, dst)
        rec["files"][rel] = {"sha256": sha(src), "bytes": size, "copied": copied}
    (GOLDEN / "hashes.json").write_text(json.dumps(rec, indent=1) + "\n")
    print(f"snapshot: {len(rec['files'])} files in {GOLDEN.relative_to(ROOT)}/hashes.json")


def run(args, label, head=False):
    t = time.time()
    r = subprocess.run(args, cwd=V3 if "build.py" in args[-1] else ROOT, capture_output=True, text=True)
    lines = (r.stdout + r.stderr).strip().splitlines()
    tail = lines[1:3] if head and r.returncode == 0 else lines[-3:]
    print(f"{label}: exit {r.returncode} in {time.time() - t:.0f} s" + ("" if not tail else "\n    " + "\n    ".join(tail)))
    return r.returncode == 0


def build():
    return run([str(PY), "build.py"], "build")


def recompute():
    return run([str(PY), str(V3 / "checks" / "recompute.py")], "recompute", head=True)


def diff(a, b, path="$", out=None, tol=FLOAT_TOL):
    """Walk two JSON values with sorted dict keys; collect the paths where they differ."""
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append((f"{path}.{k}", "only in golden" if k in a else "only in new"))
            else:
                diff(a[k], b[k], f"{path}.{k}", out, tol)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            out.append((path, f"length {len(a)} -> {len(b)}"))
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, f"{path}[{i}]", out, tol)
    elif isinstance(a, float) or isinstance(b, float):
        ok = (type(a) in (int, float) and type(b) in (int, float)
              and (a == b or (tol and math.isclose(a, b, rel_tol=tol, abs_tol=tol))))
        if not ok:
            out.append((path, f"{a!r} -> {b!r}"))
    elif a != b or type(a) is not type(b):
        out.append((path, f"{str(a)[:60]!r} -> {str(b)[:60]!r}"))
    return out


def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def compare(golden_path, new_path, label="data.json"):
    a, b = json.loads(golden_path.read_text()), json.loads(new_path.read_text())
    if canonical(a) == canonical(b):
        print(f"{label}: identical to golden as canonical sorted JSON "
              f"(bytes {'identical' if sha(golden_path) == sha(new_path) else 'differ in layout only'})")
        return True
    d = diff(a, b)
    if not d:
        print(f"{label}: equal within float tolerance {FLOAT_TOL}")
        return True
    tops = sorted({p.split("[")[0].split(".")[1] for p, _ in d if p.count(".") >= 1})
    print(f"{label}: {len(d)} differences, under top-level keys {tops}; first {min(SHOW, len(d))}:")
    for p, why in d[:SHOW]:
        print(f"    {p}: {why}")
    return False


def inputs_report():
    rec = json.loads((GOLDEN / "hashes.json").read_text())["files"]
    changed = [NOW[rel] for rel in INPUTS if sha(ROOT / NOW[rel]) != rec[rel]["sha256"]]
    print("inputs: " + ("all equal to golden" if not changed else "differ from golden (expected only when a step "
                                                                      "changes them on purpose): " + ", ".join(changed)))
    # the corpus/work copies of the labels stay for older readers; say when they drift from the committed ones
    drift = [f.name for f in sorted(LABELS.glob("*")) if f.name != "MANIFEST.json" and (ROOT / "corpus" / "work" / f.name).exists()
             and sha(f) != sha(ROOT / "corpus" / "work" / f.name)]
    if drift:
        print("labels: these differ from their old corpus/work copies (older readers see the old ones): " + ", ".join(drift))


def main():
    a = set(sys.argv[1:])
    if "--snapshot" in a:
        snapshot(); return 0
    golden_data = GOLDEN / "atlas-v3" / "data.json"
    if "--twice" in a:
        if not build(): return 1
        first = GOLDEN.parent / "parity-first-build.json"
        shutil.copy2(DATA, first)
        if not build(): return 1
        same_bytes = sha(first) == sha(DATA)
        print(f"twice: two builds give {'identical bytes' if same_bytes else 'different bytes'}")
        ok = same_bytes or compare(first, DATA, "second build against first")
        first.unlink()
        return 0 if ok else 1
    ok = True
    if "--no-build" not in a:
        ok = build() and recompute()
    inputs_report()
    ok = compare(golden_data, DATA) and ok
    print("PARITY " + ("PASSES" if ok else "FAILS"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
