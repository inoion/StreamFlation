"""Phase 1: fetch every service x country page through ScrapeOps (country param only).

Resumable: raw pages already saved for today are reused. Usage:
  python scripts/crawl_live.py [--services a,b] [--countries x,y] [--workers 20]
"""
import argparse
import concurrent.futures as cf
import sys
import time

sys.path.insert(0, "src")
from streamflation.config import COUNTRIES, PAID_EXTRA, SERVICES  # noqa: E402
from streamflation.db import connect  # noqa: E402
from streamflation.fetch import fetch_geo, raw_path  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--services", default=",".join(SERVICES))
ap.add_argument("--countries", default=",".join(COUNTRIES))
ap.add_argument("--workers", type=int, default=20)
ap.add_argument("--force", action="store_true")
a = ap.parse_args()

db = connect()
jobs = []
for s in a.services.split(","):
    for c in a.countries.split(","):
        url = SERVICES[s][2](c)
        if url:
            jobs.append((s, c, url))

cached = sum(raw_path("live", u, c).exists() for _, c, u in jobs)
print(f"{len(jobs)} jobs, {cached} cached -> ~{len(jobs) - cached if not a.force else len(jobs)} credits")


def one(j):
    s, c, u = j
    st, body, p = fetch_geo(u, c, db=db, source="live", force=a.force, extra=PAID_EXTRA.get(s))
    return s, c, st, len(body)


t0 = time.time()
fails = []
with cf.ThreadPoolExecutor(a.workers) as ex:
    for s, c, st, n in ex.map(one, jobs):
        if st != 200 or n < 2000:
            fails.append((s, c, st, n))
print(f"done in {time.time() - t0:.0f}s; failures/short: {len(fails)}")
for f in fails:
    print("  FAIL", *f)
