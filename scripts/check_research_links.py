#!/usr/bin/env python3
"""Every link in research/*.md must have been opened: either in research/links-checked.tsv with a 200, or opened
now with curl (logged to research/links-checked-extra.tsv), or be a data link (from data/*.jsonl). Prints failures."""
import json, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
R = ROOT / "research"
ok = {}
for line in (R / "links-checked.tsv").read_text().splitlines()[1:]:
    f = line.split("\t")
    if len(f) > 2:
        ok[f[0]] = f[1]
data_urls = set()
for p in ("talks", "research", "news"):
    for l in open(ROOT / f"data/{p}.jsonl"):
        data_urls.add(json.loads(l)["url"])
files = sys.argv[1:] or ["inspiration.md", "directions.md", "selection.md"]
urls = {}
for fn in files:
    for u in re.findall(r"\]\((https?://[^)\s]+)\)|<(https?://[^>\s]+)>", (R / fn).read_text()):
        u = u[0] or u[1]
        urls.setdefault(u, set()).add(fn)
extra_path = R / "links-checked-extra.tsv"
extra, when = {}, {}
if extra_path.exists():
    for line in extra_path.read_text().splitlines()[1:]:
        f = line.split("\t"); extra[f[0]] = f[1]; when[f[0]] = f[2] if len(f) > 2 else ""
todo = [u for u in urls if u not in data_urls and ok.get(u) != "200" and extra.get(u) != "200"]
import os, sys  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py); no browser disguise
for u in todo:
    when[u] = str(__import__("datetime").date.today())
    try:
        polite.get(u, agent="canon-atlas/0.4 (link check)", timeout=25)
        extra[u] = "200"
    except polite.Blocked as e:
        extra[u] = "blocked"; print(f"  stopped for this host: {e}")
    except Exception as e:  # noqa: BLE001
        extra[u] = (str(e).split(" answered ")[-1].split(" ")[0] if " answered " in str(e) else "000")
extra_path.write_text("url\tstatus\tchecked_at\n" + "".join(f"{u}\t{s}\t{when.get(u, '')}\n" for u, s in sorted(extra.items())))
bad = [(u, extra.get(u, ok.get(u))) for u in urls if u not in data_urls and ok.get(u) != "200" and extra.get(u) != "200"]
print(f"{len(urls)} links in {', '.join(files)}: {len(urls)-len(bad)} opened with 200, {len(bad)} not")
for u, s in bad:
    print(f"  {s}\t{u}\t{sorted(urls[u])}")
