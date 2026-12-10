"""Text for an area's Hacker News stories: each story's own text and its first top-level comments, in the order the site
ranks them, from the official API (hacker-news.firebaseio.com). A title alone often does not say what a story is about.

  .venv/bin/python -I scripts/corpus/fetch_hn_comments.py --area hn [--comments 3] [--limit N]

Reads the area's items.jsonl (ids "hn:<story>"), appends one line per story to <out>/raw/hn-text.jsonl ({"id", "self",
"comments"}) and goes on from where a run stopped. Every request goes through scripts/net/polite.py. About 1 + N requests a
story: 20,000 stories with 3 comments are about 80,000 small answers, a little over two hours. The text stays local
(runs/ is not in git): it places the story on the map and is never shown.
"""
import concurrent.futures as cf, json, os, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "scripts", "net"), os.path.join(ROOT, "scripts", "corpus")]
import paths, polite  # noqa: E401,E402
from parse_html import strip_html  # noqa: E402

API = "https://hacker-news.firebaseio.com/v0/item/%s.json"


def arg(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def main():
    n_c, limit = arg("--comments", 3), arg("--limit", 10 ** 9)
    agent = paths.user_agent("fetch_hn_comments")
    out = paths.out("raw", "hn-text.jsonl")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set()
    todo = [i for i in (json.loads(l)["id"] for l in open(paths.out("items.jsonl"))) if i.startswith("hn:") and i not in done][:limit]
    print(f"{len(done)} stories on disk, {len(todo)} to fetch", flush=True)
    lock, stop, n = threading.Lock(), threading.Event(), 0
    get = lambda i: polite.get_json(API % i, agent=agent)
    f = open(out, "a", encoding="utf-8")

    def one(sid):
        nonlocal n
        if stop.is_set():
            return
        try:
            s = get(sid.split(":")[1]) or {}
            cs = []
            for k in (s.get("kids") or [])[:n_c + 2]:
                c = get(k) or {}
                if c.get("text") and not c.get("dead") and not c.get("deleted"):
                    cs.append(" ".join(strip_html(c["text"]).split())[:700])
                if len(cs) == n_c:
                    break
        except polite.Blocked as e:
            stop.set()
            print("stopped:", str(e)[:200], flush=True)
            return
        except Exception as e:                       # noqa: BLE001  one story's answer failed: the next run asks again
            print("  failed", sid, repr(e)[:100], flush=True)
            return
        with lock:
            f.write(json.dumps({"id": sid, "self": " ".join(strip_html(s.get("text") or "").split())[:900], "comments": cs}, ensure_ascii=False) + "\n")
            n += 1
            if n % 200 == 0:
                f.flush()
                print(f"  {n} of {len(todo)}", flush=True)
    with cf.ThreadPoolExecutor(4) as ex:
        list(ex.map(one, todo))
    f.close()
    print(f"{n} stories fetched -> {paths.out_rel('raw', 'hn-text.jsonl')}")


if __name__ == "__main__":
    main()
