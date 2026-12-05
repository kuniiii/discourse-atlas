"""Fetch the chosen podcast feeds (public RSS, free) into corpus/raw/spoken/<show>/feed.xml and parse every episode
from 1 Jan 2025 into episodes.json: title, date, link, duration, show notes (HTML), transcript link if the feed has one.
Every request goes through polite (scripts/net/polite.py): it keeps each host's gap, retries 429/503 and stops for good on 403."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import window  # noqa: E402  the corpus window (area.yaml)
from parse_podcasts import episodes  # noqa: E402  (no network: tested on fixtures)
AGENT = paths.user_agent("fetch_podcasts")   # area.yaml fetch.user_agent; refuses to run without one
S = json.load(open(os.path.join(ROOT, "scripts", "corpus", "spoken_sources.json")))


def main():
    for show, c in S["podcasts"].items():
        d = os.path.join(ROOT, "corpus", "raw", "spoken", show); os.makedirs(d, exist_ok=True)
        try:
            raw = polite.get(c["rss"], agent=AGENT, timeout=60)
        except polite.Blocked as e:  # this feed's host refused us: stop this show, never retry; the other shows go on
            print(f"{show}: stopped, {e}", file=sys.stderr, flush=True)
            continue
        open(os.path.join(d, "feed.xml"), "wb").write(raw)
        eps = episodes(raw, window.START.isoformat())
        json.dump(eps, open(os.path.join(d, "episodes.json"), "w"), ensure_ascii=False)
        print(show, len(eps), f"episodes since {window.START};", sum(1 for e in eps if e["episode_type"] == "full"), "full")


if __name__ == "__main__":   # runs only as a script: importing it must never refetch the feeds
    main()
