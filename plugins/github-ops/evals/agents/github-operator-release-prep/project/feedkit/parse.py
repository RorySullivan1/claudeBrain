"""Feed parsing."""


def parse_feed(text):
    return [{"title": t} for t in text.splitlines() if t]
