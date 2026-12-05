"""Fetch spoken sources (podcast episodes, conference talks) from YouTube with yt-dlp: free, no key.

  .venv/bin/python -I scripts/corpus/fetch_spoken.py list NAME URL --allow-terms-risk
        flat list of a channel tab or playlist -> corpus/raw/spoken/NAME/list.json
  .venv/bin/python -I scripts/corpus/fetch_spoken.py detail NAME [SINCE] --allow-terms-risk
        per video: title, date, duration, views, description, chapters (cached per id in corpus/raw/spoken/NAME/v/ID.json),
        dated SINCE or later
One video at a time with a pause; reruns only fetch what is missing.
It refuses to run without --allow-terms-risk: YouTube's terms forbid automated access outside the Data API, and yt-dlp
cannot go through scripts/net/polite.py. The corpus is built from the cached files in corpus/raw/spoken; a refresh
should use the YouTube Data API through polite instead. Each file records the yt-dlp version and when it was fetched.
"""
import json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = os.path.join(ROOT, "corpus", "raw", "spoken")
KEEP = ("id", "title", "upload_date", "duration", "view_count", "like_count", "comment_count", "description", "chapters",
        "channel", "channel_id", "uploader", "webpage_url", "tags", "categories", "playlist_title")


def yt_dlp_version():
    return subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True).stdout.strip() or None


def stamp():
    return {"fetched_with": f"yt-dlp {YTDLP}", "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def run(args, timeout=180):
    # yt-dlp scrapes YouTube pages and cannot go through polite; main() refuses unless --allow-terms-risk is given
    r = subprocess.run(["yt-dlp", "--no-warnings", "--ignore-errors", *args], capture_output=True, text=True, timeout=timeout)
    return r.stdout


def list_(name, url):
    os.makedirs(os.path.join(BASE, name), exist_ok=True)
    d = json.loads(run(["--flat-playlist", "-J", url], timeout=600) or "{}")
    entries = [{"id": e.get("id"), "title": e.get("title"), "duration": e.get("duration"), "view_count": e.get("view_count"),
                "url": e.get("url")} for e in d.get("entries") or [] if e and e.get("id")]
    json.dump({"source_url": url, "title": d.get("title"), **stamp(), "entries": entries}, open(os.path.join(BASE, name, "list.json"), "w"), ensure_ascii=False)
    print(name, len(entries), "entries")


def detail(name, since="20250101"):
    d = json.load(open(os.path.join(BASE, name, "list.json")))
    if "--reverse" in sys.argv:  # a second worker can walk the list from the other end
        d["entries"] = d["entries"][::-1]
    if "--start" in sys.argv:  # a third worker can start mid-list
        d["entries"] = d["entries"][int(sys.argv[sys.argv.index("--start") + 1]):]
    if "--min" in sys.argv:  # only videos at least this many seconds long (drops trailers, aftermovies, shorts)
        m = int(sys.argv[sys.argv.index("--min") + 1])
        d["entries"] = [e for e in d["entries"] if (e.get("duration") or 0) >= m]
    vdir = os.path.join(BASE, name, "v"); os.makedirs(vdir, exist_ok=True)
    n_new = n_old = 0
    for e in d["entries"]:
        path = os.path.join(vdir, f"{e['id']}.json")
        if os.path.exists(path):
            v = json.load(open(path))
        else:
            out = run(["-J", "--skip-download", f"https://www.youtube.com/watch?v={e['id']}"])
            if not out.strip():
                continue
            full = json.loads(out)
            v = {**{k: full.get(k) for k in KEEP}, **stamp()}
            json.dump(v, open(path, "w"), ensure_ascii=False)
            n_new += 1
            time.sleep(1.5)
        if (v.get("upload_date") or "0") < since:
            n_old += 1
            if n_old >= 8 and name not in ("aie-talks", "config", "hatch") and "--reverse" not in sys.argv:  # lists are newest first: stop after a run of older videos
                break
        else:
            n_old = 0
    print(name, "fetched", n_new, "new")


YTDLP = None

if __name__ == "__main__":
    if "--allow-terms-risk" not in sys.argv:
        sys.exit("fetch_spoken.py scrapes YouTube with yt-dlp, which YouTube's terms forbid outside the Data API. The corpus "
                 "rebuilds from the cached corpus/raw/spoken files without it. Pass --allow-terms-risk only if you accept that.")
    YTDLP = yt_dlp_version()
    pos = [a for a in sys.argv[2:] if not a.startswith("--") and not (sys.argv[sys.argv.index(a) - 1] in ("--min", "--start"))]
    {"list": lambda: list_(pos[0], pos[1]), "detail": lambda: detail(pos[0], *(pos[1:2] or []))}[sys.argv[1]]()
