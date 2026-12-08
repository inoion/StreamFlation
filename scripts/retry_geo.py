"""Refetch pages whose parse failed geo/currency validation. Old attempts are kept."""
import sys, argparse, concurrent.futures as cf
sys.path.insert(0, "src")
from streamflation.config import SERVICES
from streamflation.db import connect
from streamflation.fetch import fetch_geo
ap = argparse.ArgumentParser(); ap.add_argument("--day", required=True); a = ap.parse_args()
db = connect()
rows = db.execute("""SELECT service_id, iso2, source_url FROM not_shown WHERE observed_date=? AND source='live'
   AND (reason LIKE 'geo_mismatch%' OR reason LIKE 'no_local_currency%' OR reason LIKE 'fetch_failed%'
        OR reason LIKE 'no_ytInitialData%')""", (a.day,)).fetchall()
print(f"retrying {len(rows)} pages (~{len(rows)} credits)")
def one(r):
    s, c, u = r
    st, body, p = fetch_geo(u, c, db=db, source="live", force=True)
    return s, c, st
with cf.ThreadPoolExecutor(15) as ex:
    for s, c, st in ex.map(one, rows):
        if st != 200: print("  fail", s, c, st)
