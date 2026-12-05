"""Parsing for fetch_podcasts.py, with no network: a podcast RSS feed into episode rows."""
import email.utils
import xml.etree.ElementTree as ET

NS = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd", "content": "http://purl.org/rss/1.0/modules/content/",
      "podcast": "https://podcastindex.org/namespace/1.0"}


def dur(s):
    """itunes:duration as seconds: '3600', '1:02:03' or '45:10'."""
    if not s:
        return None
    if s.isdigit():
        return int(s)
    p = [int(x) for x in s.split(":") if x.isdigit()]
    return sum(v * 60 ** i for i, v in enumerate(reversed(p))) if p else None


def episodes(raw, since):
    """Every episode of a feed dated on or after `since` (YYYY-MM-DD)."""
    eps = []
    for it in ET.fromstring(raw).iter("item"):
        pd = it.findtext("pubDate")
        dt = email.utils.parsedate_to_datetime(pd).date().isoformat() if pd else None
        if not dt or dt < since:
            continue
        notes = it.findtext("content:encoded", namespaces=NS) or it.findtext("description") or ""
        tr = it.find("podcast:transcript", NS)
        eps.append({"title": (it.findtext("title") or "").strip(), "date": dt, "link": it.findtext("link"),
                    "guid": it.findtext("guid"), "duration": dur(it.findtext("itunes:duration", namespaces=NS)),
                    "episode_type": it.findtext("itunes:episodeType", namespaces=NS), "notes_html": notes,
                    "transcript_url": tr.get("url") if tr is not None else None})
    return eps
