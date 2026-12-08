"""Re-fetch pages that failed the country/currency check, using the approved paid ScrapeOps options.

- YouTube Premium: residential proxy (~12 credits/page) because datacenter exits are often served another country.
- Crunchyroll: JS rendering again (~11-17 credits/page).
Old attempts are kept (fetch_geo renames them). Prints the exact credits used (ScrapeOps account endpoint).
Usage: python scripts/retry_paid.py --day YYYY-MM-DD [--services ytpremium,crunchyroll]
"""
import argparse
import concurrent.futures as cf
import os
import sys

import requests

sys.path.insert(0, "src")
from streamflation.config import PAID_EXTRA, YT_RESIDENTIAL  # noqa: E402
from streamflation.db import connect  # noqa: E402
from streamflation.fetch import fetch_geo  # noqa: E402

EXTRA = {"ytpremium": YT_RESIDENTIAL, **PAID_EXTRA}
ap = argparse.ArgumentParser()
ap.add_argument("--day", required=True)
ap.add_argument("--services", default="ytpremium,crunchyroll")
a = ap.parse_args()


def used():
    r = requests.get("https://proxy.scrapeops.io/v1/account", params={"api_key": os.environ["SCRAPEOPS_API_KEY"]},
                     timeout=30)
    return r.json().get("used_api_credits")


db = connect()
svc = a.services.split(",")
rows = db.execute(f"""SELECT service_id, iso2, source_url FROM not_shown WHERE observed_date=? AND source='live'
   AND service_id IN ({','.join('?' * len(svc))})
   AND (reason LIKE 'geo_mismatch%' OR reason LIKE 'no_local_currency%' OR reason LIKE 'fetch_failed%'
        OR reason LIKE 'no_ytInitialData%' OR reason LIKE 'plan_cards_not_rendered%')""", (a.day, *svc)).fetchall()
print(f"retrying {len(rows)} pages with paid options")
before = used()


def one(r):
    s, c, u = r
    st, body, p = fetch_geo(u, c, db=db, source="live", day=a.day, force=True, extra=EXTRA[s])
    return s, c, st


with cf.ThreadPoolExecutor(10) as ex:
    for s, c, st in ex.map(one, rows):
        if st != 200:
            print("  fail", s, c, st)
print(f"credits used: {used() - before}")
