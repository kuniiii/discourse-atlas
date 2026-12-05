"""The data date (data-embarrassments, 5 Dec 2026). Read only.

What date can the page honestly print? For each source: when it was fetched (the raw files' own fetched_at, where
they record one), and the newest work in the page data. For Hacker News also: stories per day over the last two weeks
of the window, since a story enters at 150 points and the last days had little time to get there.

Run: .venv/bin/python scripts/launch/data_date.py [--root DIR]
--root is the checkout whose data is read (default: this one). The untracked corpus files are not in git: from a
fresh worktree, pass the checkout that has them.
Writes launch-checks/data-embarrassments/data-date.json.
"""
import argparse
import collections
import json
import os
import pathlib
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import OUT, load_atlas, load_items  # noqa: E402


def fetched_at(path):
    """The fetched_at a raw JSON file records at its top, if any (read only the first 4 kB)."""
    try:
        head = open(path, encoding="utf-8").read(4096)
    except (OSError, UnicodeDecodeError):
        return None
    i = head.find('"fetched_at"')
    if i < 0:
        return None
    j = head.find('"', head.find(":", i) + 1)
    return head[j + 1:head.find('"', j + 1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(pathlib.Path(__file__).resolve().parent.parent.parent))
    root = pathlib.Path(ap.parse_args().root)
    d = load_atlas(root)
    it = d["items"]
    items = load_items(root)
    raw = root / "corpus" / "raw"
    fetched = {}
    for p in sorted(raw.rglob("*.json")):
        if "attic" in p.parts:
            continue
        f = fetched_at(p)
        if f:
            fetched.setdefault(str(p.relative_to(raw).parts[0]), []).append(f)
    fetched = {k: {"first": min(v), "last": max(v), "files": len(v)} for k, v in fetched.items()}
    newest = collections.defaultdict(str)
    for k in range(len(it["id"])):
        s = d["sources"][it["s"][k]]
        newest[s] = max(newest[s], it["d"][k] or "")
    hn_days = collections.Counter(o["date"] for o in items.values() if o["lens"] == "news" and (o.get("date") or "").startswith("2026-11"))
    days = sorted(hn_days)
    mid = [hn_days[x] for x in days if "2026-11-01" <= x <= "2026-11-23"]
    last = {x: hn_days[x] for x in days if x >= "2026-11-24"}
    out = {"fetched": fetched, "newest_work_by_source": dict(sorted(newest.items())),
           "months": [d["meta"]["months"][0], d["meta"]["months"][-1]],
           "hn_november_per_day_median_1_to_23": statistics.median(mid) if mid else None,
           "hn_november_last_week": last,
           "proposed_line": None}
    hn = fetched.get("hn", {})
    out["proposed_line"] = (f"Works from {out['months'][0]} to {out['months'][1]}. "
                            f"Hacker News points as of {hn.get('last', '?')[:10]}; other sources fetched {min(v['first'] for v in fetched.values())[:10]} "
                            f"to {max(v['last'] for v in fetched.values())[:10]}.")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "data-date.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "newest_work_by_source"}, indent=1)[:2500])
    print({k: v for k, v in out["newest_work_by_source"].items()})


if __name__ == "__main__":
    main()
