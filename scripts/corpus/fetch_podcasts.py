"""Fetch the chosen podcast feeds (public RSS, free) into corpus/raw/spoken/<show>/feed.xml and parse every episode
from 1 Jan 2025 into episodes.json: title, date, link, duration, show notes (HTML), transcript link if the feed has one.
Every request goes through polite (scripts/net/polite.py): it keeps each host's gap, retries 429/503 and stops for good on 403."""
import email.utils, json, os, re, sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
AGENT = "canon-atlas/0.4 (fetch_podcasts)"
S = json.load(open(os.path.join(ROOT, "scripts", "corpus", "spoken_sources.json")))
NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd", "content": "http://purl.org/rss/1.0/modules/content/",
      "podcast": "https://podcastindex.org/namespace/1.0"}


def dur(s):
    if not s:
        return None
    if s.isdigit():
        return int(s)
    p = [int(x) for x in s.split(":") if x.isdigit()]
    return sum(v * 60 ** i for i, v in enumerate(reversed(p))) if p else None


def main():
    for show, c in S["podcasts"].items():
        d = os.path.join(ROOT, "corpus", "raw", "spoken", show); os.makedirs(d, exist_ok=True)
        try:
            raw = polite.get(c["rss"], agent=AGENT, timeout=60)
        except polite.Blocked as e:  # this feed's host refused us: stop this show, never retry; the other shows go on
            print(f"{show}: stopped, {e}", file=sys.stderr, flush=True)
            continue
        open(os.path.join(d, "feed.xml"), "wb").write(raw)
        eps = []
        for it in ET.fromstring(raw).iter("item"):
            pd = it.findtext("pubDate")
            dt = email.utils.parsedate_to_datetime(pd).date().isoformat() if pd else None
            if not dt or dt < "2025-01-01":
                continue
            notes = it.findtext("content:encoded", namespaces=NS) or it.findtext("description") or ""
            tr = it.find("podcast:transcript", NS)
            eps.append({"title": (it.findtext("title") or "").strip(), "date": dt, "link": it.findtext("link"),
                        "guid": it.findtext("guid"), "duration": dur(it.findtext("itunes:duration", namespaces=NS)),
                        "episode_type": it.findtext("itunes:episodeType", namespaces=NS), "notes_html": notes,
                        "transcript_url": tr.get("url") if tr is not None else None})
        json.dump(eps, open(os.path.join(d, "episodes.json"), "w"), ensure_ascii=False)
        print(show, len(eps), "episodes since 2025;", sum(1 for e in eps if e["episode_type"] == "full"), "full")


if __name__ == "__main__":   # runs only as a script: importing it must never refetch the feeds
    main()
