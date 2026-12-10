"""Reading what the fetch stage keeps (scripts/corpus/parse_area.py), on small made-up answers."""
import parse_area as pa


def test_hn_titles_and_rows():
    assert pa.hn_title("A paper on things [pdf]") == "A paper on things"
    assert pa.hn_title("The <dialog> element &amp; you") == "The <dialog> element & you"   # a tag in a title is its subject
    rows = pa.hn_rows({"hits": [{"objectID": 7, "title": "One", "created_at": "2025-02-03T04:05:06Z", "points": 200, "url": "https://example.org"},
                                {"objectID": 8, "title": None, "created_at": "2025-02-03T04:05:06Z"}]})
    assert rows == [{"id": "7", "title": "One", "date": "2025-02-03", "url": "https://news.ycombinator.com/item?id=7",
                     "ext_url": "https://example.org", "signal": 200, "text": ""}]
    assert len(pa.hn_rows({"stories": [{"objectID": 7, "title": "One", "created_at": "2025-02-03T04:05:06Z"}]})) == 1


def test_papers_a_list_links_to_once_each():
    page = ('<a href="/about">About</a> <li><a title="paper title" href="/p/2026/a1.html">Deep &amp; Wide</a></li>\n'
            '<a href="/p/2026/b2.html">Deep & wide</a> <a class="x" href="/p/2026/c3.html"><b>D$^2$GS: Depth</b></a> <a href="/p/2025/d4.html">Old</a>')
    assert pa.paper_links(page, r"^/p/2026/(\w+)\.html$") == [
        {"id": "a1", "href": "/p/2026/a1.html", "title": "Deep & Wide"}, {"id": "c3", "href": "/p/2026/c3.html", "title": "D²GS: Depth"}]


def test_abstract_on_a_paper_page():
    page = ('<style>.abstract-text { }</style><section class="s"><h2>Abstract</h2><p class="paper-abstract"><p>We show <i>this</i>.</p>\n<p>And that.</p></p></section>'
            '<div class="abstract-text collapsed"><div class="abstract-text-inner"><p>A &amp; b.</p></div></div><button>Show more</button>')
    assert pa.page_abstract(page, "paper-abstract") == "We show this . And that."
    assert pa.page_abstract(page, "abstract-text-inner") == "A & b."
    assert pa.page_abstract(page, "abstract") == ""


def test_a_draw_is_always_the_same_and_moves_by_one():
    ids = [f"p{n}" for n in range(200)]
    a = pa.draw(ids, 50, "icml")
    assert len(a) == 50 and a == pa.draw(ids[::-1], 50, "icml") and a != pa.draw(ids, 50, "iclr")
    assert len(set(a) - set(pa.draw(ids + ["new"], 50, "icml"))) <= 1
    assert pa.draw(ids[:3], 50, "icml") == ids[:3]


def test_pmlr_volume():
    import io, tarfile
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:gz") as t:
        for name, body in [("r/_posts/2026-09-29-abc26a.md", "---\ntitle: 'Deep: wide'\nabstract: We show\n  this --- and that.\nid: abc26a\nissued:\n  date-parts: [2026]\n---\n"),
                           ("r/_posts/2026-09-29-abd26a.md", "---\ntitle: 'Deep: Wide'\nid: abd26a\n---\n"), ("r/README.md", "no paper")]:
            i = tarfile.TarInfo(name)
            i.size = len(body)
            t.addfile(i, io.BytesIO(body.encode()))
    assert pa.pmlr_rows(b.getvalue(), "v306") == [
        {"id": "abc26a", "title": "Deep: wide", "text": "We show this --- and that.", "url": "https://proceedings.mlr.press/v306/abc26a.html"}]


def test_latex_in_a_title():
    for a, b in [("D$^2$GS: Dense Depth", "D²GS: Dense Depth"), ("$\\texttt{G1}$: Teaching LLMs", "G1: Teaching LLMs"),
                 ("On the $O(\\frac{\\sqrt{d}}{K^{1/4}})$ Rate by $\\ell_1$ Norm", "On the O(√d/K^(1/4)) Rate by ℓ₁ Norm"),
                 ("Schr\\\"{o}dinger Bridge", "Schrödinger Bridge"), ("via $\\mu$P", "via μP"), ("$\\mathcal O(n \\log n)$ Attention", "O(n log n) Attention"),
                 ("Layers:\\\\ Exact", "Layers: Exact")]:
        assert pa.unlatex(a) == b, (a, pa.unlatex(a))
    assert pa.unlatex("Nothing to do") == "Nothing to do"


def test_crossref_dates_and_abstracts():
    r = {"DOI": "10.1/ABC", "title": ["Streets <i>and</i> lanes"], "ISSN": ["1"], "is-referenced-by-count": 3,
         "abstract": "<jats:title>Abstract</jats:title><jats:p>Abstract: A city &amp; its lanes.</jats:p>",
         "published-print": {"date-parts": [[2026, 4]]}, "published-online": {"date-parts": [[2025, 11, 2]]}}
    got = pa.crossref_rows({"message": {"items": [r]}})[0]
    assert (got["id"], got["title"], got["date"], got["text"]) == ("10.1/abc", "Streets and lanes", "2025-11-02", "A city & its lanes.")
    assert pa.crossref_date({"issued": {"date-parts": [[2025]]}, "created": {"date-time": "2025-03-04T00:00:00Z"}}) == "2025-03-04"


def test_journal_titles():
    assert pa.tidy_title("VOID URBANISM : Unbuilt New Cities and AI") == "Void Urbanism: Unbuilt New Cities and AI"
    assert pa.tidy_title("THE \u2018 OTHERS \u2019 OF TENT CITIES : A Study") == "The \u2018Others\u2019 of Tent Cities: A Study"
    assert pa.tidy_title("The cloud is not weightless: data-centre costs in the US") == "The cloud is not weightless: data-centre costs in the US"


RSS = b"""<?xml version="1.0"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<title>Blog</title><item><title>Buses &#8217;n bikes</title><link>https://b.example/1</link><guid>g1</guid>
<pubDate>Mon, 03 Mar 2025 08:00:00 +0000</pubDate><description>&lt;p&gt;Short.&lt;/p&gt; The post Buses appeared first on Blog.</description></item>
</channel></rss>"""
ATOM = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Trams</title><id>tag:x,1</id>
<link rel="self" href="https://b.example/self"/><link rel="alternate" href="https://b.example/2"/>
<published>2025-05-06T00:00:00Z</published><content type="html">&lt;b&gt;Trams&lt;/b&gt; run.</content></entry></feed>"""


def test_feeds():
    assert pa.feed_rows(RSS) == [{"id": "g1", "title": "Buses ’n bikes", "url": "https://b.example/1", "date": "2025-03-03", "text": "Short."}]
    assert pa.feed_rows(ATOM) == [{"id": "tag:x,1", "title": "Trams", "url": "https://b.example/2", "date": "2025-05-06", "text": "Trams run."}]
    assert pa.feed_date("not a date") is None
