#!/usr/bin/env python3
"""Parity check for the pipeline migration (pipeline/DESIGN.md section 7).

Runs the full page build (atlas-v3/build.py, which also runs names_guard and assembles index.html), then
atlas-v3/checks/recompute.py, then compares atlas-v3/data.json with the golden copy as canonical JSON and reports the
first differing keys. It also says which build inputs differ from the golden snapshot (information, not a failure:
step 4 changes items.jsonl on purpose).

  .venv/bin/python pipeline/parity.py              # build, recompute, compare
  .venv/bin/python pipeline/parity.py --check      # `make check`: build, recompute, label hashes and guards; no golden
                                                   # comparison, so anyone's rebuild can pass it
  .venv/bin/python pipeline/parity.py --no-build   # compare the data.json on disk only
  .venv/bin/python pipeline/parity.py --twice      # build twice and say whether the two data.json are identical
  .venv/bin/python pipeline/parity.py --snapshot   # (re)write GOLDEN/hashes.json (and pipeline/golden-hashes.json) from the files on disk
  .venv/bin/python pipeline/parity.py --accept corpus/currents.json atlas-v3/data.json
                                                   # a deliberate golden update: copy only these files into GOLDEN and
                                                   # record their new sha256 (say why in the commit message)
  .venv/bin/python pipeline/parity.py --refit      # refit the map and the currents twice in a scratch folder and report how
                                                   # far two runs agree (writes pipeline/determinism-refit.json; minutes)

Besides data.json it checks that the committed labels match their MANIFEST hashes (scripts/corpus/labels_check.py) and
that the compass worker's fixed.json is what compass.json and the names give (jev-compass/precompute.py fixed --check).
Without the golden folder (it holds fetched text and is not public), data.json is compared by sha256 with the committed
pipeline/golden-hashes.json instead; a rebuild from freshly fetched sources will differ, since the sources move.

Run it inside the memory cap (README: Install), as `make check` and `make parity` do. `make check` (--check) is what
every build ends with and anyone can pass; `make parity` adds the golden comparison, a regression check for the
maintainer's own data.

Determinism (measured 5 Dec 2026): see GOLDEN/determinism.json. Floats are compared with a relative tolerance of
FLOAT_TOL (0 means exact); everything else must be equal.
Exit 0 on parity, 1 on any difference or failed step.
"""
import hashlib, json, math, pathlib, shutil, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
V3 = ROOT / "atlas-v3"
PY = ROOT / ".venv" / "bin" / "python"
GOLDEN = ROOT / "attic" / "golden-2026-12-05"
HASHES = ROOT / "pipeline" / "golden-hashes.json"   # committed copy of GOLDEN/hashes.json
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
sys.path.insert(0, str(ROOT / "scripts" / "corpus"))
import paths  # noqa: E402  the area (golden copies exist for ai-discourse only)
LABELS = pathlib.Path(paths.LABELS)
# where each golden input lives now (step 2 moved the work files the build reads into the committed labels folder)
NOW = {rel: (f"{paths.rel(paths.LABELS)}/{rel.rsplit('/', 1)[1]}" if rel.startswith("corpus/work/") else rel) for rel in INPUTS}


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
    shutil.copy2(GOLDEN / "hashes.json", HASHES)
    print(f"snapshot: {len(rec['files'])} files in {GOLDEN.relative_to(ROOT)}/hashes.json")


def accept(rels):
    """Take these files on disk as the new golden copy (a deliberate change); every other golden file stays."""
    rec = json.loads((GOLDEN / "hashes.json").read_text())
    for rel in rels:
        if rel not in rec["files"]:
            sys.exit(f"{rel} is not a golden file: one of {sorted(rec['files'])}")
        src = ROOT / NOW.get(rel, rel)
        old = rec["files"][rel]["sha256"]
        size = src.stat().st_size
        if size <= COPY_MAX:
            (GOLDEN / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, GOLDEN / rel)
        rec["files"][rel] = {"sha256": sha(src), "bytes": size, "copied": size <= COPY_MAX}
        print(f"accepted {rel}: {old[:12]} -> {rec['files'][rel]['sha256'][:12]}")
    (GOLDEN / "hashes.json").write_text(json.dumps(rec, indent=1) + "\n")
    shutil.copy2(GOLDEN / "hashes.json", HASHES)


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


def golden_hashes():
    return json.loads(((GOLDEN / "hashes.json") if (GOLDEN / "hashes.json").exists() else HASHES).read_text())["files"]


# inputs that differ from the golden snapshot on purpose, and why (data.json is still compared in full)
WHY = {"corpus/items.jsonl": "migration step 4 added a stable `key` to every item; the page does not read it"}


def inputs_report():
    rec = golden_hashes()
    changed = [NOW[rel] for rel in INPUTS if not (ROOT / NOW[rel]).exists() or sha(ROOT / NOW[rel]) != rec[rel]["sha256"]]
    known = [f"{c} ({WHY[c]})" for c in changed if c in WHY]
    other = [c for c in changed if c not in WHY]
    if known:
        print("inputs: differ from golden on purpose: " + "; ".join(known))
    print("inputs: " + ("every other input equals golden" if not other else "differ from golden (expected only when a step "
                                                                                "changes them on purpose): " + ", ".join(other)))
    # the corpus/work copies of the labels stay for older readers; say when they drift from the committed ones
    drift = [f.name for f in sorted(LABELS.glob("*")) if f.name != "MANIFEST.json" and (ROOT / "corpus" / "work" / f.name).exists()
             and sha(f) != sha(ROOT / "corpus" / "work" / f.name)]
    if drift:
        print("labels: these differ from their old corpus/work copies (older readers see the old ones): " + ", ".join(drift))


def side_checks():
    """The labels against their MANIFEST hashes, and the worker's fixed.json against what it is made from."""
    ok = run([str(PY), str(ROOT / "scripts" / "corpus" / "labels_check.py"), "check"], "labels", head=False)
    return run([str(PY), str(ROOT / "jev-compass" / "precompute.py"), "fixed", "--check"], "fixed.json", head=False) and ok


def refit():
    """Run build_map.py and build_currents.py twice each in a scratch root (inputs linked read-only, outputs there) and
    say how far the runs agree with each other and with the committed fit. Writes pipeline/determinism-refit.json."""
    import os, platform, tempfile
    import numpy as np
    from sklearn.metrics import adjusted_rand_score as ari
    threads = os.environ.get("NUMBA_NUM_THREADS", "4")
    space = json.loads((ROOT / "corpus" / "map.json").read_text())["meta"]["space"]
    W = ROOT / "corpus" / "work"
    res = {"made": f"pipeline/parity.py --refit, {time.strftime('%Y-%m-%d')}", "machine": platform.machine(),
           "python": platform.python_version(), "numba_threads": threads, "space": space, "runs": {}}
    with tempfile.TemporaryDirectory(prefix="refit-") as tmp:
        T = pathlib.Path(tmp)
        (T / "corpus" / "work").mkdir(parents=True)
        (T / "scripts").symlink_to(ROOT / "scripts")
        (T / "areas").symlink_to(ROOT / "areas")   # the area config and lexicon
        if (ROOT / "data").exists():   # build_currents.py reads round 1's currents for its optional overlay
            (T / "data").symlink_to(ROOT / "data")
        for f in ("items.jsonl", "phrases.json", "item_phrases.json"):
            (T / "corpus" / f).symlink_to(ROOT / "corpus" / f)
        for f in (space, space[:-4] + ".ids.json", space[:-4] + ".json"):
            (T / "corpus" / "work" / f).symlink_to(W / f)
        env = dict(os.environ, NUMBA_NUM_THREADS=threads)
        maps, curs = [], []
        for k in (1, 2):
            t = time.time()
            r = subprocess.run([str(PY), "-I", str(T / "scripts" / "corpus" / "build_map.py"), "--space", space], cwd=T, env=env, capture_output=True, text=True)
            if r.returncode:
                print(r.stdout[-500:], r.stderr[-1500:]); return 1
            maps.append((T / "corpus" / "map.json").read_bytes())
            r = subprocess.run([str(PY), "-I", str(T / "scripts" / "corpus" / "build_currents.py")], cwd=T, env=env, capture_output=True, text=True)
            if r.returncode:
                print(r.stdout[-500:], r.stderr[-1500:]); return 1
            curs.append((T / "corpus" / "currents.json").read_bytes())
            res["runs"][f"run{k}_seconds"] = round(time.time() - t)
            print(f"refit run {k}: {time.time() - t:.0f} s", flush=True)

    def map_compare(a, b):
        A, B = json.loads(a), json.loads(b)
        ia = {o["id"]: o for o in A["items"]}; ib = {o["id"]: o for o in B["items"]}
        ids = sorted(set(ia) & set(ib))
        xa = np.array([[ia[i]["x"], ia[i]["y"]] for i in ids]); xb = np.array([[ib[i]["x"], ib[i]["y"]] for i in ids])
        moved = float(np.mean(np.hypot(*(xa - xb).T) > 0.01))
        return {"bytes_identical": a == b, "ari_region": round(ari([ia[i]["region"] for i in ids], [ib[i]["region"] for i in ids]), 4),
                "ari_cluster": round(ari([ia[i]["cluster"] for i in ids], [ib[i]["cluster"] for i in ids]), 4),
                "share_moved_over_1pct_of_width": round(moved, 4)}

    def cur_compare(a, b):
        A, B = json.loads(a)["communities"], json.loads(b)["communities"]
        same = sorted(map(sorted, (c["phrases"] for c in A))) == sorted(map(sorted, (c["phrases"] for c in B)))
        return {"bytes_identical": a == b, "same_communities": same, "n": [len(A), len(B)]}

    res["map_run1_vs_run2"] = map_compare(*maps)
    res["currents_run1_vs_run2"] = cur_compare(*curs)
    before = W / "map.before-stranded.json"   # the committed fit as build_map.py wrote it
    if before.exists():
        res["map_run1_vs_committed_fit"] = map_compare(maps[0], before.read_bytes())
    res["currents_run1_vs_committed"] = cur_compare(curs[0], (ROOT / "corpus" / "currents.json").read_bytes())
    res["note"] = "measured on one machine; nothing is claimed for other architectures or thread counts until measured there"
    (ROOT / "pipeline" / "determinism-refit.json").write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res, indent=1))
    if not res["currents_run1_vs_run2"]["bytes_identical"]:   # build_currents.py has fixed tie-breaks: two runs must agree
        print("REFIT FAILS: two currents builds on the same inputs gave different bytes")
        return 1
    return 0


def main():
    a = set(sys.argv[1:])
    if "--snapshot" in a:
        snapshot(); return 0
    if "--refit" in a:
        return refit()
    if "--accept" in a:
        accept(sys.argv[sys.argv.index("--accept") + 1:]); return 0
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
    ok = side_checks() and ok
    if "--check" in a:   # the checks every build must pass; the golden comparison is the maintainer's (`make parity`)
        print("CHECK " + ("PASSES" if ok else "FAILS"))
        return 0 if ok else 1
    inputs_report()
    if golden_data.exists():
        ok = compare(golden_data, DATA) and ok
    else:   # no golden copy here (it is not public): compare by the committed hash
        same = sha(DATA) == golden_hashes()["atlas-v3/data.json"]["sha256"]
        print("data.json: " + ("sha256 equals the committed golden hash" if same else "sha256 differs from the committed golden hash"))
        ok = same and ok
    print("PARITY " + ("PASSES" if ok else "FAILS"))
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FileNotFoundError as e:   # a fresh clone has no built data: say so in one line, not a traceback
        sys.exit(f"parity cannot run: {e.filename} is missing. A full rebuild makes it "
                 "(README: What works from a clone, and what needs a rebuild).")
