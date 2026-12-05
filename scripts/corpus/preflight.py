"""Every stage checks its inputs before it starts, and names each missing one with the make target (or step) that
makes it, so a fresh clone gets one clear message instead of a traceback halfway through a stage.

    from preflight import need
    need("build_map.py", [("corpus/items.jsonl", "make corpus"), ("corpus/work/space-*.npy", "make space")])

Paths are relative to the repository root; a path with * or ? passes when the pattern matches at least one file.
"""
import glob, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def missing(inputs, root=ROOT):
    """The (path, how) pairs whose path is not on disk."""
    out = []
    for path, how in inputs:
        full = os.path.join(root, path)
        ok = glob.glob(full) if any(c in path for c in "*?[") else os.path.exists(full)
        if not ok:
            out.append((path, how))
    return out


def need(stage, inputs, root=ROOT):
    gone = missing(inputs, root)
    if gone:
        w = max(len(p) for p, _ in gone)
        lines = "\n".join(f"  {p.ljust(w)}  <- {how}" for p, how in gone)
        sys.exit(f"{stage} cannot start: {len(gone)} input{'s' if len(gone) > 1 else ''} missing\n{lines}\n"
                 "(README, \"What works from a clone, and what needs a rebuild\", says what each target needs. The "
                 "repository carries no fetched text, so the AI area's corpus stages need `make fetch`, `make enrich` "
                 "and `make build` first. The map page builds without them: cd atlas-v4 && python3 build.py)")
