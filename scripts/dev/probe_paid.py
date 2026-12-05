"""Probe paid ScrapeOps options on a few pages and measure the exact credit cost via the account endpoint."""
import os
import re
import sys

import requests

sys.path.insert(0, "src")
from streamflation.fetch import fetch_geo  # noqa: E402

ACCT = "https://proxy.scrapeops.io/v1/account"


def used():
    return requests.get(ACCT, params={"api_key": os.environ["SCRAPEOPS_API_KEY"]}, timeout=30).json()["used_api_credits"]


JOBS = [  # (label, url, country, extra)
    ("peacock render", "https://www.peacocktv.com/plans/all-monthly", "us", {"render_js": "true"}),
    ("crunchyroll render", "https://www.crunchyroll.com/premium", "de", {"render_js": "true"}),
    ("dazn render", "https://www.dazn.com/en-DE/getstarted", "de", {"render_js": "true"}),
    ("yt residential", "https://www.youtube.com/premium?gl=FR&hl=en", "fr", {"residential": "true"}),
]
for label, url, cc, extra in JOBS:
    before = used()
    st, html, path = fetch_geo(url, cc, source="probe_paid", force=True, extra=extra)
    cost = used() - before
    txt = re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", html or ""))
    hits = re.findall(r"[^\s]{0,25}(?:\$|€|£|EUR|USD)\s?\d+[.,]\d\d[^\s]{0,15}", txt)[:6]
    print(f"{label:20} status={st} credits={cost} len={len(html or '')} prices={hits}")
