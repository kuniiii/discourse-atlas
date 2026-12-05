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
                 "(README: Run says what each target needs; `make page` works from the committed corpus files alone)")
