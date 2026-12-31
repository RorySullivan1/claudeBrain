"""Fetch each site and record its status."""
from datetime import timezone

import requests
from dateutil import parser as dateparser


def check(site):
    resp = requests.get(str(site.url), timeout=site.timeout_s)
    served = resp.headers.get("Date")
    when = dateparser.parse(served).astimezone(timezone.utc) if served else None
    return {"site": site.name, "status": resp.status_code, "served_at": when}
