"""Parsing for fetch_hn_text.py, with no network: a fetched page's bytes into text (charset, meta description, title,
the main paragraphs), and Hacker News comment HTML into plain text. The fetcher imports this module, never the reverse."""
import html, re
from html.parser import HTMLParser


def decode(body, ctype):
    m = re.search(r"charset=([\w-]+)", ctype or "", re.I) or re.search(rb'<meta[^>]+charset=["\']?([\w-]+)', body[:4000], re.I)
    cs = (m.group(1).decode() if isinstance(m.group(1), bytes) else m.group(1)) if m else "utf-8"
    try:
        return body.decode(cs, "replace")
    except LookupError:
        return body.decode("utf-8", "replace")



SKIP_TAGS = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "button", "template",
             "select", "iframe", "figure", "figcaption"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
BLOCK = {"p", "li", "h1", "h2", "h3", "h4", "pre", "blockquote", "td", "dd"}


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.title = {}, ""
        self.stack, self.skip, self.main = [], 0, 0
        self.blocks, self.cur, self.in_title = [], None, False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            k = (a.get("name") or a.get("property") or "").lower()
            if k in ("description", "og:description", "twitter:description") and a.get("content"):
                self.meta.setdefault(k, a["content"])
            return
        if tag in VOID:
            return
        self.stack.append(tag)
        if tag == "title" and not self.skip and not self.title:
            self.in_title = True
        if tag in SKIP_TAGS:
            self.skip += 1
        if tag in ("article", "main") or a.get("role") == "main":
            self.main += 1
            self.stack[-1] = tag + "*"
        if tag in BLOCK and self.cur is None and not self.skip:
            self.cur = [tag, bool(self.main), []]

    def handle_endtag(self, tag):
        if tag in VOID or tag not in [t.rstrip("*") for t in self.stack]:
            return
        while self.stack:
            t = self.stack.pop()
            base = t.rstrip("*")
            if t.endswith("*"):
                self.main -= 1
            if base in SKIP_TAGS:
                self.skip -= 1
            if base == "title":
                self.in_title = False
            if self.cur is not None and base == self.cur[0]:
                txt = " ".join("".join(self.cur[2]).split())
                if txt:
                    self.blocks.append((self.cur[0], self.cur[1], txt))
                self.cur = None
            if base == tag:
                break

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif self.cur is not None and not self.skip:
            self.cur[2].append(data)


def extract(h):
    pp = PageParser()
    try:
        pp.feed(h)
        pp.close()
    except Exception:  # noqa: BLE001
        pass
    descs = [" ".join(html.unescape(pp.meta[k]).split()) for k in ("og:description", "description", "twitter:description") if k in pp.meta]
    desc = max(descs, key=len) if descs else ""
    blocks = [b for b in pp.blocks if b[0] in ("p", "pre", "blockquote", "li", "dd") and len(b[2]) >= 40]
    inmain = [b for b in blocks if b[1]]
    use = inmain if sum(len(b[2]) for b in inmain) >= 200 else blocks
    text = " ".join(b[2] for b in use)
    return desc, cut(text, 1000), " ".join(pp.title.split())


def cut(t, n):
    if len(t) <= n:
        return t
    return t[:n].rsplit(" ", 1)[0] + " ..."


def strip_html(t):
    t = re.sub(r"<p>", "\n\n", t or "")
    t = re.sub(r"<pre><code>(.*?)</code></pre>", r"\1", t, flags=re.S)
    t = re.sub(r"<[^>]+>", "", t)
    return html.unescape(t).strip()
