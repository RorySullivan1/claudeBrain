"""Parse a feed document into entries."""
from datetime import datetime


def read_feed(text, since=None):
    """Return the feed's entries as dicts, newest first; only those after `since` if given."""
    entries = [_entry(block) for block in text.split("<item>")[1:]]
    if since is not None:
        entries = [e for e in entries if e["published"] > since]
    return sorted(entries, key=lambda e: e["published"], reverse=True)


def _entry(block):
    title = block.split("<title>", 1)[1].split("</title>", 1)[0] if "<title>" in block else ""
    date = block.split("<pubDate>", 1)[1].split("</pubDate>", 1)[0] if "<pubDate>" in block else ""
    return {"title": title.strip(), "published": datetime.fromisoformat(date.strip()) if date else datetime.min}
