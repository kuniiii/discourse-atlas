import json, os, sys, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "net"))
import polite
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache", "itunes")
os.makedirs(C, exist_ok=True)
AG = "canon-atlas/0.4 (podcast research)"
terms = sys.argv[1:]
for t in terms:
    f = os.path.join(C, "search-" + "".join(ch if ch.isalnum() else "_" for ch in t) + ".json")
    if not os.path.exists(f):
        url = "https://itunes.apple.com/search?" + urllib.parse.urlencode({"term": t, "media": "podcast", "entity": "podcast", "limit": 5, "country": "US"})
        open(f, "wb").write(polite.get(url, agent=AG, timeout=30))
    d = json.load(open(f))
    for r in d.get("results", [])[:3]:
        print(f"{t!r:34s} | {r.get('collectionName')[:50]:50s} | {r.get('artistName','')[:30]:30s} | n={r.get('trackCount')} | {r.get('primaryGenreName')} | id={r.get('collectionId')} | {r.get('feedUrl')}")
