import os, sys, json, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "net"))
import polite
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache", "latent-space-archive"); os.makedirs(C, exist_ok=True)
AG = "canon-atlas/0.4 (podcast research)"
posts = []
off = 0
while True:
    f = os.path.join(C, f"off{off:04d}.json")
    if not os.path.exists(f):
        open(f, "wb").write(polite.get(f"https://www.latent.space/api/v1/archive?sort=new&search=&offset={off}&limit=50", agent=AG, timeout=60))
    page = json.load(open(f))
    if not page: break
    posts += page
    if min(p["post_date"][:10] for p in page) < "2025-01-01": break
    off += 50
W = [p for p in posts if "2025-01-01" <= p["post_date"][:10] <= "2026-11-30"]
print("posts in window", len(W))
print(collections.Counter((p.get("type"), bool(p.get("podcast_url") or p.get("podcast_enclosure_url") or p.get("audio_items"))) for p in W))
print(collections.Counter(p.get("section_name") or (p.get("section") or {}).get("name") if isinstance(p.get("section"), dict) else p.get("section_name") for p in W).most_common(10))
print(collections.Counter(p.get("audience") for p in W))
for p in W[:8]: print(p["post_date"][:10], p.get("type"), p.get("section_name"), p["title"][:80])
