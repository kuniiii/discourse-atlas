import os, re, sys, json, statistics
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "net"))
import polite
D = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(D, "cache", "ytrss"); os.makedirs(C, exist_ok=True)
AG = "canon-atlas/0.4 (podcast research)"
NS = {"a": "http://www.w3.org/2005/Atom", "media": "http://search.yahoo.com/mrss/", "yt": "http://www.youtube.com/xml/schemas/2015"}
out = json.load(open(os.path.join(D, "ytrss.json"))) if os.path.exists(os.path.join(D, "ytrss.json")) else {}
for arg in sys.argv[1:]:
    key, cid = arg.split("=")
    f = os.path.join(C, cid + ".xml")
    if not os.path.exists(f):
        try:
            open(f, "wb").write(polite.get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}", agent=AG, timeout=60))
        except Exception as e:
            print(key, "FAILED", repr(e)[:150]); continue
    r = ET.parse(f).getroot()
    rows = []
    for e in r.findall("a:entry", NS):
        link = e.find("a:link", NS).get("href")
        st = e.find("media:group/media:community/media:statistics", NS)
        rows.append({"title": e.findtext("a:title", namespaces=NS), "date": e.findtext("a:published", namespaces=NS)[:10],
                     "views": int(st.get("views")) if st is not None else None, "short": "/shorts/" in link})
    long = [x for x in rows if not x["short"] and x["views"] is not None]
    out[key] = {"channel_id": cid, "channel": r.findtext("a:title", namespaces=NS), "n": len(long),
                "median_views": int(statistics.median([x["views"] for x in long])) if long else None,
                "first": min((x["date"] for x in long), default=None), "last": max((x["date"] for x in long), default=None),
                "url": f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}"}
    print(key, out[key]["channel"], out[key]["n"], out[key]["median_views"], out[key]["first"], flush=True)
json.dump(out, open(os.path.join(D, "ytrss.json"), "w"), indent=1, ensure_ascii=False)
