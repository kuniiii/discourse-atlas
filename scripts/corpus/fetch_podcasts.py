"""Fetch the chosen podcast feeds (public RSS, free) into corpus/raw/spoken/<show>/feed.xml and parse every episode
from 1 Jan 2025 into episodes.json: title, date, link, duration, show notes (HTML), transcript link if the feed has one.
Every request goes through polite (scripts/net/polite.py): it keeps each host's gap, retries 429/503 and stops for good on 403.

  .venv/bin/python -I scripts/corpus/fetch_podcasts.py                       every show in area.yaml
  .venv/bin/python -I scripts/corpus/fetch_podcasts.py --only a16z,syntax    only these shows (the others' files stay)
  .venv/bin/python -I scripts/corpus/fetch_podcasts.py --only a16z --from-disk
                                       parse the feed.xml already on disk (no request): keep what was fetched"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import window  # noqa: E402  the corpus window (area.yaml)
from parse_podcasts import episodes  # noqa: E402  (no network: tested on fixtures)
AGENT = paths.user_agent("fetch_podcasts")   # area.yaml fetch.user_agent; refuses to run without one
S = paths.config()["spoken"]   # area.yaml


def apple_links(show, apple_id, d, eps):
    """Some feeds (megaphone's) give an episode no <link>. Its Apple Podcasts page is the public page for it: one call
    to Apple's lookup API lists the show's latest 200 episodes with their feed guid and page URL (kept as
    apple-episodes.json; read from disk when it is there). The link is filled by guid, else by title and date."""
    f = os.path.join(d, "apple-episodes.json")
    if not os.path.exists(f):
        open(f, "wb").write(polite.get(f"https://itunes.apple.com/lookup?id={apple_id}&entity=podcastEpisode&limit=200",
                                       agent=AGENT, timeout=60))
    A = [r for r in json.load(open(f))["results"] if r.get("wrapperType") == "podcastEpisode"]
    by_guid = {(r.get("episodeGuid") or "").strip(): r["trackViewUrl"] for r in A}
    by_title = {((r.get("trackName") or "").strip().lower(), (r.get("releaseDate") or "")[:10]): r["trackViewUrl"] for r in A}
    n = 0
    for e in eps:
        if not e["link"]:
            u = by_guid.get((e["guid"] or "").strip()) or by_title.get((e["title"].strip().lower(), e["date"]))
            if u:
                e["link"], e["link_from"] = u.split("?uo=")[0].split("&uo=")[0], "Apple Podcasts (the feed gives no link)"
                n += 1
    print(f"{show}: {n} of {sum(1 for e in eps if e.get('link_from') or not e['link'])} links without a feed link taken from Apple Podcasts")


def main():
    only = next((a.split("=", 1)[1] if "=" in a else sys.argv[sys.argv.index(a) + 1] for a in sys.argv[1:] if a.startswith("--only")), None)
    only = set(only.split(",")) if only else None
    if only and only - set(S["podcasts"]):
        sys.exit(f"not shows in area.yaml: {sorted(only - set(S['podcasts']))}")
    for show, c in S["podcasts"].items():
        if only and show not in only:
            continue
        d = os.path.join(ROOT, "corpus", "raw", "spoken", show); os.makedirs(d, exist_ok=True)
        if "--from-disk" in sys.argv:
            raw = open(os.path.join(d, "feed.xml"), "rb").read()
        else:
            try:
                raw = polite.get(c["rss"], agent=AGENT, timeout=60)
            except polite.Blocked as e:  # this feed's host refused us: stop this show, never retry; the other shows go on
                print(f"{show}: stopped, {e}", file=sys.stderr, flush=True)
                continue
            open(os.path.join(d, "feed.xml"), "wb").write(raw)
        eps = episodes(raw, window.START.isoformat())
        if c.get("apple_id") and any(not e["link"] for e in eps):
            apple_links(show, c["apple_id"], d, eps)
        json.dump(eps, open(os.path.join(d, "episodes.json"), "w"), ensure_ascii=False)
        print(show, len(eps), f"episodes since {window.START};", sum(1 for e in eps if e["episode_type"] == "full"), "full")


if __name__ == "__main__":   # runs only as a script: importing it must never refetch the feeds
    main()
