"""The places of an area that rise in the last months, for its page (scripts/launch/build_picks.mjs --rising).

  .venv/bin/python -I atlas-v4/rising.py RUN_DIR AREA_DIR OUT

The test is the MCP server's own (mcp/atlas_mcp/moves.py), so the page and the server say the same: each source is
compared with its own past, only sources that run through both periods at a steady rate are counted, and a rise must be
larger than chance usually makes (z of 2.5). The page asks for 15 new works where the server asks for 8, and counts no
source that comes out by event. The AI discourse area's page has a rule of its own (build_picks.mjs, RISE).

OUT: {now, before: [first month, last month], rule, places: [{place, line, kinds, whole, sources, n, N, b, B, share,
was, ratio, z, ids (the new works counted), months: {from, to, rise}}]}, the surest first. Empty where no source can
carry a trend. `months.rise` is the place's rise over three months at a time, against the same months before.
"""
import json
import os
import pathlib
import sys

import numpy as np
import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "mcp"))
from atlas_mcp import area as A, moves as M  # noqa: E402

RECENT, LEAST = 3, 15


def places(a):
    """Every (Move, line, place) that rises, the surest first."""
    if M.cannot(a, RECENT):
        return []
    by = {l.name: l for l in M.steady(a, RECENT)}
    out = []
    for (level, i), g in a.groups.items():
        if level == "cluster" and not g["name"].lower().startswith("mixed"):
            best = max((t for t in M.moves(a, a.cluster == i, RECENT) if t.line in by and M.rises(t, LEAST)), key=lambda t: t.z, default=None)
            if best:
                out.append((best, by[best.line], i))
    return sorted(out, key=lambda x: (-x[0].z, x[2]))


def month_line(a, line, i):
    """The place's rise over RECENT months at a time, up to each month: its works over those its sources' shares before would give."""
    inside, out = a.cluster == i, []
    for k in range(RECENT - 1, len(a.months)):
        span = a.months[k - RECENT + 1:k + 1]
        now = want = 0.0
        for _, rn, rb in line.parts:
            rows = np.concatenate([rn, rb])
            rows = rows[np.isin(a.month_arr[rows], span)]
            now += inside[rows].sum()
            want += len(rows) * inside[rb].mean()
        out.append(round(float(now / want), 4) if want else 1.0)
    return out


def rising(a):
    now, before = M.windows(a, RECENT)
    lens_sources = {l: {str(r.get("source_label") or r.get("source")) for r in a.items[:a.n_map] if r["lens"] == l} for l in a.lenses}
    rows = []
    for t, line, i in places(a):
        counted = np.concatenate([p[1] for p in line.parts])
        kinds = sorted({a.items[n]["lens"] for n in counted})
        rows.append({"place": int(i), "line": line.name, "sources": len(line.parts), "kinds": kinds, "whole": len(line.parts) >= max(len(lens_sources[l]) for l in kinds),
                     "n": t.n, "N": t.N, "b": t.b, "B": t.B, "share": t.n / t.N, "was": t.was, "ratio": round(t.ratio, 3), "z": round(t.z, 2),
                     "ids": [a.items[n]["id"] for n in counted if a.cluster[n] == i],
                     "months": {"from": a.months[min(RECENT, len(a.months)) - 1], "to": a.months[-1], "rise": month_line(a, line, i)}})
    return {"now": [min(now), max(now)], "before": [min(before), max(before)], "rule": {"RECENT": RECENT, "BEFORE": len(before), "Z": M.SURE, "RATIO": M.UP, "MIN_NOW": LEAST},
            "cannot": M.cannot(a, RECENT), "places": rows}


def main(run, area_dir, out):
    f = pathlib.Path(area_dir) / "area.yaml"
    a = A.Area(os.path.basename(os.path.abspath(area_dir)), run, config=yaml.safe_load(f.read_text()) or {})
    d = rising(a)
    pathlib.Path(out).write_text(json.dumps(d, ensure_ascii=False))
    print(f"rising: {len(d['places'])} places" + (f" ({d['cannot']})" if d["cannot"] else ""))


if __name__ == "__main__":
    main(*sys.argv[1:4])
