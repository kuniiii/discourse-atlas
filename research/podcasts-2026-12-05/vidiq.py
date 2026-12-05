import os, re, sys, json, html
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "net"))
import polite
D = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(D, "cache", "vidiq"); os.makedirs(C, exist_ok=True)
AG = "canon-atlas/0.4 (podcast research)"
res = json.load(open(os.path.join(D, "vidiq.json"))) if os.path.exists(os.path.join(D, "vidiq.json")) else {}
for arg in sys.argv[1:]:
    key, handle = arg.split("=")
    f = os.path.join(C, handle + ".html")
    if not os.path.exists(f):
        try:
            open(f, "wb").write(polite.get(f"https://vidiq.com/youtube-stats/channel/@{handle}/", agent=AG, timeout=60))
        except Exception as e:
            print(key, handle, "FAILED", repr(e)[:120]); continue
    h = open(f, encoding="utf-8", errors="replace").read()
    m = re.search(r"As of (\d{4}-\d\d-\d\d), (.{1,80}?) has ([0-9,]+) subscribers, ([0-9,]+) total views, and ([0-9,]+) videos", h)
    cid = re.findall(r"UC[A-Za-z0-9_-]{22}", h)
    if not m:
        print(key, handle, "no stats"); continue
    cid = max(set(cid), key=cid.count) if cid else None
    res[key] = {"handle": handle, "as_of": m.group(1), "name": html.unescape(m.group(2)), "subs": int(m.group(3).replace(",", "")),
                "views": int(m.group(4).replace(",", "")), "videos": int(m.group(5).replace(",", "")), "channel_id": cid,
                "url": f"https://vidiq.com/youtube-stats/channel/@{handle}/"}
    print(key, handle, res[key]["name"], res[key]["subs"], res[key]["videos"], cid, flush=True)
json.dump(res, open(os.path.join(D, "vidiq.json"), "w"), indent=1, ensure_ascii=False)
