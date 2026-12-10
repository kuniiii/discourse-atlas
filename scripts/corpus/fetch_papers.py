"""The text of the arXiv papers on the maps, newest first, from arXiv's own bulk copy: the public arxiv-dataset bucket
(https://info.arxiv.org/help/bulk_data.html, "Kaggle - Full Text"), one PDF each, 2 seconds apart or slower.

  .venv/bin/python -I scripts/corpus/fetch_papers.py [--limit N] ITEMS.jsonl [ITEMS.jsonl ...]

Keeps the plain text (pdftotext, poppler) as runs/text/papers/<id>.txt.gz and not the PDF: 6,600 PDFs are about 25 GB. A paper on disk, or one the
bucket lacks (papers/missing.txt), is not asked for again, so a cut run goes on from where it stopped. Version 1 of each
paper is taken: the bucket always has it, and one request a paper is enough. The text stays on this machine; every
passage quoted from it carries the paper's arXiv link, as arXiv asks of tools built on full text.
"""
import gzip, json, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "scripts", "net"), os.path.join(ROOT, "scripts", "corpus")]
import passages, paths, polite  # noqa: E401,E402

BUCKET = "https://storage.googleapis.com/arxiv-dataset/arxiv/arxiv/pdf/%s/%sv1.pdf"
OUT = os.path.join(passages.STORE, "papers")


def main(args):
    limit = None
    if "--limit" in args:
        k = args.index("--limit")
        limit = int(args[k + 1])
        del args[k:k + 2]
    os.makedirs(OUT, exist_ok=True)
    gone = os.path.join(OUT, "missing.txt")
    skip = set(open(gone).read().split()) if os.path.exists(gone) else set()
    ids = {}
    for f in args:
        for r in (json.loads(l) for l in open(f, encoding="utf-8")):
            a = passages.arxiv_id(r) if r["lens"] in ("research", "papers") else None
            if a:
                ids[a] = max(ids.get(a, ""), r["date"])
    todo = [a for a in sorted(ids, key=lambda a: (ids[a], a), reverse=True)
            if a not in skip and not os.path.exists(os.path.join(OUT, a + ".txt.gz"))][:limit]
    print(f"{len(ids)} arXiv papers, {len(todo)} to fetch", flush=True)
    agent, n = paths.user_agent("fetch_papers"), 0
    for k, a in enumerate(todo, 1):
        try:
            body = polite.get(BUCKET % (a[:4], a), agent=agent)
        except polite.Blocked as e:
            sys.exit(f"stopped: {str(e)[:200]}")
        except polite.Refused as e:
            with open(gone, "a") as f:
                f.write(a + "\n")
            print("  missing", a, str(e)[:60], flush=True)
            continue
        with tempfile.NamedTemporaryFile(suffix=".pdf") as t:
            t.write(body)
            t.flush()
            try:
                text = subprocess.run(["pdftotext", "-enc", "UTF-8", t.name, "-"], capture_output=True, timeout=120).stdout
            except subprocess.TimeoutExpired:
                text = b""
        p = os.path.join(OUT, a + ".txt.gz")
        with gzip.open(p + ".part", "wb") as f:
            f.write(text)
        os.replace(p + ".part", p)
        n += 1
        if k % 50 == 0:
            print(f"  {k} of {len(todo)}", flush=True)
    print(f"done: {n} fetched")


if __name__ == "__main__":
    main(sys.argv[1:])
